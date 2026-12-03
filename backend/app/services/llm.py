from app.services.provider_http import provider_post
from app.core.ai_usage import remaining_timeout
import httpx

from fastapi import HTTPException
from app.core.config import settings


def generate_json(system_prompt: str, user_prompt: str):
    provider = settings.LLM_PROVIDER.lower()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    if provider == "groq":
        api_key = settings.GROQ_API_KEY
        url = "https://api.groq.com/openai/v1/chat/completions"

        payload = {
            "model": settings.GROQ_MODEL,
            "messages": messages,
            "response_format": {"type": "json_object"},
            "max_completion_tokens": 6000
        }

    elif provider == "grok":
        api_key = settings.GROK_API_KEY
        url = "https://api.x.ai/v1/responses"

        payload = {
            "model": settings.GROK_MODEL,
            "input": messages,
            "text": {
                "format": {"type": "json_object"}
            },
            "store": False,
            "max_output_tokens": 6000
        }

    else:
        raise HTTPException(503, "Unsupported LLM provider")

    if not api_key:
        raise HTTPException(503, f"{provider} API key is missing")

    try:
        response = provider_post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=remaining_timeout(75)
        )

        response.raise_for_status()
        data = response.json()

        if provider == "groq":
            choice = data["choices"][0]

            if choice["finish_reason"] != "stop":
                raise ValueError("Incomplete response")

            content = choice["message"]["content"]

        else:
            if data.get("status") != "completed":
                raise ValueError("Incomplete response")

            content = "".join(
                part["text"]
                for item in data.get("output", [])
                if item["type"] == "message"
                for part in item.get("content", [])
                if part["type"] == "output_text"
            )

        if not content:
            raise ValueError("Empty response")

        return content

    except httpx.TimeoutException:
        raise HTTPException(504, "AI provider timed out")

    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code

        if status == 429:
            raise HTTPException(503, "AI provider rate limit reached")

        raise HTTPException(502, f"AI provider failed: HTTP {status}")

    except (httpx.RequestError, ValueError, KeyError, IndexError, TypeError):
        raise HTTPException(502, "Invalid AI provider response")