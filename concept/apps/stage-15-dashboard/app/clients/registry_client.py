"""HTTP client for the Agent Registry internal service."""

import logging
from typing import Optional

import httpx

from app.config import get_settings
from app.models.agents import AgentCard

logger = logging.getLogger(__name__)

# Module-level HTTP client for connection pooling
_http_client: Optional[httpx.AsyncClient] = None


def get_http_client() -> httpx.AsyncClient:
    """Get or create the shared async HTTP client."""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        settings = get_settings()
        _http_client = httpx.AsyncClient(
            base_url=settings.registry_url,
            timeout=httpx.Timeout(10.0, connect=5.0),
        )
        logger.info("Created HTTP client for registry at %s", settings.registry_url)
    return _http_client


async def close_http_client():
    """Close the shared HTTP client on shutdown."""
    global _http_client
    if _http_client is not None and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None
        logger.info("Registry HTTP client closed.")


async def fetch_agents(status_filter: str | None = None) -> list[AgentCard]:
    """
    Fetch agent cards from the Agent Registry service.

    Args:
        status_filter: Optional status filter (e.g. 'active').

    Returns:
        List of AgentCard objects.
    """
    client = get_http_client()
    params = {}
    if status_filter:
        params["status"] = status_filter

    try:
        response = await client.get("/agents", params=params)
        response.raise_for_status()

        data = response.json()
        # Handle both list response and wrapped response
        agents_data = data if isinstance(data, list) else data.get("agents", [])
        return [AgentCard(**agent) for agent in agents_data]

    except httpx.ConnectError:
        logger.warning(
            "Cannot connect to Agent Registry. Service may not be running."
        )
        return []
    except httpx.HTTPStatusError as e:
        logger.error(
            "Agent Registry returned HTTP %d: %s",
            e.response.status_code,
            e.response.text[:200],
        )
        return []
    except Exception as e:
        logger.error("Error fetching agents from registry: %s", str(e))
        return []


async def fetch_agent(agent_id: str) -> AgentCard | None:
    """Fetch a single agent card by ID."""
    client = get_http_client()

    try:
        response = await client.get(f"/agents/{agent_id}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return AgentCard(**response.json())
    except Exception as e:
        logger.error("Error fetching agent '%s': %s", agent_id, str(e))
        return None