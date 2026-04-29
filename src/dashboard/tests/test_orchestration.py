"""Tests for Orchestration Flow endpoints (#68)."""
from __future__ import annotations


MOCK_SESSIONS = [
    {
        "operation_Id": "abc123def456abc123def456abc12345",
        "timestamp": "2026-04-10T08:15:00Z",
        "duration": 2500.0,
        "success": True,
        "resultCode": "200",
        "cloud_RoleName": "avis-orchestrator",
    },
]

MOCK_TRACE_SPANS = [
    {
        "timestamp": "2026-04-10T08:15:00Z",
        "itemType": "request",
        "name": "POST /api/v1/conversation",
        "cloud_RoleName": "avis-orchestrator",
        "duration": 2500.0,
        "success": True,
        "resultCode": "200",
    },
    {
        "timestamp": "2026-04-10T08:15:01Z",
        "itemType": "dependency",
        "name": "POST /a2a",
        "cloud_RoleName": "avis-orchestrator",
        "duration": 1800.0,
        "success": True,
        "resultCode": "200",
    },
    {
        "timestamp": "2026-04-10T08:15:01Z",
        "itemType": "request",
        "name": "POST /a2a",
        "cloud_RoleName": "avis-climate-agent",
        "duration": 1700.0,
        "success": True,
        "resultCode": "200",
    },
]


class TestRecentSessions:
    def test_get_recent_sessions(self, client, mock_appinsights):
        mock_appinsights.get_recent_orchestration_sessions.return_value = MOCK_SESSIONS
        resp = client.get("/api/v1/dashboard/orchestration/recent")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["sessions"][0]["operationId"] == "abc123def456abc123def456abc12345"

    def test_get_recent_sessions_with_minutes(self, client, mock_appinsights):
        mock_appinsights.get_recent_orchestration_sessions.return_value = []
        resp = client.get("/api/v1/dashboard/orchestration/recent?minutes=60")
        assert resp.status_code == 200
        mock_appinsights.get_recent_orchestration_sessions.assert_called_with(minutes=60, limit=20)


class TestTraceDetail:
    def test_get_trace(self, client, mock_appinsights):
        mock_appinsights.get_orchestration_trace.return_value = MOCK_TRACE_SPANS
        resp = client.get("/api/v1/dashboard/orchestration/trace/abc123def456abc123def456abc12345")
        assert resp.status_code == 200
        data = resp.json()
        assert data["operationId"] == "abc123def456abc123def456abc12345"
        assert len(data["spans"]) == 3


class TestHistory:
    def test_get_history(self, client, mock_appinsights):
        mock_appinsights.get_orchestration_sessions_by_range.return_value = MOCK_SESSIONS
        resp = client.get("/api/v1/dashboard/orchestration/history?startMinutesAgo=60&endMinutesAgo=0")
        assert resp.status_code == 200
        assert resp.json()["count"] == 1

    def test_get_history_appinsights_unavailable(self, client):
        import dashboard_app.app as app_module
        app_module._appinsights = None
        resp = client.get("/api/v1/dashboard/orchestration/history?startMinutesAgo=60&endMinutesAgo=0")
        assert resp.status_code == 503
