import hashlib
from app.core.config import settings
from app.core.ai_usage import ai_request
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import User, Resume
from app.schemas.resume import AnalyzeRequest

from app.services.resume import (
    extract_pdf,
    analyze_resume,
    MAX_FILE_SIZE
)


router = APIRouter(
    prefix="/resume",
    tags=["Resume Intelligence"]
)


def get_user_resume(db: Session, user_id: int):
    resume = db.query(Resume).filter(
        Resume.user_id == user_id
    ).first()

    if not resume:
        raise HTTPException(404, "Resume not uploaded")

    return resume


def resume_response(resume: Resume):
    return {
        "id": resume.id,
        "filename": resume.filename,
        "page_count": len(resume.pages or []),
        "text_length": len(resume.extracted_text),
        "analyzed": bool(resume.profile),
        "profile": resume.profile or {}
    }


@router.post("/upload")
def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    filename = (file.filename or "").replace("\\", "/")
    filename = filename.split("/")[-1]

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are allowed")

    if len(filename) > 255:
        raise HTTPException(400, "Filename too long")

    content = file.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "Maximum file size is 5 MB")

    if settings.SYNTHETIC_RESUMES_ONLY and hashlib.sha256(content).hexdigest() != "c0e6a277ea115f869e2c137097ecc4af6278d7ff9d8b581a6c8e363a93a34d8f":
        raise HTTPException(403, "This demo accepts the downloadable Strivelens sample PDF only")

    extracted_text, pages = extract_pdf(content)

    resume = db.query(Resume).filter(
        Resume.user_id == user.id
    ).first()

    if resume is None:
        resume = Resume(user_id=user.id)
        db.add(resume)

    resume.filename = filename
    resume.extracted_text = extracted_text
    resume.pages = pages

    # Reset old analysis when a new resume is uploaded.
    resume.profile = {}

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Concurrent upload. Please retry.")

    db.refresh(resume)

    return resume_response(resume)


@router.get("/me")
def my_resume(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = get_user_resume(db, user.id)

    return resume_response(resume)


@router.post("/analyze", dependencies=[Depends(ai_request)])
def analyze(
    data: AnalyzeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not data.consent_to_ai_processing:
        raise HTTPException(
            400,
            "Consent required for external AI processing"
        )

    resume = get_user_resume(db, user.id)

    resume_id = resume.id
    user_id = user.id
    original_text = resume.extracted_text
    pages = resume.pages

    # Release DB connection before external AI call.
    db.commit()

    profile = analyze_resume(pages)

    updated = db.query(Resume).filter(
        Resume.id == resume_id,
        Resume.user_id == user_id,
        Resume.extracted_text == original_text
    ).update(
        {Resume.profile: profile},
        synchronize_session=False
    )

    if updated != 1:
        db.rollback()
        raise HTTPException(409, "Resume changed. Analyze again.")

    db.commit()

    db.expire_all()

    return resume_response(
        get_user_resume(db, user_id)
    )


@router.delete("/me")
def delete_resume(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume = get_user_resume(db, user.id)

    db.delete(resume)
    db.commit()

    return {"message": "Resume deleted successfully"}