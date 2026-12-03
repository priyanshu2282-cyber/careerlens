from app.ops.maintenance import maintenance_lock
from app.core.ai_usage import ai_request
from datetime import datetime, timedelta, timezone
from sqlalchemy import case
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, or_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
import httpx
from typing import Literal

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.models import Job, Resume, SavedJob, User
from app.schemas.jobs import JobCreate, SemanticRequest, SaveRequest
from app.services.embeddings import embed_texts
from app.services.job_ingestion import sync_board
from app.services.job_matching import skill_gap, compatibility, job_text, normalize_skill

router = APIRouter(tags=['Job Intelligence'])


def available_jobs(db):
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    return db.query(Job).filter(Job.is_active.is_(True), or_(Job.source == 'curated',
        and_(Job.source.like('greenhouse:%'), Job.last_verified_at >= cutoff)))


def job_response(job):
    return {key: getattr(job, key) for key in (
        'id', 'title', 'company', 'location', 'description', 'skills', 'experience_level',
        'employment_type', 'apply_url', 'source', 'posted_at', 'last_verified_at', 'is_active')}


def profile_for(db, user_id):
    resume = db.query(Resume).filter(Resume.user_id == user_id).first()
    if not resume or not resume.profile:
        raise HTTPException(409, 'Upload and analyze a resume first')
    return resume.profile


def gap_for(profile, job):
    return {**skill_gap(profile.get('technical_skills', []), job.skills or []),
            'skill_basis': 'detected job-description mentions (not verified requirements)' if job.source.startswith('greenhouse:') else 'admin-provided skills'}

ROLE_PATTERNS = {
    "software_engineering": (
        r"\m(software (engineer|engineering|developer|development)"
        r"|backend|back-end|back end|frontend|front-end|front end"
        r"|full-stack|full stack|fullstack"
        r"|web developer|SDE)\M"
    ),
    "backend": (
        r"\m(backend|back-end|back end"
        r"|Python developer|API developer)\M"
    ),
    "ai_ml": (
        r"\m(AI|ML|machine learning|LLM"
        r"|artificial intelligence)\M"
    )
}

RoleFamily = Literal[
    "software_engineering",
    "backend",
    "ai_ml"
]

def vector_search(
    db,
    vector,
    limit=10,
    live_only=False,
    location=None,
    internship_only=False,
    role_family=None
):
    distance = Job.embedding.cosine_distance(
        vector
    ).label("distance")

    query = available_jobs(db).filter(
        Job.embedding.is_not(None)
    )

    if live_only:
        query = query.filter(
            Job.source.like("greenhouse:%")
        )

    if location:
        query = query.filter(
            Job.location.icontains(
                location, autoescape=True
            )
        )

    if internship_only:
        query = query.filter(
            Job.employment_type == "Internship"
        )

    if role_family:
        query = query.filter(
            Job.title.op("~*")(
                ROLE_PATTERNS[role_family]
            )
        )

    return query.add_columns(distance).order_by(
        distance, Job.id
    ).limit(limit).all()


