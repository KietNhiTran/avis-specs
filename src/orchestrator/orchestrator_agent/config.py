"""Application settings loaded from environment variables.

Uses pydantic-settings with @lru_cache for singleton access.
All Azure service auth is via DefaultAzureCredential (managed identity).
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Orchestrator Agent configuration — all values from env vars."""

    # --- Azure AI Foundry V2 (LLM) ---
    foundry_project_endpoint: str = ""
    foundry_model: str = "gpt-4.1"

    # --- Azure Cosmos DB ---
    cosmos_endpoint: str = ""
    cosmos_database: str = "avis-db"
    cosmos_history_container: str = "conversation-history"

    # --- Azure AI Search (for agronomic fallback RAG) ---
    azure_search_endpoint: str = ""
    azure_search_index_name: str = "avis-rag-knowledge"
    azure_search_azure_openai_resource_url: str = ""
    azure_search_embedding_model: str = "text-embedding-3-large"

    # --- Application Insights ---
    applicationinsights_connection_string: str = ""

    # --- Service identity ---
    service_name: str = "avis-orchestrator"
    service_version: str = "0.1.0"

    # --- Agent config ---
    agent_id: str = "agent-orchestrator"
    agent_name: str = "AVIS Orchestrator Agent"
    agent_endpoint: str = ""

    # --- Specialist agent URLs (A2A endpoints) ---
    climate_agent_url: str = "http://zd-ca-climate-dev-sea:8000/a2a"
    market_agent_url: str = "http://zd-ca-market-dev-sea:8000/a2a"

    # --- RAG config ---
    retrieval_reasoning_effort: str = "medium"

    model_config = {"env_prefix": "", "case_sensitive": False}


@lru_cache
def get_settings() -> Settings:
    """Return cached singleton settings instance."""
    return Settings()
