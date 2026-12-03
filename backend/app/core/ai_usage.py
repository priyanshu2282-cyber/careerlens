"""Charge every external attempt before sending it, including agent tools and retries."""
import json
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from threading import BoundedSemaphore
from time import monotonic

from fastapi import Depends, HTTPException
from sqlalchemy.dialects.postgresql import insert
from app.core.config import settings
from app.core.database import engine
from app.core.dependencies import get_current_user
from app.models import AIUsage

_active = ContextVar("ai_request", default=None)
_slots = BoundedSemaphore(settings.MAX_CONCURRENT_AI_REQUESTS)


@contextmanager
def ai_scope(actor):
    if not settings.AI_ENABLED:
        raise HTTPException(503, "AI is paused. Keyword job search is available.")
    if not _slots.acquire(blocking=False):
        raise HTTPException(429, "AI is busy. Please retry shortly.", headers={"Retry-After": "5"})
    token = _active.set((str(actor), monotonic() + settings.AI_DEADLINE_SECONDS))
    try:
        yield
    finally:
        _active.reset(token)
        _slots.release()


async def ai_request(user=Depends(get_current_user)):
    with ai_scope(user.id):
        yield


def current_actor():
    return _active.get()[0]


def remaining_timeout(maximum):
    context = _active.get()
    if context is None:
        raise RuntimeError("Missing AI request scope")
    remaining = context[1] - monotonic()
    if remaining <= 0:
        raise HTTPException(504, "AI request deadline reached")
    return min(maximum, remaining)


def reserve(payload, output_limit=0):
    remaining_timeout(90)
    actor, _ = _active.get()
    # UTF-8 byte estimate plus completion allowance and provider framing buffer.
    units = len(json.dumps(payload, ensure_ascii=False).encode()) + output_limit + 256
    day = datetime.now(timezone.utc).date()
    with engine.begin() as connection:
        for key, cap in (("global", settings.AI_DAILY_TOKEN_BUDGET), (actor, settings.AI_USER_DAILY_BUDGET)):
            if units > cap:
                raise HTTPException(429, "Request exceeds the configured AI allowance")
            stmt = insert(AIUsage).values(day=day, actor=key, units=units)
            stmt = stmt.on_conflict_do_update(index_elements=["day", "actor"],
                set_={"units": AIUsage.units + units}, where=AIUsage.units <= cap - units)
            if connection.execute(stmt.returning(AIUsage.units)).scalar_one_or_none() is None:
                raise HTTPException(429, "Daily AI allowance reached. It resets at 00:00 UTC.")
