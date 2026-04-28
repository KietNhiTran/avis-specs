"""Shared test fixtures for the Orchestrator Agent test suite."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def mock_settings():
    """Return a mock Settings with all required fields."""
    from orchestrator_agent.config import Settings

    return Settings(
        foundry_project_endpoint="https://test-endpoint.cognitiveservices.azure.com/api/projects/test",
        foundry_model="gpt-4.1",
        cosmos_endpoint="https://test-cosmos.documents.azure.com:443/",
        cosmos_database="avis-db",
        cosmos_history_container="conversation-history",
        azure_search_endpoint="https://test-search.search.windows.net",
        azure_search_index_name="avis-rag-knowledge",
        azure_search_azure_openai_resource_url="https://test-ai.services.ai.azure.com",
        climate_agent_url="http://localhost:8000/a2a",
        market_agent_url="http://localhost:8001/a2a",
        service_name="avis-orchestrator",
        service_version="0.1.0",
        agent_id="agent-orchestrator",
        agent_name="AVIS Orchestrator Agent",
    )


@pytest.fixture
def mock_agent():
    """Return a mock Agent with an async run() method."""
    agent = AsyncMock()
    response = MagicMock()
    response.text = "Test response from orchestrator"
    response.content = "Test response from orchestrator"
    agent.run.return_value = response
    return agent
