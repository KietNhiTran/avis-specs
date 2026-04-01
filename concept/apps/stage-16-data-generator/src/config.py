"""Configuration management for the AVIS Data Generator."""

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

    # AI Search
    ai_search_endpoint: str = ""
    ai_search_index: str = "rice-knowledge"

    # APIM Gateway (for embeddings)
    apim_gateway_url: str = ""

    # Key Vault
    key_vault_url: str = ""

    # Application
    seed_mode: str = "full"  # full, cosmos, search
    log_level: str = "info"

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()