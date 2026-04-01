"""HTTP client for the Orchestrator Agent.

Forwards transcribed farmer text to the Orchestrator and receives
the composed agent response.
"""

import logging

import httpx

from src.app.config import get_settings
from src.app.telemetry import get_tracer

logger = logging.getLogger(__name__)
tracer = get_tracer()

_client: httpx.AsyncClient | None = None


def _get_http_client() -> httpx.AsyncClient:
    """Get or create the async HTTP client."""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))
    return _client


async def send_to_orchestrator(
    farmer_id: str,
    session_id: str,
    text: str,
) -> str:
    """Send transcribed text to the Orchestrator and return the response.

    Args:
        farmer_id: Authenticated farmer identifier.
        session_id: Current voice session identifier.
        text: Transcribed Vietnamese text from STT.

    Returns:
        Orchestrator's composed text response for TTS synthesis.
    """
    with tracer.start_as_current_span("orchestrator.send") as span:
        settings = get_settings()
        url = f"{settings.orchestrator_url}/orchestrate"

        span.set_attribute("orchestrator.url", url)
        span.set_attribute("orchestrator.farmer_id", farmer_id)
        span.set_attribute("orchestrator.text_length", len(text))

        payload = {
            "farmerId": farmer_id,
            "sessionId": session_id,
            "text": text,
        }

        try:
            client = _get_http_client()
            response = await client.post(url, json=payload)
            response.raise_for_status()

            data = response.json()
            response_text = data.get("response", "")

            logger.info(
                "Orchestrator response received: %d characters",
                len(response_text),
            )
            span.set_attribute("orchestrator.response_length", len(response_text))
            return response_text

        except httpx.HTTPStatusError as e:
            logger.error(
                "Orchestrator HTTP error: status=%d, detail=%s",
                e.response.status_code,
                e.response.text[:200],
            )
            span.record_exception(e)
            raise
        except httpx.RequestError as e:
            logger.error("Orchestrator connection error: %s", e)
            span.record_exception(e)
            raise


async def close_client() -> None:
    """Close the HTTP client on shutdown."""
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
        _client = None