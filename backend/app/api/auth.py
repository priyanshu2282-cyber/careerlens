from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)

from app.models import User, Resume, ChatMessage, SavedJob
from sqlalchemy import select
from app.schemas.auth import PasswordConfirmation
from app.core.config import settings
from app.core.limits import limits

from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    data: UserRegister,
    db: Session = Depends(get_db)
):
    if not settings.ALLOW_REGISTRATION:
        raise HTTPException(403, "Registration is closed. Use your assigned demo account.")
    email = data.email.lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    user = User(
        name=data.name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role="candidate"
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    db.refresh(user)

    return user


@router.post("/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    db: Session = Depends(get_db)
):
    limits.check("login-account", data.email.lower(), 8)
    user = db.query(User).filter(
        User.email == data.email.lower()
    ).first()

    if not user or not user.active or not verify_password(
        data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "access_token": create_access_token(user.id, user.token_version),
        "token_type": "bearer"
    }


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/admin-check")
def admin_check(user: User = Depends(require_admin)):
    return {
        "message": "Admin access granted"
    }

@router.post("/logout-all", status_code=204)
def logout_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(User).filter_by(id=user.id).update({User.token_version: User.token_version + 1})
    db.commit()


@router.get("/export")
def export_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter_by(user_id=user.id).first()
    return {"user": UserResponse.model_validate(user), "preferences": user.preferences,
            "resume": {"filename": resume.filename, "pages": resume.pages, "profile": resume.profile} if resume else None,
            "saved_job_ids": list(db.scalars(select(SavedJob.job_id).filter_by(user_id=user.id))),
            "messages": [{"role": m.role, "content": m.content, "created_at": m.created_at} for m in
                         db.scalars(select(ChatMessage).filter_by(user_id=user.id).order_by(ChatMessage.id))]}


@router.delete("/me", status_code=204)
def delete_account(data: PasswordConfirmation, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    limits.check("delete-account", user.id, 5)
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(403, "Password confirmation failed")
    db.delete(user)
    db.commit()
