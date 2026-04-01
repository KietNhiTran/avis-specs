"""Application configuration loaded from environment variables.

All service endpoints come from infrastructure outputs — none are secrets.
The AZURE_CLIENT_ID enables DefaultAzureCredential to select the
user-assigned managed identity in Azure.
"""

import os
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Typed configuration from environment variables."""

    # Azure identity
    azure_client_id: str = ""

    # Speech service
    speech_region: str = "australiaeast"
    speech_service_endpoint: str = ""
    stt_language: str = "vi-VN"
    tts_voice: str = "vi-VN-HoaiMyNeural"

    # Downstream services
    orchestrator_url: str = "http://localhost:8081"

    # Cosmos DB
    cosmos_db_endpoint: str = ""
    cosmos_db_database: str = "avis-db"

    # Application Insights
    applicationinsights_connection_string: str = ""

    # Application
    port: int = 8080
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()