"""Application configuration loaded from environment variables."""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings from environment variables."""

    # Server
    port: int = Field(default=8080, alias="PORT")
    log_level: str = Field(default="info", alias="LOG_LEVEL")

    # Azure Identity
    azure_client_id: str = Field(default="", alias="AZURE_CLIENT_ID")

    # Cosmos DB
    cosmos_endpoint: str = Field(default="", alias="COSMOS_DB_ENDPOINT")
    cosmos_database: str = Field(default="avis-db", alias="COSMOS_DB_DATABASE")

    # App Insights
    appinsights_connection_string: str = Field(
        default="", alias="APPLICATIONINSIGHTS_CONNECTION_STRING"
    )
    log_analytics_workspace_id: str = Field(
        default="", alias="LOG_ANALYTICS_WORKSPACE_ID"
    )

    # Agent Registry (internal service)
    registry_url: str = Field(
        default="http://zd-ca-registry-dev-ase", alias="REGISTRY_URL"
    )

    # Entra ID (for documentation / CORS)
    entra_tenant_id: str = Field(default="", alias="ENTRA_TENANT_ID")
    entra_client_id: str = Field(default="", alias="ENTRA_CLIENT_ID")

    class Config:
        env_file = ".env"
        populate_by_name = True


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings instance. Cache clears on process restart."""
    return Settings()