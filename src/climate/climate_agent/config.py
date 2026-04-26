"""Application settings loaded from environment variables.

Uses pydantic-settings with @lru_cache for singleton access.
All Azure service auth is via DefaultAzureCredential (managed identity).
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Climate Agent configuration — all values from env vars."""

    # --- Azure AI Foundry V2 (LLM) ---
    foundry_project_endpoint: str = ""
    foundry_model: str = "gpt-4.1"

    # --- Azure Cosmos DB ---
    cosmos_endpoint: str = ""
    cosmos_database: str = "avis-db"

    # --- Azure AI Search ---
    azure_search_endpoint: str = ""
    azure_search_index_name: str = "rice-knowledge"

    # --- Application Insights ---
    applicationinsights_connection_string: str = ""

    # --- Service identity ---
    service_name: str = "avis-climate-agent"
    service_version: str = "0.1.0"

    # --- Agent config ---
    agent_id: str = "climate-risk-agent"
    agent_name: str = "Climate Risk Alert Agent"

    # --- RAG config ---
    retrieval_reasoning_effort: str = "medium"

    model_config = {"env_prefix": "", "case_sensitive": False}


@lru_cache
def get_settings() -> Settings:
    """Return cached singleton settings instance."""
    return Settings()
