from datetime import datetime, timedelta, timezone

from threading import BoundedSemaphore
from contextlib import contextmanager
from fastapi import HTTPException
import jwt
from pwdlib import PasswordHash

from app.core.config import settings


password_hasher = PasswordHash.recommended()


_password_slot = BoundedSemaphore(1)


@contextmanager
def password_slot():
    if not _password_slot.acquire(blocking=False):
        raise HTTPException(429, "Sign-in service is busy. Retry shortly.", headers={"Retry-After": "2"})
    try:
        yield
    finally:
        _password_slot.release()


def hash_password(password: str):
    with password_slot():
        return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str):
    with password_slot():
        return password_hasher.verify(password, hashed_password)


def create_access_token(user_id: int, token_version: int = 0):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "ver": token_version,
        "exp": now + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str):
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "exp", "iat"]}
    )