"""Tests for Climate Alerts endpoints (#66)."""
from __future__ import annotations


MOCK_ALERTS = [
    {
        "id": "alert-001",
        "regionId": "VN-CT-codo",
        "alertType": "climate",
        "severity": 4,
        "severityLabel": "Critical",
        "title": "Flood Risk",
        "titleEn": "Flood Risk",
        "description": "Heavy rain",
        "descriptionEn": "Heavy rain",
        "remediation": "Drain fields",
        "remediationEn": "Drain fields",
        "sourceReferences": [],
        "affectedFarmerIds": [],
        "triggeredAt": "2026-04-01T00:00:00Z",
        "expiresAt": "2026-04-05T00:00:00Z",
        "status": "active",
        "createdAt": "2026-04-01T00:00:00Z",
    },
    {
        "id": "alert-002",
        "regionId": "VN-CT-codo",
        "alertType": "climate",
        "severity": 2,
        "severityLabel": "Moderate",
        "title": "Heat Wave",
        "titleEn": "Heat Wave",
        "description": "High temp",
        "descriptionEn": "High temp",
        "remediation": "Irrigate",
        "remediationEn": "Irrigate",
        "sourceReferences": [],
        "affectedFarmerIds": [],
        "triggeredAt": "2026-04-01T00:00:00Z",
        "expiresAt": "2026-04-05T00:00:00Z",
        "status": "active",
        "createdAt": "2026-04-01T00:00:00Z",
    },
]


class TestGetAlerts:
    def test_get_alerts(self, client, mock_cosmos):
        mock_cosmos.get_alerts.return_value = MOCK_ALERTS
        resp = client.get("/api/v1/dashboard/alerts")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 2
        assert data["unreviewedCriticalCount"] == 1

    def test_get_alerts_with_region_filter(self, client, mock_cosmos):
        mock_cosmos.get_alerts.return_value = MOCK_ALERTS
        resp = client.get("/api/v1/dashboard/alerts?regionId=VN-CT-codo")
        assert resp.status_code == 200
        mock_cosmos.get_alerts.assert_called_with(region_id="VN-CT-codo", severity=None)

    def test_get_alerts_with_severity_filter(self, client, mock_cosmos):
        mock_cosmos.get_alerts.return_value = []
        resp = client.get("/api/v1/dashboard/alerts?severity=4")
        assert resp.status_code == 200
        mock_cosmos.get_alerts.assert_called_with(region_id=None, severity=4)


class TestReviewAlert:
    def test_review_alert_acknowledge(self, client, mock_cosmos):
        mock_cosmos.review_alert.return_value = {}
        resp = client.post(
            "/api/v1/dashboard/alerts/alert-001/review?regionId=VN-CT-codo",
            json={"action": "acknowledge"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["reviewAction"] == "acknowledge"
        assert data["alertId"] == "alert-001"

    def test_review_alert_escalate(self, client, mock_cosmos):
        mock_cosmos.review_alert.return_value = {}
        resp = client.post(
            "/api/v1/dashboard/alerts/alert-001/review?regionId=VN-CT-codo",
            json={"action": "escalate"},
        )
        assert resp.status_code == 200
        assert resp.json()["reviewAction"] == "escalate"

    def test_review_alert_invalid_action(self, client, mock_cosmos):
        resp = client.post(
            "/api/v1/dashboard/alerts/alert-001/review?regionId=VN-CT-codo",
            json={"action": "invalid"},
        )
        assert resp.status_code == 422
