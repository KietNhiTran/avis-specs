"""Tests for health probe endpoints."""
from __future__ import annotations


class TestHealthz:
    def test_healthz_returns_200(self, client):
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"


class TestReadyz:
    def test_readyz_healthy(self, client, mock_cosmos):
        mock_cosmos.check_health.return_value = True
        resp = client.get("/readyz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ready"

    def test_readyz_unhealthy(self, client, mock_cosmos):
        mock_cosmos.check_health.return_value = False
        resp = client.get("/readyz")
        assert resp.status_code == 503
