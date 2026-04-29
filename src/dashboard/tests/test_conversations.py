"""Tests for Conversations & Matching endpoints (#67)."""
from __future__ import annotations


MOCK_CONVERSATIONS = [
    {
        "id": "conv-001",
        "farmerId": "farmer-001",
        "regionId": "VN-CT-codo",
        "startedAt": "2026-04-10T08:15:00Z",
        "lastMessageAt": "2026-04-10T08:18:30Z",
        "status": "completed",
        "turns": [{"turnId": 1}, {"turnId": 2}, {"turnId": 3}],
    },
]

MOCK_MATCHES = [
    {
        "id": "match-001",
        "matchId": "match-001",
        "farmerId": "farmer-001",
        "buyerId": "buyer-001",
        "regionId": "VN-CT-codo",
        "varietyName": "IR 50404",
        "matchScore": 0.82,
        "consentStatus": "consent-granted",
        "status": "active",
        "createdAt": "2026-04-01T00:00:00Z",
        "lastUpdated": "2026-04-01T00:00:00Z",
    },
]


class TestConversations:
    def test_get_conversations(self, client, mock_cosmos):
        mock_cosmos.get_recent_conversations.return_value = MOCK_CONVERSATIONS
        resp = client.get("/api/v1/dashboard/conversations")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["conversations"][0]["turnCount"] == 3


class TestMatchingActivity:
    def test_get_matching_activity(self, client, mock_cosmos):
        mock_cosmos.get_recent_matching_activity.return_value = MOCK_MATCHES
        resp = client.get("/api/v1/dashboard/matching-activity")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["matches"][0]["matchScore"] == 0.82


class TestFarmerHistory:
    def test_get_farmer_history(self, client, mock_cosmos):
        mock_cosmos.get_farmer_conversations.return_value = MOCK_CONVERSATIONS
        mock_cosmos.get_farmer_matches.return_value = MOCK_MATCHES
        resp = client.get("/api/v1/dashboard/farmers/farmer-001/history")
        assert resp.status_code == 200
        data = resp.json()
        assert data["farmerId"] == "farmer-001"
        assert len(data["conversations"]) == 1
        assert len(data["matches"]) == 1

    def test_get_farmer_history_cosmos_unavailable(self, client):
        import dashboard_app.app as app_module
        app_module._cosmos = None
        resp = client.get("/api/v1/dashboard/farmers/farmer-001/history")
        assert resp.status_code == 503
