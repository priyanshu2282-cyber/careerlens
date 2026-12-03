import httpx
from fastapi import HTTPException
from app.core.config import settings
from app.services.agent_safety import post_with_short_retry


def groq_complete(messages, tools):
    if not settings.GROQ_API_KEY:
        raise HTTPException(503, 'Groq API key is missing')
    payload = {'model': settings.GROQ_MODEL, 'messages': messages,
               'tools': tools, 'tool_choice': 'auto', 'parallel_tool_calls': False,
               'max_completion_tokens': 1500}
    if settings.GROQ_MODEL.startswith('openai/gpt-oss-'):
        payload['reasoning_effort'] = 'low'
    try:
        response = post_with_short_retry(lambda: httpx.post(
            'https://api.groq.com/openai/v1/chat/completions',
            headers={'Authorization': f'Bearer {settings.GROQ_API_KEY}'},
            json=payload, timeout=45.0))
        choice = response.json()['choices'][0]
        if choice['finish_reason'] not in ('stop', 'tool_calls'):
            raise ValueError('Incomplete answer')
        msg = choice['message']
        if not isinstance(msg, dict):
            raise ValueError('Invalid message')
        return msg
    except httpx.TimeoutException:
        raise HTTPException(504, 'Career agent provider timed out')
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f'Career agent provider HTTP {exc.response.status_code}')
    except (httpx.RequestError, ValueError, KeyError, IndexError, TypeError):
        raise HTTPException(502, 'Invalid career agent provider response')
