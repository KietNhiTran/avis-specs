"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Market Intelligence Agent configuration.

    All values come from environment variables or Key Vault references.
    No secrets are stored in code or config files.
    """

    # Application
    app_name: str = "market-intelligence-agent"
    port: int = 8080
    log_level: str = "INFO"

    # Azure Identity (user-assigned managed identity)
    azure_client_id: str = ""

    # Cosmos DB (Entra RBAC - no connection string)
    cosmos_db_endpoint: str = ""
    cosmos_db_database: str = "avis-db"
    cosmos_buyer_profiles_container: str = "buyer-profiles"
    cosmos_matching_records_container: str = "matching-records"
    cosmos_farmer_profiles_container: str = "farmer-profiles"

    # AI Search (Entra RBAC)
    ai_search_endpoint: str = ""
    ai_search_index: str = "rice-knowledge"

    # APIM AI Gateway
    apim_gateway_url: str = ""

    # Monitoring
    applicationinsights_connection_string: str = ""

    # Consent simulation
    consent_simulation_delay_seconds: float = 3.0

    model_config = {"env_file": ".env", "case_sensitive": False}


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()