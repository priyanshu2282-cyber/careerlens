import asyncio
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException

from app.core.ai_usage import remaining_timeout, reserve
from app.services.agent_safety import retry_seconds

_lock = Lock()
_failures = {}


def provider_post(url, *, headers, json, timeout):
    """Bound elapsed time and response size and briefly pause a failing provider."""
    host = urlsplit(url).hostname
    with _lock:
        _, until = _failures.get(host, (0, 0))
    if until > monotonic():
        raise HTTPException(503, "AI provider is cooling down", headers={"Retry-After": str(max(1, int(until - monotonic()) + 1))})

    reserve(json, json.get("max_completion_tokens", json.get("max_output_tokens", 0)))

    async def send():
        async with asyncio.timeout(remaining_timeout(timeout)):
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("POST", url, headers=headers, json=json) as response:
                    content = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(content) + len(chunk) > 2 * 1024 * 1024:
                            raise HTTPException(502, "AI provider response too large")
                        content.extend(chunk)
                    return httpx.Response(response.status_code,
                                          headers={"retry-after": response.headers.get("retry-after", "60")},
                                          content=bytes(content), request=response.request)

    def record_failure():
        with _lock:
            count, _ = _failures.get(host, (0, 0))
            _failures[host] = (count + 1, monotonic() + 30 if count >= 2 else 0)

    try:
        response = asyncio.run(send())
    except TimeoutError:
        record_failure()
        raise HTTPException(504, "AI request deadline reached")
    except httpx.RequestError:
        record_failure()
        raise
    if response.status_code >= 500:
        record_failure()
    elif response.status_code == 429:
        with _lock:
            _failures[host] = (0, monotonic() + min(retry_seconds(response), 300))
    else:
        with _lock:
            _failures.pop(host, None)
    return response
