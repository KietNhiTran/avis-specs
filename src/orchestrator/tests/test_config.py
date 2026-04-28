"""Unit tests for orchestrator configuration."""
from __future__ import annotations

import os
from unittest.mock import patch


from orchestrator_agent.config import Settings


class TestSettings:
    """Test configuration loading from environment variables."""

    def test_defaults(self):
        """Settings have sensible defaults when no env vars set."""
        with patch.dict(os.environ, {}, clear=True):
            s = Settings()
        assert s.foundry_model == "gpt-4.1"
        assert s.cosmos_database == "avis-db"
        assert s.service_name == "avis-orchestrator"
        assert s.agent_id == "agent-orchestrator"

    def test_env_override(self):
        """Environment variables override defaults."""
        env = {
            "FOUNDRY_PROJECT_ENDPOINT": "https://custom-endpoint",
            "FOUNDRY_MODEL": "gpt-4o",
            "COSMOS_ENDPOINT": "https://custom-cosmos",
            "CLIMATE_AGENT_URL": "http://climate:9000/a2a",
            "MARKET_AGENT_URL": "http://market:9001/a2a",
        }
        with patch.dict(os.environ, env, clear=True):
            s = Settings()
        assert s.foundry_project_endpoint == "https://custom-endpoint"
        assert s.foundry_model == "gpt-4o"
        assert s.cosmos_endpoint == "https://custom-cosmos"
        assert s.climate_agent_url == "http://climate:9000/a2a"
        assert s.market_agent_url == "http://market:9001/a2a"

    def test_specialist_agent_urls_default(self):
        """Default specialist agent URLs point to internal Container Apps DNS."""
        with patch.dict(os.environ, {}, clear=True):
            s = Settings()
        assert "climate" in s.climate_agent_url
        assert "market" in s.market_agent_url
        assert s.climate_agent_url.endswith("/a2a")
        assert s.market_agent_url.endswith("/a2a")
