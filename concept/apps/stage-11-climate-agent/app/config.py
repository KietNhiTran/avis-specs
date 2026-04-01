"""Configuration management via environment variables."""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Azure Identity
    azure_client_id: str = ""

    # Cosmos DB
    cosmos_db_endpoint: str = ""
    cosmos_db_database: str = "avis-db"
    cosmos_alert_container: str = "alert-records"
    cosmos_farmer_container: str = "farmer-profiles"

    # AI Search
    ai_search_endpoint: str = ""
    ai_search_index: str = "rice-knowledge"

    # APIM AI Gateway
    apim_gateway_url: str = ""

    # Application Insights
    applicationinsights_connection_string: str = ""

    # Service
    port: int = 8080
    log_level: str = "info"
    environment: str = "dev"

    # Agent metadata
    agent_id: str = "climate-risk"
    agent_name: str = "Climate Risk Agent"
    agent_version: str = "1.0.0"

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()