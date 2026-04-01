"""AI client for LLM reasoning via APIM AI Gateway to Foundry Model Router."""

import httpx
from app.config import get_settings
from app.identity import get_credential
import structlog

logger = structlog.get_logger()

_http_client: httpx.AsyncClient | None = None


async def get_http_client() -> httpx.AsyncClient:
    """Get or create the shared async HTTP client."""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(timeout=60.0)
    return _http_client


async def close_http_client() -> None:
    """Close the HTTP client on shutdown."""
    global _http_client
    if _http_client and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None


async def _get_access_token() -> str:
    """Obtain an access token for Azure Cognitive Services."""
    credential = get_credential()
    token = credential.get_token("https://cognitiveservices.azure.com/.default")
    return token.token


async def chat_completion(
    messages: list[dict],
    tools: list[dict] | None = None,
    temperature: float = 0.3,
    max_tokens: int = 2000,
) -> dict:
    """Call the APIM AI Gateway for LLM chat completion.

    Args:
        messages: Chat messages in OpenAI format.
        tools: Optional function calling tools.
        temperature: Sampling temperature.
        max_tokens: Maximum response tokens.

    Returns:
        The completion response as a dictionary.
    """
    settings = get_settings()
    token = await _get_access_token()

    url = f"{settings.apim_gateway_url}/openai/deployments/gpt-4o-router/chat/completions"
    params = {"api-version": "2024-10-21"}

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    body: dict = {
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"

    client = await get_http_client()

    try:
        response = await client.post(url, json=body, headers=headers, params=params)
        response.raise_for_status()
        result = response.json()
        logger.info(
            "LLM completion succeeded",
            model=result.get("model", "unknown"),
            usage=result.get("usage", {}),
        )
        return result
    except httpx.HTTPStatusError as e:
        logger.error(
            "LLM completion failed",
            status_code=e.response.status_code,
            detail=e.response.text[:500],
        )
        raise
    except Exception as e:
        logger.error("LLM completion error", error=str(e))
        raise


async def generate_embedding(text: str) -> list[float]:
    """Generate an embedding vector for the given text.

    Args:
        text: Text to embed.

    Returns:
        Embedding vector as list of floats.
    """
    settings = get_settings()
    token = await _get_access_token()

    url = f"{settings.apim_gateway_url}/openai/deployments/text-embedding-ada-002/embeddings"
    params = {"api-version": "2024-10-21"}

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    body = {"input": text}

    client = await get_http_client()

    try:
        response = await client.post(url, json=body, headers=headers, params=params)
        response.raise_for_status()
        result = response.json()
        return result["data"][0]["embedding"]
    except Exception as e:
        logger.warning("Embedding generation failed, proceeding without vector", error=str(e))
        return []