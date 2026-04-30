"""Application settings loaded from environment variables.

Uses pydantic-settings with @lru_cache for singleton access.
All Azure service auth is via DefaultAzureCredential (managed identity).
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Dashboard configuration — all values from env vars."""

    # --- Azure Cosmos DB (read-only + alert-records write) ---
    cosmos_endpoint: str = ""
    cosmos_database: str = "avis-db"

    # --- Application Insights (query) ---
    applicationinsights_connection_string: str = ""
    log_analytics_workspace_id: str = ""

    # --- Entra ID auth ---
    entra_tenant_id: str = ""
    entra_client_id: str = ""

    # --- Service identity ---
    service_name: str = "avis-dashboard"
    service_version: str = "0.1.0"

    # --- Dashboard config ---
    refresh_interval_seconds: int = 30
    query_timeout_seconds: int = 5

    model_config = {"env_prefix": "", "case_sensitive": False}


@lru_cache
def get_settings() -> Settings:
    """Return cached singleton settings instance."""
    return Settings()