@router.get('/jobs')
def list_jobs(skill: str | None = Query(None, max_length=100), location: str | None = Query(None, max_length=200),
              title: str | None = Query(None, max_length=200), limit: int = Query(50, ge=1, le=100),
              offset: int = Query(0, ge=0), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = available_jobs(db)
    if location:
        query = query.filter(Job.location.icontains(location, autoescape=True))
    if title:
        query = query.filter(Job.title.icontains(title, autoescape=True))
    if skill:
        query = query.filter(Job.normalized_skills.contains([normalize_skill(skill)]))
    return [job_response(j) for j in query.order_by(Job.id.desc()).offset(offset).limit(limit).all()]


@router.post('/jobs', status_code=201)
def create_job(data: JobCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    values = data.model_dump()
    values['apply_url'] = str(data.apply_url) if data.apply_url else None
    job = Job(**values, source='curated', is_active=True)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job_response(job)


@router.post('/jobs/validate')
def validate_job(data: JobCreate, admin: User = Depends(require_admin)):
    return {'valid': True, 'job': data.model_dump(mode='json')}


@router.post('/jobs/seed')
def seed_jobs(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    samples = [('Python Backend Intern', ['Python','FastAPI','PostgreSQL']),
               ('AI Agent Engineering Intern', ['Python','LangChain','RAG','Embeddings']),
               ('Frontend Intern', ['React','JavaScript','TypeScript']),
               ('Data Engineering Intern', ['Python','SQL','Spark'])]
    for i, (title, skills) in enumerate(samples):
        db.execute(insert(Job).values(title=title, company='Practice listing (not a real vacancy)',
            location='Remote (example)', description='Practice role requiring ' + ', '.join(skills), skills=skills, normalized_skills=[normalize_skill(s) for s in skills],
            source='curated', external_id=f'practice-{i}', experience_level='Entry level', employment_type='Internship',
            is_active=True).on_conflict_do_nothing(index_elements=['source','external_id']))
    db.commit()
    return {'message': 'Four practice roles ensured; not live vacancies'}


@router.post('/jobs/live/sync')
@maintenance_lock()
def refresh_live(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    boards = list(dict.fromkeys(b.strip() for b in settings.GREENHOUSE_BOARDS.split(',') if b.strip()))[:5]
    if not boards:
        raise HTTPException(503, 'No Greenhouse boards configured')
    results = []
    for board in boards:
        try:
            results.append(sync_board(db, board))
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
            db.rollback()
            results.append({'board': board, 'error': 'Could not refresh board; previous snapshot retained'})
    if all('error' in row for row in results):
        raise HTTPException(502, detail={'message': 'All boards failed', 'results': results})
    return {'results': results}


@router.get('/jobs/live')
def live_jobs(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = available_jobs(db).filter(Job.source.like('greenhouse:%'))
    return [job_response(j) for j in query.order_by(Job.last_verified_at.desc(), Job.id).offset(offset).limit(limit).all()]


@router.post('/jobs/index', dependencies=[Depends(ai_request)])
@maintenance_lock()
def index_jobs(limit: int = Query(24, ge=1, le=64), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    jobs = available_jobs(db).filter(
    Job.embedding.is_(None)
    ).order_by(
        case(
            (Job.employment_type == "Internship", 0),
            else_=1
        ),
        Job.id
    ).limit(limit).all()
    count = 0
    for start in range(0, len(jobs), 8):
        batch = jobs[start:start+8]
        vectors = embed_texts([job_text(j) for j in batch])
        for job, vector in zip(batch, vectors):
            job.embedding = vector
            count += 1
        db.commit()
    remaining = available_jobs(db).filter(Job.embedding.is_(None)).count()
    return {'indexed': count, 'remaining': remaining}


@router.post('/jobs/semantic-search', dependencies=[Depends(ai_request)])
def semantic_search(data: SemanticRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not data.consent_to_ai_processing:
        raise HTTPException(400, 'Consent required to send query to Cloudflare')
    vector = embed_texts([data.query])[0]
    rows = vector_search(db, vector, data.limit, data.live_only)
    return [{**job_response(job), 'semantic_similarity': compatibility(distance, None)[0]} for job, distance in rows]


@router.get("/recommendations", dependencies=[Depends(ai_request)])
def recommend(
    limit: int = Query(10, ge=1, le=50),
    live_only: bool = False,
    location: str | None = Query(None, max_length=200),
    consent_to_ai_processing: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    internship_only: bool = False,
    role_family: RoleFamily | None = None,
    target_query: str = ""
):
    if not consent_to_ai_processing:
        raise HTTPException(
            400,
            "Consent required for AI processing"
        )

    profile = profile_for(db, user.id)

    text = (
        "Target role: " + target_query[:500]
        + "; Skills: "
        + ", ".join(
            profile.get("technical_skills", [])
        )
        + "; Suitable roles: "
        + ", ".join(
            profile.get("suitable_roles", [])
        )
    )

    vector = embed_texts([text])[0]

    results = []

    for job, distance in vector_search(
        db,
        vector,
        100,
        live_only,
        location,
        internship_only=internship_only,
        role_family=role_family
    ):
        gap = gap_for(profile, job)

        semantic, score = compatibility(
            distance,
            gap["skill_coverage"]
        )

        results.append({
            **job_response(job),
            **gap,
            "semantic_similarity": semantic,
            "match_score": score
        })

    return sorted(
        results,
        key=lambda item: (
            -item["match_score"],
            item["id"]
        )
    )[:limit]


@router.get('/jobs/{job_id}')
def job_detail(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, 'Job not found')
    return {**job_response(job), 'available': available_jobs(db).filter(Job.id == job_id).first() is not None}


@router.get('/jobs/{job_id}/skill-gap')
def analyze_gap(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, 'Job not found')
    return {'job_id': job_id, **gap_for(profile_for(db, user.id), job)}


@router.post('/saved-jobs', status_code=201)
def save_job(data: SaveRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not available_jobs(db).filter(Job.id == data.job_id).first():
        raise HTTPException(404, 'Available job not found')
    db.execute(insert(SavedJob).values(user_id=user.id, job_id=data.job_id).on_conflict_do_nothing(index_elements=['user_id','job_id']))
    db.commit()
    return {'job_id': data.job_id, 'saved': True}


@router.get('/saved-jobs')
def saved_jobs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Job).join(SavedJob, SavedJob.job_id == Job.id).filter(SavedJob.user_id == user.id).order_by(SavedJob.id.desc()).all()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    return [{**job_response(j), 'available': bool(j.is_active and (j.source == 'curated' or (j.last_verified_at and j.last_verified_at >= cutoff)))} for j in rows]


@router.delete('/saved-jobs/{job_id}')
def remove_saved(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    deleted = db.query(SavedJob).filter(SavedJob.user_id == user.id, SavedJob.job_id == job_id).delete()
    db.commit()
    if not deleted:
        raise HTTPException(404, 'Saved job not found')
    return {'job_id': job_id, 'saved': False}
