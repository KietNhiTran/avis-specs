"""Unit tests for app.models — Pydantic model validation and serialization."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models import (
    AgentCard,
    AgentCardBase,
    AgentCardCreate,
    AgentStatus,
    DiscoverRequest,
    DiscoverResponse,
    HeartbeatResponse,
)


class TestAgentCardBase:
    """AgentCardBase field validation."""

    def test_defaults(self) -> None:
        card = AgentCardBase(name="Test")
        assert card.name == "Test"
        assert card.description == ""
        assert card.status == AgentStatus.ACTIVE
        assert card.version == "1.0.0"
        assert card.capabilities == []
        assert card.input_schema == {}
        assert card.output_schema == {}
        assert card.metadata == {}

    def test_name_is_required(self) -> None:
        with pytest.raises(ValidationError):
            AgentCardBase()  # type: ignore[call-arg]

    def test_alias_serialization(self) -> None:
        card = AgentCardBase(name="X", inputSchema={"type": "object"})
        data = card.model_dump(by_alias=True)
        assert "inputSchema" in data
        assert "outputSchema" in data


class TestAgentCardCreate:
    """AgentCardCreate requires agentId."""

    def test_valid(self) -> None:
        card = AgentCardCreate(agentId="agent-1", name="Agent 1")
        assert card.agent_id == "agent-1"

    def test_agent_id_required(self) -> None:
        with pytest.raises(ValidationError):
            AgentCardCreate(name="Agent 1")  # type: ignore[call-arg]


class TestAgentCard:
    """Full AgentCard with timestamps."""

    def test_timestamps_auto_populated(self) -> None:
        card = AgentCard(agentId="a1", name="A1")
        assert card.created_at is not None
        assert card.updated_at is not None
        assert card.last_heartbeat is None

    def test_alias_round_trip(self) -> None:
        card = AgentCard(agentId="a1", name="A1")
        data = card.model_dump(by_alias=True)
        restored = AgentCard(**data)
        assert restored.agent_id == "a1"


class TestAgentStatus:
    """AgentStatus enum values."""

    def test_values(self) -> None:
        assert AgentStatus.ACTIVE.value == "active"
        assert AgentStatus.INACTIVE.value == "inactive"
        assert AgentStatus.PLANNED.value == "planned"
        assert AgentStatus.DEGRADED.value == "degraded"


class TestDiscoverRequest:
    """DiscoverRequest validation."""

    def test_valid(self) -> None:
        req = DiscoverRequest(capabilities=["weather"])
        assert req.capabilities == ["weather"]
        assert req.status == AgentStatus.ACTIVE

    def test_capabilities_required(self) -> None:
        with pytest.raises(ValidationError):
            DiscoverRequest()  # type: ignore[call-arg]


class TestDiscoverResponse:
    """DiscoverResponse serialization."""

    def test_empty(self) -> None:
        resp = DiscoverResponse()
        data = resp.model_dump(by_alias=True)
        assert data["matchedAgents"] == []
        assert data["totalMatched"] == 0


class TestHeartbeatResponse:
    """HeartbeatResponse serialization."""

    def test_alias(self) -> None:
        resp = HeartbeatResponse(
            agentId="a1",
            lastHeartbeat="2026-04-01T00:00:00Z",
            status="heartbeat_recorded",
        )
        data = resp.model_dump(by_alias=True)
        assert data["agentId"] == "a1"
        assert data["lastHeartbeat"] == "2026-04-01T00:00:00Z"
