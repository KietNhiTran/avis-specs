"""Integration tests for Climate Agent API endpoints.

Uses FastAPI TestClient + mocked Cosmos and Agent dependencies.
"""
from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def mock_cosmos_service():
    """Create a mock CosmosService."""
    svc = MagicMock()
    svc.check_health.return_value = True
    svc.get_weather_observations.return_value = []
    svc.get_alerts_by_region.return_value = []
    svc.get_all_region_ids.return_value = ["VN-CT-codo"]
    svc.create_alert.return_value = {}
    svc.register_agent.return_value = {}
    return svc


@pytest.fixture
def client(mock_cosmos_service):
    """Create a FastAPI TestClient with mocked dependencies."""
    # Mock the agent module to avoid importing AzureAISearchContextProvider at
    # module level (requires live Azure credentials).
    mock_agent_module = MagicMock()
    mock_agent_module.build_agent = MagicMock(return_value=MagicMock())
    sys.modules["climate_agent.agent"] = mock_agent_module

    import importlib
    import climate_agent.app as app_module

    importlib.reload(app_module)

    # Replace lifespan with a no-op to avoid startup side effects
    @asynccontextmanager
    async def noop_lifespan(app):
        yield

    app_module.app.router.lifespan_context = noop_lifespan

    # Patch module-level singletons
    app_module._cosmos = mock_cosmos_service
    mock_agent = MagicMock()
    mock_result = MagicMock()
    mock_result.content = '{"alertId":"alert-test","regionId":"VN-CT-codo","farmerId":"f-001","severity":0,"severityLabel":"None","hazardType":"none","title":"No risk","description":"Normal","remediation":"","sourceReferences":[]}'
    mock_agent.run = AsyncMock(return_value=mock_result)
    app_module._agent = mock_agent

    with TestClient(app_module.app, raise_server_exceptions=False) as tc:
        yield tc

    # Reset
    app_module._cosmos = None
    app_module._agent = None
    del sys.modules["climate_agent.agent"]


class TestHealthz:
    def test_liveness_always_200(self, client):
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"


class TestReadyz:
    def test_readiness_healthy(self, client):
        resp = client.get("/readyz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ready"

    def test_readiness_unhealthy(self, client, mock_cosmos_service):
        mock_cosmos_service.check_health.return_value = False
        resp = client.get("/readyz")
        assert resp.status_code == 503


class TestAssessEndpoint:
    def test_assess_returns_structured_response(self, client):
        resp = client.post(
            "/api/v1/assess",
            json={"farmerId": "f-001", "regionId": "VN-CT-codo"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "correlationId" in data
        assert "severity" in data
        assert "metadata" in data
        assert data["metadata"]["processingTimeMs"] >= 0

    def test_assess_missing_fields_returns_422(self, client):
        resp = client.post("/api/v1/assess", json={})
        assert resp.status_code == 422


class TestAlertsEndpoint:
    def test_get_alerts_empty(self, client):
        resp = client.get("/api/v1/alerts/VN-CT-codo")
        assert resp.status_code == 200
        data = resp.json()
        assert data["regionId"] == "VN-CT-codo"
        assert data["count"] == 0
        assert data["alerts"] == []

    def test_get_alerts_with_data(self, client, mock_cosmos_service):
        mock_cosmos_service.get_alerts_by_region.return_value = [
            {"id": "alert-001", "regionId": "VN-CT-codo", "severity": 2}
        ]
        resp = client.get("/api/v1/alerts/VN-CT-codo")
        data = resp.json()
        assert data["count"] == 1


class TestScanEndpoint:
    def test_scan_default_regions(self, client):
        resp = client.post("/api/v1/scan", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert "regionsScanned" in data
        assert "alertsCreated" in data

    def test_scan_specific_regions(self, client):
        resp = client.post(
            "/api/v1/scan",
            json={"regionIds": ["VN-CT-codo", "VN-AG-longxuyen"]},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["regionsScanned"] == 2
