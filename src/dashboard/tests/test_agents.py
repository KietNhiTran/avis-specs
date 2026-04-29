"""Tests for Agent Registry endpoint (#65)."""
from __future__ import annotations


MOCK_AGENTS = [
    {
        "id": "agent-orchestrator",
        "agentId": "agent-orchestrator",
        "name": "Orchestrator",
        "description": "Routes requests",
        "version": "0.1.0",
        "status": "active",
        "capabilities": ["routing"],
        "endpoint": "https://example.com",
        "protocol": "a2a",
        "registeredAt": "2026-04-01T00:00:00Z",
        "lastHeartbeat": "2026-04-01T00:00:00Z",
    },
    {
        "id": "agent-climate",
        "agentId": "agent-climate",
        "name": "Climate Agent",
        "description": "Climate risk",
        "version": "0.1.0",
        "status": "active",
        "capabilities": ["climate"],
        "endpoint": "",
        "protocol": "a2a",
        "registeredAt": "2026-04-01T00:00:00Z",
        "lastHeartbeat": "2026-04-01T00:00:00Z",
    },
]


class TestAgentRegistry:
    def test_get_registry(self, client, mock_cosmos):
        mock_cosmos.get_all_agents.return_value = MOCK_AGENTS
        resp = client.get("/api/v1/agents/registry")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 2
        assert len(data["agents"]) == 2
        assert data["agents"][0]["name"] == "Orchestrator"

    def test_get_registry_empty(self, client, mock_cosmos):
        mock_cosmos.get_all_agents.return_value = []
        resp = client.get("/api/v1/agents/registry")
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    def test_get_registry_cosmos_unavailable(self, client):
        import dashboard_app.app as app_module
        app_module._cosmos = None
        resp = client.get("/api/v1/agents/registry")
        assert resp.status_code == 503
