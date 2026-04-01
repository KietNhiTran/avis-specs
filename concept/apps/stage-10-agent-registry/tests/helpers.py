"""Shared test data for stage-10-agent-registry tests."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models import AgentCard, AgentStatus


def make_agent_card(**overrides: Any) -> AgentCard:
    """Build a valid AgentCard with sensible defaults, overridable via kwargs."""
    now = datetime.now(timezone.utc).isoformat()
    defaults: dict[str, Any] = {
        "agentId": "climate-agent-001",
        "name": "Climate Agent",
        "description": "Provides weather and climate advisory for rice farming",
        "status": AgentStatus.ACTIVE,
        "version": "1.0.0",
        "endpoint": "https://zd-ca-climate-dev-ase.internal/api",
        "capabilities": ["weather-forecast", "crop-advisory"],
        "inputSchema": {"type": "object"},
        "outputSchema": {"type": "object"},
        "metadata": {
            "provider_organization": "AVIS Platform",
            "provider_url": "https://avis.example.com",
            "documentationUrl": "https://docs.avis.example.com/climate",
        },
        "createdAt": now,
        "updatedAt": now,
        "lastHeartbeat": None,
    }
    defaults.update(overrides)
    return AgentCard(**defaults)


SAMPLE_AGENT = make_agent_card()

SAMPLE_AGENT_MINIMAL = make_agent_card(
    agentId="minimal-agent",
    name="Minimal Agent",
    description="",
    endpoint="",
    capabilities=[],
    metadata={},
)
