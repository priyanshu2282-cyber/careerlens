import asyncio
import json
import logging
from time import monotonic
from uuid import uuid4

from fastapi import HTTPException
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from app.core.config import settings
from app.core.limits import limits

log = logging.getLogger("careerlens")
if not log.handlers:
    log.addHandler(logging.StreamHandler())
log.setLevel(settings.LOG_LEVEL)
log.propagate = False


class RequestControls:
    """Bound the body before parsing, including uploads with no Content-Length."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        start = monotonic()
        rid = uuid4().hex
        status = 500
        started = False

        async def respond(message):
            nonlocal status, started
            if message["type"] == "http.response.start":
                started = True
                status = message["status"]
                h = MutableHeaders(scope=message)
                h["X-Request-ID"] = rid
                h["Cache-Control"] = "no-store"
                h["X-Content-Type-Options"] = "nosniff"
                h["X-Frame-Options"] = "DENY"
                h["Referrer-Policy"] = "no-referrer"
                if settings.hosted:
                    h["Strict-Transport-Security"] = "max-age=31536000"
                    h["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
            await send(message)

        try:
            path = scope["path"].rstrip("/")
            if path in ("/auth/register", "/auth/login"):
                ip = (scope.get("client") or ("unknown",))[0]
                limits.check(path, ip, 12 if path.endswith("login") else 5)
            if scope["method"] in {"POST", "PUT", "PATCH", "DELETE"}:
                cap = settings.MAX_REQUEST_BODY_BYTES if path == "/resume/upload" else min(settings.MAX_REQUEST_BODY_BYTES, 131072)
                length = Headers(scope=scope).get("content-length")
                if length and (not length.isdecimal() or len(length) > 12 or int(length) > cap):
                    raise HTTPException(413, "Request body too large")
                body = bytearray()
                async with asyncio.timeout(35):
                    while True:
                        event = await receive()
                        if event["type"] == "http.disconnect":
                            return
                        chunk = event.get("body", b"")
                        if len(body) + len(chunk) > cap:
                            raise HTTPException(413, "Request body too large")
                        body.extend(chunk)
                        if not event.get("more_body"):
                            break

                async def replay():
                    nonlocal body
                    if body is None:
                        return await receive()
                    data, body = bytes(body), None
                    return {"type": "http.request", "body": data, "more_body": False}

                await self.app(scope, replay, respond)
            else:
                await self.app(scope, receive, respond)
        except HTTPException as exc:
            await JSONResponse({"detail": exc.detail}, exc.status_code, headers=exc.headers)(scope, receive, respond)
        except TimeoutError:
            if started:
                raise
            await JSONResponse({"detail": "Request timed out"}, 408)(scope, receive, respond)
        except Exception as exc:
            log.error(json.dumps({"event": "exception", "request_id": rid, "type": type(exc).__name__}))
            if started:
                raise
            await JSONResponse({"detail": "Internal server error", "request_id": rid}, 500)(scope, receive, respond)
        finally:
            route = getattr(scope.get("route"), "path", "unmatched")
            log.info(json.dumps({"event": "request", "request_id": rid, "route": route, "method": scope["method"],
                                 "status": status, "ms": round(1000 * (monotonic() - start))}))
