"""Tests for auth.py — EasyAuth and JWT validation."""
from __future__ import annotations

import base64
import json

from dashboard_app.auth import _parse_easyauth_principal


def _make_principal(name: str = "Test User", email: str = "test@example.com") -> str:
    """Create a Base64-encoded X-MS-CLIENT-PRINCIPAL header value."""
    principal = {
        "auth_typ": "aad",
        "name_typ": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name",
        "claims": [
            {"typ": "name", "val": name},
            {"typ": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress", "val": email},
            {"typ": "http://schemas.microsoft.com/identity/claims/objectidentifier", "val": "oid-123"},
            {"typ": "sub", "val": "sub-456"},
            {"typ": "preferred_username", "val": email},
        ],
    }
    return base64.b64encode(json.dumps(principal).encode()).decode()


class TestParseEasyAuthPrincipal:
    def test_valid_principal(self):
        claims = _parse_easyauth_principal(_make_principal("Alice", "alice@contoso.com"))
        assert claims is not None
        assert claims["name"] == "Alice"
        assert claims["email"] == "alice@contoso.com"
        assert claims["oid"] == "oid-123"
        assert claims["sub"] == "sub-456"
        assert claims["_auth_method"] == "easyauth"

    def test_invalid_base64(self):
        assert _parse_easyauth_principal("not-base64!!!") is None

    def test_invalid_json(self):
        bad = base64.b64encode(b"not json").decode()
        assert _parse_easyauth_principal(bad) is None

    def test_empty_claims(self):
        principal = {"auth_typ": "aad", "claims": [], "name_typ": "fallback"}
        header = base64.b64encode(json.dumps(principal).encode()).decode()
        claims = _parse_easyauth_principal(header)
        assert claims is not None
        assert claims["sub"] == "fallback"


class TestEasyAuthFlow:
    """Test that EasyAuth header is accepted by the API endpoints."""

    def test_agents_with_easyauth(self, client, mock_cosmos):
        mock_cosmos.get_all_agents.return_value = []
        header = _make_principal("Ops User", "ops@contoso.com")
        resp = client.get("/api/v1/agents/registry", headers={"x-ms-client-principal": header})
        assert resp.status_code == 200

    def test_alerts_with_easyauth(self, client, mock_cosmos):
        mock_cosmos.get_alerts.return_value = []
        header = _make_principal()
        resp = client.get("/api/v1/dashboard/alerts", headers={"x-ms-client-principal": header})
        assert resp.status_code == 200

    def test_review_with_easyauth_extracts_name(self, client, mock_cosmos):
        mock_cosmos.review_alert.return_value = {}
        header = _make_principal("Dr. Minh", "minh@contoso.com")
        resp = client.post(
            "/api/v1/dashboard/alerts/alert-001/review?regionId=VN-CT-codo",
            json={"action": "acknowledge"},
            headers={"x-ms-client-principal": header},
        )
        assert resp.status_code == 200
        assert resp.json()["reviewedBy"] == "Dr. Minh"

    def test_invalid_easyauth_header_returns_401(self, client, mock_cosmos):
        resp = client.get(
            "/api/v1/agents/registry",
            headers={"x-ms-client-principal": "garbage-not-base64"},
        )
        assert resp.status_code == 401


class TestLocalDevFlow:
    """Test that auth is skipped when Entra ID is not configured."""

    def test_no_auth_needed_when_entra_not_configured(self, client, mock_cosmos):
        """Default conftest has no Entra config → auth skipped."""
        mock_cosmos.get_all_agents.return_value = []
        resp = client.get("/api/v1/agents/registry")
        assert resp.status_code == 200
