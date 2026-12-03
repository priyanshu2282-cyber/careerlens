import httpx
import pytest
from fastapi import HTTPException
from app.services.agent_safety import guard_result, post_with_short_retry, retrieval_metrics, retry_seconds


def response(status, delay=None):
    return httpx.Response(status, headers={} if delay is None else {'Retry-After': str(delay)}, request=httpx.Request('POST', 'https://example.com'))


def test_short_retry():
    responses = iter([response(429, 1), response(200)])
    delays = []
    assert post_with_short_retry(lambda: next(responses), delays.append).status_code == 200
    assert delays == [1]


def test_long_retry_is_returned_not_waited():
    with pytest.raises(HTTPException) as error:
        post_with_short_retry(lambda: response(429, 35), lambda _: pytest.fail('must not sleep'))
    assert error.value.status_code == 503
    assert error.value.headers['Retry-After'] == '35'


def test_retry_is_bounded():
    delays = []
    with pytest.raises(HTTPException):
        post_with_short_retry(lambda: response(429, 1), delays.append)
    assert delays == [1]


def test_invalid_retry_header():
    assert retry_seconds(response(429, 'bad')) == 60
    assert retry_seconds(response(429, 'inf')) == 60


def test_grounded_references():
    result = {'answer': 'See [Job:7] https://example.com/job', 'sources': [{'id': 7, 'apply_url': 'https://example.com/job'}], 'tools_used': []}
    assert guard_result(result) == result


@pytest.mark.parametrize('answer', ['See [job:8]', 'Apply https://evil.example/job'])
def test_unsupported_references(answer):
    result = {'answer': answer, 'sources': [{'id': 7, 'apply_url': 'https://example.com/job'}], 'tools_used': []}
    guarded = guard_result(result)
    assert 'could not verify' in guarded['answer']
    assert guarded['sources'] == result['sources']


def test_synthetic_retrieval_metrics():
    assert retrieval_metrics([7, 8, 9], [7, 9, 10, 11], 3) == {'precision_at_k': 2/3, 'recall_at_k': .5}
    assert retrieval_metrics([], [], 3)['recall_at_k'] is None
