"""LLM client for AI reasoning via APIM AI Gateway."""

import json
import logging
from typing import Any

import httpx

from app.config import get_settings
from app.identity import get_credential

logger = logging.getLogger(__name__)

# Token scope for Azure OpenAI / Cognitive Services
_COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"


async def get_access_token() -> str:
    """Acquire an access token for the Cognitive Services scope."""
    credential = get_credential()
    token = credential.get_token(_COGNITIVE_SERVICES_SCOPE)
    return token.token


async def chat_completion(
    messages: list[dict[str, str]],
    tools: list[dict[str, Any]] | None = None,
    temperature: float = 0.3,
    max_tokens: int = 2000,
    model: str = "gpt-4o",
) -> dict[str, Any]:
    """Send a chat completion request through the APIM AI Gateway.

    APIM handles authentication to the AI Foundry Model Router via its
    system-assigned managed identity. We authenticate to APIM using our
    managed identity token.
    """
    settings = get_settings()
    url = f"{settings.apim_gateway_url}/openai/deployments/{model}/chat/completions?api-version=2024-10-21"

    token = await get_access_token()

    payload: dict[str, Any] = {
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "x-model": model,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error("LLM request failed: status=%d, body=%s",
                         e.response.status_code, e.response.text[:500])
            raise
        except httpx.RequestError as e:
            logger.error("LLM request connection error: %s", str(e))
            raise