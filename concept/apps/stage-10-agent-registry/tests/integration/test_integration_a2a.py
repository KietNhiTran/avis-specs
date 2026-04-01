"""Integration tests for A2A endpoints — exercises the full HTTP → route → adapter pipeline."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from tests.helpers import SAMPLE_AGENT, SAMPLE_AGENT_MINIMAL


pytestmark = pytest.mark.asyncio


class TestWellKnownAgentCard:
    """GET /.well-known/agent-card.json"""

    async def test_returns_list_of_a2a_cards(self, client: AsyncClient) -> None:
        resp = await client.get("/.well-known/agent-card.json")
        assert resp.status_code == 200

        body = resp.json()
        assert isinstance(body, list)
        assert len(body) == 1

        card = body[0]
        assert card["name"] == SAMPLE_AGENT.name
        assert "supportedInterfaces" in card
        assert "skills" in card
        assert "capabilities" in card

    async def test_a2a_card_has_correct_skill_count(self, client: AsyncClient) -> None:
        resp = await client.get("/.well-known/agent-card.json")
        card = resp.json()[0]
        assert len(card["skills"]) == len(SAMPLE_AGENT.capabilities)

    async def test_empty_registry_returns_empty_list(
        self, client: AsyncClient, mock_repo
    ) -> None:
        mock_repo.list_agents = AsyncMock(return_value=[])
        resp = await client.get("/.well-known/agent-card.json")
        assert resp.status_code == 200
        assert resp.json() == []


class TestGetA2ACard:
    """GET /agents/{agent_id}/a2a-card"""

    async def test_returns_single_a2a_card(self, client: AsyncClient) -> None:
        resp = await client.get("/agents/climate-agent-001/a2a-card")
        assert resp.status_code == 200

        card = resp.json()
        assert card["name"] == SAMPLE_AGENT.name
        assert card["version"] == SAMPLE_AGENT.version
        assert card["url"] == SAMPLE_AGENT.endpoint
        assert "supportedInterfaces" in card
        assert "skills" in card
        assert "defaultInputModes" in card
        assert "defaultOutputModes" in card

    async def test_provider_in_response(self, client: AsyncClient) -> None:
        resp = await client.get("/agents/climate-agent-001/a2a-card")
        card = resp.json()
        assert card["provider"]["organization"] == "AVIS Platform"

    async def test_not_found_returns_404(
        self, client: AsyncClient, mock_repo
    ) -> None:
        mock_repo.get_agent = AsyncMock(return_value=None)
        resp = await client.get("/agents/nonexistent/a2a-card")
        assert resp.status_code == 404
        assert "nonexistent" in resp.json()["detail"]

    async def test_minimal_agent_card_is_valid(
        self, client: AsyncClient, mock_repo
    ) -> None:
        mock_repo.get_agent = AsyncMock(return_value=SAMPLE_AGENT_MINIMAL)
        resp = await client.get("/agents/minimal-agent/a2a-card")
        assert resp.status_code == 200

        card = resp.json()
        assert card["skills"] == []
        assert card["supportedInterfaces"] == []


class TestA2ACardDoesNotBreakExistingRoutes:
    """Verify that internal CRUD routes still work alongside A2A routes."""

    async def test_internal_list_agents_still_works(self, client: AsyncClient) -> None:
        resp = await client.get("/agents")
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body, list)
        # Internal format — has agentId, capabilities as list[str], etc.
        assert "agentId" in body[0]
        assert isinstance(body[0]["capabilities"], list)

    async def test_internal_get_agent_still_works(self, client: AsyncClient) -> None:
        resp = await client.get("/agents/climate-agent-001")
        assert resp.status_code == 200
        body = resp.json()
        assert body["agentId"] == "climate-agent-001"
        # Must NOT have A2A-specific keys
        assert "supportedInterfaces" not in body
        assert "skills" not in body
