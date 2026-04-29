"""Tests for System Health endpoint (#64)."""
from __future__ import annotations


MOCK_SERVICE_HEALTH = [
    {
        "cloud_RoleName": "avis-orchestrator",
        "requestCount": 100,
        "successCount": 98,
        "p50": 150.0,
        "p95": 500.0,
        "p99": 1200.0,
        "errorRate": 2.0,
        "requestsPerMinute": 20.0,
    },
    {
        "cloud_RoleName": "avis-climate-agent",
        "requestCount": 50,
        "successCount": 50,
        "p50": 200.0,
        "p95": 800.0,
        "p99": 1500.0,
        "errorRate": 0.0,
        "requestsPerMinute": 10.0,
    },
]

MOCK_DEP_HEALTH = [
    {
        "type": "Azure DocumentDB",
        "target": "cosmos-account.documents.azure.com",
        "totalCalls": 200,
        "successRate": 99.5,
        "avgDuration": 25.0,
    },
    {
        "type": "HTTP",
        "target": "zd-ca-climate-dev-sea",
        "totalCalls": 50,
        "successRate": 100.0,
        "avgDuration": 500.0,
    },
]


class TestHealthOverview:
    def test_health_overview(self, client, mock_appinsights):
        mock_appinsights.get_service_health.return_value = MOCK_SERVICE_HEALTH
        mock_appinsights.get_dependency_health.return_value = MOCK_DEP_HEALTH
        resp = client.get("/api/v1/health/overview")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["services"]) == 2
        assert len(data["dependencies"]) == 2
        assert data["services"][0]["name"] == "avis-orchestrator"
        assert data["services"][0]["status"] == "healthy"
        assert data["lastRefreshed"]

    def test_health_overview_degraded(self, client, mock_appinsights):
        degraded = [{**MOCK_SERVICE_HEALTH[0], "errorRate": 5.0}]
        mock_appinsights.get_service_health.return_value = degraded
        mock_appinsights.get_dependency_health.return_value = []
        resp = client.get("/api/v1/health/overview")
        assert resp.status_code == 200
        assert resp.json()["services"][0]["status"] == "degraded"

    def test_health_overview_unavailable_service(self, client, mock_appinsights):
        down = [{**MOCK_SERVICE_HEALTH[0], "errorRate": 15.0}]
        mock_appinsights.get_service_health.return_value = down
        mock_appinsights.get_dependency_health.return_value = []
        resp = client.get("/api/v1/health/overview")
        assert resp.status_code == 200
        assert resp.json()["services"][0]["status"] == "unavailable"

    def test_health_overview_appinsights_unavailable(self, client):
        import dashboard_app.app as app_module
        app_module._appinsights = None
        resp = client.get("/api/v1/health/overview")
        assert resp.status_code == 503
