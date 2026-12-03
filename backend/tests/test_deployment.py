"""HTTP regressions. DB cases run only against an explicit disposable *_ci database."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from app.core.ai_usage import ai_scope, reserve
from app.core.config import Settings, settings
from app.core.database import SessionLocal, engine
from app.core.limits import MinuteLimits, limits
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import AIUsage, User

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = (ROOT / "frontend/public/careerlens-sample.pdf").read_bytes()
client = TestClient(app)


def test_hosted_config_is_fail_closed():
    values = dict(APP_ENV="production", DATABASE_URL="postgresql+psycopg://host/db?sslmode=verify-full",
                  JWT_SECRET_KEY=hashlib.sha256(b"unit-fixture").hexdigest(), FRONTEND_ORIGIN="https://example.org",
                  ALLOWED_HOSTS="api.example.org", AI_ENABLED=False)
    cfg = Settings(_env_file=None, **values)
    assert not cfg.ALLOW_REGISTRATION and cfg.SYNTHETIC_RESUMES_ONLY
    for overrides in ({"FRONTEND_ORIGIN":"http://localhost"}, {"ALLOWED_HOSTS":"*"},
                      {"DATABASE_URL":"postgresql+psycopg://host/db"}, {"JWT_SECRET_KEY":"weak"},
                      {"AI_ENABLED":True, "GROQ_API_KEY":""}):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, **(values | overrides))


def test_limits_and_private_headers(monkeypatch):
    limiter = MinuteLimits()
    limiter.check("login", "x", 1)
    with pytest.raises(HTTPException) as exc:
        limiter.check("login", "x", 1)
    assert exc.value.status_code == 429
    monkeypatch.setattr(settings, "MAX_REQUEST_BODY_BYTES", 1024)
    response = client.post("/resume/upload", content=iter([b" " * 700, b" " * 800]))
    assert response.status_code == 413
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-request-id"]
    monkeypatch.setattr(settings, "ALLOW_REGISTRATION", False)
    assert client.post("/auth/register", json={"email":"test@example.org","password":"12345678","name":"Test"}).status_code == 403


@pytest.fixture
def accounts():
    if os.getenv("INTEGRATION_DATABASE") != "1":
        pytest.skip("Set INTEGRATION_DATABASE=1 with a disposable migrated *_ci DB")
    assert make_url(settings.DATABASE_URL).database.endswith("_ci") and not settings.hosted
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE users, jobs, ai_usage RESTART IDENTITY CASCADE"))
    limits.counts.clear()
    with SessionLocal.begin() as db:
        hashed = hash_password("demo-test-password")
        users = [User(name=name, email=f"{name}@example.org", password_hash=hashed, role=role)
                 for name, role in (("alice", "candidate"), ("bob", "candidate"), ("ops", "admin"))]
        db.add_all(users)
        db.flush()
        return [{"Authorization": "Bearer " + create_access_token(u.id)} for u in users]


def test_permissions_and_account_lifecycle(accounts):
    a, b, admin = accounts
    assert client.get("/ready").json()["status"] == "ready"
    assert client.get("/jobs").status_code == 401
    assert client.post("/jobs/seed", headers=a).status_code == 403
    assert client.get("/ops/status", headers=b).status_code == 403
    assert client.post("/jobs/seed", headers=admin).status_code == 200
    job = client.get("/jobs?skill=Postgres&limit=1", headers=a).json()[0]
    assert client.post("/saved-jobs", headers=a, json={"job_id":job["id"]}).status_code == 201
    assert client.get("/saved-jobs", headers=b).json() == []
    assert client.get("/auth/export", headers=a).json()["saved_job_ids"] == [job["id"]]
    assert client.post("/auth/logout-all", headers=a).status_code == 204
    assert client.get("/auth/me", headers=a).status_code == 401
    res = client.post("/auth/login", json={"email":"alice@example.org","password":"demo-test-password"})
    token = {"Authorization": "Bearer " + res.json()["access_token"]}
    assert client.request("DELETE", "/auth/me", headers=token, json={"password":"incorrect"}).status_code == 403
    assert client.request("DELETE", "/auth/me", headers=token, json={"password":"demo-test-password"}).status_code == 204
    assert client.get("/auth/me", headers=token).status_code == 401
    assert client.get("/auth/me", headers=b).status_code == 200


def provider_response(url, *, headers, json, timeout):
    if "cloudflare.com" in url:
        data = {"success":True,"result":{"data":[[1.0] + [0.0]*767 for _ in json["text"]]}}
    else:
        content = "Discuss your FastAPI project."
        if "response_format" in json:
            content = '{"facts":[{"category":"technical_skills","value":"FastAPI","page":1,"quote":"Python, FastAPI, SQL"}],"suitable_roles":["Backend intern"],"domains":[]}'
        data = {"choices":[{"finish_reason":"stop","message":{"role":"assistant","content":content}}]}
    return httpx.Response(200, json=data, request=httpx.Request("POST", url))


def test_candidate_flow_and_provider_outage(accounts, monkeypatch):
    a, b, admin = accounts
    original_client = httpx.AsyncClient
    def dispatch(request):
        return provider_response(str(request.url), headers=request.headers, json=json.loads(request.content), timeout=None)
    monkeypatch.setattr("app.services.provider_http.httpx.AsyncClient",
                        lambda **kw: original_client(transport=httpx.MockTransport(dispatch), **kw))
    for name in ("GROQ_API_KEY","CLOUDFLARE_API_TOKEN","CLOUDFLARE_ACCOUNT_ID"):
        monkeypatch.setattr(settings, name, "fixture")
    monkeypatch.setattr(settings, "SYNTHETIC_RESUMES_ONLY", True)
    assert client.post("/resume/upload", headers=a, files={"file":("other.pdf",SAMPLE+b"extra")}).status_code == 403
    assert client.post("/resume/upload", headers=a, files={"file":("sample.pdf",SAMPLE)}).status_code == 200
    assert client.get("/resume/me", headers=b).status_code == 404
    consent = {"consent_to_ai_processing":True}
    assert client.post("/resume/analyze", headers=a, json={}).status_code in (400,422)
    result = client.post("/resume/analyze", headers=a, json=consent)
    assert result.json()["profile"]["technical_skills"] == ["FastAPI"], result.text
    client.post("/jobs/seed", headers=admin).raise_for_status()
    result = client.post("/jobs/index", headers=admin)
    assert result.json()["indexed"] == 4, result.text
    search = client.post("/jobs/semantic-search", headers=a, json={**consent,"query":"backend","live_only":False})
    assert search.status_code == 200 and len(search.json()) == 4
    assert client.get("/recommendations?consent_to_ai_processing=true", headers=a).json()[0]["id"]
    assert client.post("/chat", headers=a, json={**consent,"message":"Help me practice"}).json()["answer"]
    assert client.get("/ops/status", headers=admin).json()["reserved_units_today"] > 0
    assert len(client.get("/chat/history", headers=a).json()) == 2
    assert client.get("/chat/history", headers=b).json() == []
    def unavailable(*args, **kwargs):
        raise httpx.ConnectError("private provider diagnostics")
    monkeypatch.setattr("app.services.chat_llm.provider_post", unavailable)
    failed = client.post("/chat", headers=a, json={**consent,"message":"Help"})
    assert failed.status_code == 502 and "diagnostics" not in failed.text
    monkeypatch.setattr(settings, "AI_ENABLED", False)
    assert client.post("/chat", headers=a, json={**consent,"message":"Hi"}).status_code == 503
    assert len(client.get("/jobs", headers=a).json()) == 4


def test_durable_budget_and_overlap(accounts, monkeypatch):
    monkeypatch.setattr(settings, "AI_DAILY_TOKEN_BUDGET", 1000)
    monkeypatch.setattr(settings, "AI_USER_DAILY_BUDGET", 1000)
    with ai_scope("test"):
        reserve({"question":"profile"}, 300)
        with pytest.raises(HTTPException) as exc:
            reserve({"question":"profile"}, 300)
        assert exc.value.status_code == 429
        with pytest.raises(HTTPException):
            with ai_scope("other"):
                pytest.fail("another AI request entered")
    with SessionLocal() as db:
        counts = list(db.scalars(select(AIUsage.units)))
        assert len(counts) == 2 and counts[0] == counts[1] and counts[0] < 1000
    from app.ops.maintenance import maintenance_lock
    with maintenance_lock(), pytest.raises(HTTPException) as exc:
        with maintenance_lock():
            pytest.fail("second maintenance task acquired lock")
    assert exc.value.status_code == 409
    assert client.post("/ops/maintenance/sync", headers=accounts[0]).status_code == 403


def test_concurrent_reads(accounts):
    with ThreadPoolExecutor(4) as pool:
        statuses = list(pool.map(lambda _: client.get("/jobs", headers=accounts[0]).status_code, range(16)))
    assert statuses == [200] * 16

def test_browser_origin_and_validation_details():
    def preflight(origin):
        return client.options("/auth/me", headers={"origin":origin, "access-control-request-method":"GET",
                                                   "access-control-request-headers":"authorization"})
    assert preflight(settings.FRONTEND_ORIGIN).headers["access-control-allow-origin"] == settings.FRONTEND_ORIGIN
    assert "access-control-allow-origin" not in preflight("https://other.example.org").headers
    value = "private-value-not-an-email"
    result = client.post("/auth/login", json={"email":value, "password":"x"})
    assert result.status_code == 422 and value not in result.text
