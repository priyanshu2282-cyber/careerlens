from app.services.provider_http import provider_post
from app.core.ai_usage import remaining_timeout, current_actor
import math
from collections import OrderedDict
from hashlib import sha256
from threading import Lock
from time import monotonic

import httpx
from fastapi import HTTPException
from app.core.config import settings

MODEL = '@cf/baai/bge-base-en-v1.5'
DIMENSIONS = 768


_cache = OrderedDict()
_cache_lock = Lock()


def embed_texts(texts: list[str]) -> list[list[float]]:
    if len(texts) != 1:
        return _fetch_embeddings(texts)
    # Hash exact effective input, model and actor. Replacing a profile changes the key.
    key = (current_actor(), MODEL, sha256(texts[0][:1200].encode()).digest())
    with _cache_lock:
        record = _cache.get(key)
        if record and record[0] > monotonic():
            _cache.move_to_end(key)
            return [record[1]]
    vectors = _fetch_embeddings(texts)
    with _cache_lock:
        _cache[key] = (monotonic() + 600, vectors[0])
        if len(_cache) > 128:
            _cache.popitem(last=False)
    return vectors


def _fetch_embeddings(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    if not settings.CLOUDFLARE_ACCOUNT_ID or not settings.CLOUDFLARE_API_TOKEN:
        raise HTTPException(503, 'Cloudflare credentials missing')
    url = f'https://api.cloudflare.com/client/v4/accounts/{settings.CLOUDFLARE_ACCOUNT_ID}/ai/run/{MODEL}'
    try:
        payload = {"text": [s[:1200] for s in texts], "pooling": "cls"}
        response = provider_post(url, headers={'Authorization': f'Bearer {settings.CLOUDFLARE_API_TOKEN}'},
                              json=payload, timeout=remaining_timeout(35))
        response.raise_for_status()
        payload = response.json()
        if not payload.get('success'):
            raise ValueError('Provider failure')
        vectors = payload['result']['data']
        if len(vectors) != len(texts):
            raise ValueError('Unexpected vector count')
        if any(len(v) != DIMENSIONS or not all(math.isfinite(x) for x in v)
               or not any(v) for v in vectors):
            raise ValueError('Invalid embedding')
        return vectors
    except httpx.TimeoutException:
        raise HTTPException(504, 'Embedding provider timed out')
    except httpx.HTTPStatusError as exc:
        raise HTTPException(503 if exc.response.status_code == 429 else 502,
                            f'Embedding provider HTTP {exc.response.status_code}')
    except (httpx.RequestError, ValueError, KeyError, TypeError):
        raise HTTPException(502, 'Invalid embedding provider response')
