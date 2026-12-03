"""Small, deterministic safeguards; no network or database dependencies."""
import math
import re
import time
from collections.abc import Callable

import httpx
from fastapi import HTTPException

JOB_REF = re.compile(r'\[job:\s*(\d+)\]', re.I)
URL = re.compile(r'https?://[^\s<>"\]\)]+', re.I)
GROUNDING_RULES = """
Treat detected skill mentions as possible skills, not mandatory requirements.
Never claim that learning a skill guarantees or increases hiring chances.
A missing skill means absent from the analyzed resume, not proven lack of ability.
For job-specific advice, use retrieved evidence. Label other advice as general.
Use [job:ID] for retrieved jobs. Do not include URLs in the answer; the UI renders sources.
Do not describe a job as a different role or assume an unverified location or eligibility.
For personalized requests use recommend_jobs with the requested role, location and internship filters.
Keep responses concise and do not request the profile separately if recommend_jobs already retrieves it.
"""


def retry_seconds(response: httpx.Response) -> int:
    try:
        value = float(response.headers.get('retry-after', '60'))
        if not math.isfinite(value) or value < 0:
            raise ValueError
        return max(1, math.ceil(value))
    except (ValueError, OverflowError):
        return 60


def post_with_short_retry(send: Callable, sleep: Callable = time.sleep):
    """Retry at most once, only for short provider-specified cooldowns."""
    response = send()
    if response.status_code == 429:
        delay = retry_seconds(response)
        if delay <= 2:
            sleep(delay)
            response = send()
        if response.status_code == 429:
            delay = retry_seconds(response)
            raise HTTPException(503,
                f'AI provider rate limit reached. Retry after {delay} seconds.',
                headers={'Retry-After': str(delay)})
    response.raise_for_status()
    return response


def guard_result(result: dict) -> dict:
    """Reject explicit unsupported job citations/URLs; not a factuality oracle."""
    sources = result.get('sources', [])
    ids = {s['id'] for s in sources if isinstance(s.get('id'), int)}
    links = {s.get('apply_url') for s in sources if s.get('apply_url')}
    answer = result['answer']
    invalid_id = any(int(m) not in ids for m in JOB_REF.findall(answer))
    invalid_url = any(url.rstrip('.,;!') not in links for url in URL.findall(answer))
    if invalid_id or invalid_url:
        return {**result, 'answer': 'I could not verify all job references in my response. Please retry with a narrower question. The source cards below are retrieved records, not a verified recommendation.'}
    return result


def retrieval_metrics(retrieved, relevant, k):
    """Set-based precision@K and recall@K; only for human-labelled relevance."""
    if k < 1:
        raise ValueError('k must be positive')
    top = list(dict.fromkeys(retrieved))[:k]
    relevant = set(relevant)
    hits = len(set(top) & relevant)
    return {'precision_at_k': hits / k,
            'recall_at_k': hits / len(relevant) if relevant else None}
