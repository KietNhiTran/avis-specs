"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Type-safe configuration from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
    )

    # Azure Identity
    azure_client_id: str = ""

    # Cosmos DB
    cosmos_db_endpoint: str = ""
    cosmos_db_database: str = "avis-db"
    cosmos_db_container: str = "agent-registry"

    # Application Insights
    applicationinsights_connection_string: str = ""

    # Application
    port: int = 8080
    log_level: str = "INFO"
    environment: str = "dev"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()