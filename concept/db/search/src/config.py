"""Configuration via environment variables with type-safe settings."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    All values come from environment variables or .env file.
    No secrets are stored here — authentication uses managed identity.
    """

    # Azure Identity
    azure_client_id: str = Field(
        default="",
        description="User-assigned managed identity client ID. Empty for local dev (az login).",
    )

    # AI Search
    ai_search_endpoint: str = Field(
        description="Azure AI Search service endpoint URL (e.g. https://zd-srch-avis-dev-ase.search.windows.net)",
    )
    ai_search_index_name: str = Field(
        default="rice-knowledge",
        description="Name of the search index to create/update",
    )

    # Vector configuration (text-embedding-ada-002 defaults)
    vector_dimensions: int = Field(
        default=1536,
        description="Embedding vector dimensions for text-embedding-ada-002",
    )
    vector_profile_name: str = Field(
        default="hnsw-vector-profile",
        description="Name of the vector search profile",
    )
    vector_algorithm_name: str = Field(
        default="hnsw-algorithm",
        description="Name of the HNSW algorithm configuration",
    )

    # Logging
    log_level: str = Field(default="INFO")

    model_config = {"env_prefix": "", "case_sensitive": False}


def load_settings() -> Settings:
    """Load and validate settings from environment variables."""
    return Settings()