import secrets
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials
from app.api.jobs import refresh_live, index_jobs
from app.core.ai_usage import ai_scope
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import bearer_scheme


def scheduler_access(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    if not (settings.MAINTENANCE_TOKEN and credentials and
            secrets.compare_digest(settings.MAINTENANCE_TOKEN.encode(), credentials.credentials.encode())):
        raise HTTPException(403, "Maintenance access required")


router = APIRouter(prefix="/ops/maintenance", dependencies=[Depends(scheduler_access)])


@router.post("/sync")
def sync(db=Depends(get_db)):
    return refresh_live(admin=None, db=db)


@router.post("/index")
def index(limit: int = Query(24, ge=1, le=64), db=Depends(get_db)):
    with ai_scope("maintenance"):
        return index_jobs(limit=limit, admin=None, db=db)
