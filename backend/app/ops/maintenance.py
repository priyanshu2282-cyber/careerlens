"""Serialize scheduled and interactive maintenance, including across commits."""
from contextlib import contextmanager
from sqlalchemy import text
from fastapi import HTTPException
from app.core.database import engine


@contextmanager
def maintenance_lock():
    # Session-mode pooling is required. Keep a dedicated connection until all batches finish.
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        if not conn.scalar(text("SELECT pg_try_advisory_lock(7310052)")):
            raise HTTPException(409, "Job maintenance already running")
        try:
            yield
        finally:
            try:
                conn.execute(text("SELECT pg_advisory_unlock(7310052)"))
            except Exception:
                conn.invalidate()
                raise
