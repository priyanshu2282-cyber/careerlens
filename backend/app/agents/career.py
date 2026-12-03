from fastapi import HTTPException
from app.api.jobs import (available_jobs, gap_for, job_response, profile_for,
                          vector_search, recommend, saved_jobs)
from app.models import Job
from app.services.embeddings import embed_texts
from app.services.job_matching import compatibility
import re
from app.schemas.chat import (NoArgs, SearchArgs, RecommendArgs, BrowseArgs,
                              JobArgs, CompareArgs)
from app.agents.loop import Tool


def compact_job(row):
    # Only server-side job rows, never model-generated links or IDs.
    allowed = ('id', 'title', 'company', 'location', 'description', 'skills',
               'experience_level', 'employment_type', 'apply_url', 'source',
               'posted_at', 'last_verified_at', 'is_active', 'available',
               'semantic_similarity', 'match_score', 'matched_skills',
               'missing_skills', 'skill_coverage', 'skill_basis')
    item = {key: row[key] for key in allowed if key in row}
    item['description'] = (item.get('description') or '')[:400]
    item['skills'] = (item.get('skills') or [])[:50]
    if row.get('source') == 'curated':
        item['listing_type'] = 'curated; not verified live'
    else:
        item['listing_type'] = 'employer source snapshot'
    return item


def build_tools(db, user):
    def wrap(fn):
        def execute(args):
            try:
                return fn(args)
            except HTTPException as exc:
                db.rollback()
                detail = exc.detail if isinstance(exc.detail, str) else 'Tool failed'
                return {'error': detail, 'status': exc.status_code}
        return execute

    def profile(_):
        p = profile_for(db, user.id)
        result = {k: (p.get(k) or [])[:50] for k in
                  ('technical_skills', 'education', 'experience', 'projects', 'suitable_roles', 'domains')}
        result['evidence'] = [{k: f.get(k) for k in ('category', 'value', 'page')}
                              for f in (p.get('evidence') or [])[:60]]
        return {'profile': result}

    def search(a):
        internship_only = (
        a.internship_only
        or bool(re.search(
            r"\bintern(?:s|ship|ships)?\b",
            a.query,
            re.IGNORECASE
            ))
        )

        v = embed_texts([a.query])[0]

        rows = vector_search(
            db,
            v,
            a.limit,
            a.live_only,
            a.location,
            internship_only=internship_only,
            role_family=a.role_family,
        )

        return {
            "jobs": [
                compact_job({
                    **job_response(j),
                    "semantic_similarity": compatibility(
                        d, None
                    )[0]
                })
                for j, d in rows
            ]
        }

    def recommendations(a):
        rows = recommend(limit=a.limit, live_only=a.live_only, location=a.location, internship_only=a.internship_only,
                         role_family=a.role_family, 
                         target_query=a.target_query,
                         consent_to_ai_processing=True, user=user, db=db)
        return {'jobs': [compact_job(j) for j in rows]}

    def browse(a):
        q = available_jobs(db)
        if a.live_only:
            q = q.filter(Job.source.like('greenhouse:%'))
        if a.location:
            q = q.filter(Job.location.icontains(a.location, autoescape=True))
        if a.title:
            q = q.filter(Job.title.icontains(a.title, autoescape=True))
        return {'jobs': [compact_job(job_response(j)) for j in q.order_by(Job.id.desc()).limit(a.limit).all()]}

    def get_available(job_id):
        j = available_jobs(db).filter(Job.id == job_id).first()
        if j is None:
            raise HTTPException(404, 'Job not found or no longer fresh/available')
        return j

    def gap(a):
        j = get_available(a.job_id)
        p = profile_for(db, user.id)
        return {'jobs': [compact_job({**job_response(j), **gap_for(p, j)})]}

    def compare(a):
        p = profile_for(db, user.id)
        return {'jobs': [compact_job({**job_response(j), **gap_for(p, j)})
                         for j in [get_available(i) for i in dict.fromkeys(a.job_ids)]]}

    def detail(a):
        return {'jobs': [compact_job(job_response(get_available(a.job_id)))]}

    def shortlist(_):
        return {'jobs': [compact_job(j) for j in saved_jobs(user=user, db=db)[:8]]}

    entries = {
        'get_user_profile': ('Retrieve current user verified resume profile and page references; inferred roles separate.', NoArgs, profile),
        'semantic_job_search': ('Search indexed available jobs by meaning; filter location and live status.', SearchArgs, search),
        'recommend_jobs': ('Rank available jobs for current user resume; optionally filter location.', RecommendArgs, recommendations),
        'search_jobs': ('Browse available jobs by literal title and location, optionally live only.', BrowseArgs, browse),
        'get_job': ('Retrieve a fresh available job by exact job ID.', JobArgs, detail),
        'analyze_skill_gap': ('Compare candidate skills with detected or configured job skills by ID.', JobArgs, gap),
        'compare_jobs': ('Compare 2 to 4 available jobs against current candidate profile.', CompareArgs, compare),
        'get_saved_jobs': ('Read only the current user shortlist including availability.', NoArgs, shortlist),
    }
    return {name: Tool(desc, schema, wrap(fn)) for name, (desc, schema, fn) in entries.items()}
