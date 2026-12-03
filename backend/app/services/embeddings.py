import math

import httpx
from fastapi import HTTPException
from app.core.config import settings

MODEL = '@cf/baai/bge-base-en-v1.5'
DIMENSIONS = 768


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    if not settings.CLOUDFLARE_ACCOUNT_ID or not settings.CLOUDFLARE_API_TOKEN:
        raise HTTPException(503, 'Cloudflare credentials missing')
    url = f'https://api.cloudflare.com/client/v4/accounts/{settings.CLOUDFLARE_ACCOUNT_ID}/ai/run/{MODEL}'
    try:
        response = httpx.post(url, headers={'Authorization': f'Bearer {settings.CLOUDFLARE_API_TOKEN}'},
                              json={'text': [s[:1200] for s in texts], 'pooling': 'cls'}, timeout=45)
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
