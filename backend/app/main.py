import os
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import auth, chat, jobs, resume, maintenance
from app.core.config import settings
from app.core.database import engine
from app.core.dependencies import require_admin
from app.core.http import RequestControls

app = FastAPI(title="CareerLens", version="1.0.0", docs_url=None if settings.hosted else "/docs",
              redoc_url=None if settings.hosted else "/redoc", openapi_url=None if settings.hosted else "/openapi.json")
for router in (auth.router, resume.router, jobs.router, chat.router, maintenance.router):
    app.include_router(router)

if settings.hosted:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[h.strip() for h in settings.ALLOWED_HOSTS.split(",")])
app.add_middleware(RequestControls)
app.add_middleware(CORSMiddleware, allow_origins=[settings.FRONTEND_ORIGIN],
                   allow_methods=["GET", "POST", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"],
                   expose_headers=["Retry-After", "X-Request-ID"])

expected_head = ScriptDirectory.from_config(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))).get_current_head()


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    errors = [{k: e[k] for k in ("loc", "msg", "type")} for e in exc.errors()]
    return JSONResponse({"detail": errors}, 422)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse({"detail": "Database temporarily unavailable"}, 503, headers={"Retry-After": "5"})


@app.get("/")
def root():
    return {"message": "Welcome to CareerLens"}


@app.get("/health")
def health():
    return {"status": "healthy", "application": "CareerLens"}


@app.get("/ready")
def ready():
    with engine.connect() as conn:
        revision = conn.execute(text("""
            SELECT version_num FROM alembic_version WHERE EXISTS
            (SELECT 1 FROM pg_extension WHERE extname='vector')
            AND has_table_privilege(current_user, 'public.jobs', 'SELECT')
            AND has_table_privilege(current_user, 'public.users', 'SELECT')
            AND has_table_privilege(current_user, 'public.ai_usage', 'INSERT')
        """)).scalar_one_or_none()
    if revision != expected_head:
        raise HTTPException(503, "Database migration required")
    return {"status": "ready"}


@app.get("/version")
def version():
    return {"version": app.version, "commit": os.getenv("RENDER_GIT_COMMIT", "local")}


@app.get("/config")
def public_config():
    return {"registration_open": settings.ALLOW_REGISTRATION, "synthetic_only": settings.SYNTHETIC_RESUMES_ONLY,
            "ai_enabled": settings.AI_ENABLED}


@app.get("/ops/status", dependencies=[Depends(require_admin)])
def status():
    with engine.connect() as conn:
        freshness = conn.execute(text("""
            SELECT source, max(last_verified_at) AS last_verified, count(*) AS total,
                count(*) FILTER (WHERE is_active AND last_verified_at >= now() - interval '24 hours') AS fresh,
                count(*) FILTER (WHERE is_active AND embedding IS NULL) AS pending_active
            FROM jobs GROUP BY source ORDER BY source
        """)).mappings().all()
        usage = conn.execute(text("SELECT units FROM ai_usage WHERE actor='global' AND day=(now() AT TIME ZONE 'UTC')::date")).scalar()
    return {"sources": freshness, "reserved_units_today": usage or 0, "daily_cap": settings.AI_DAILY_TOKEN_BUDGET}
