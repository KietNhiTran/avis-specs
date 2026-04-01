"""Managed identity credential management.

Uses DefaultAzureCredential with user-assigned managed identity.
Credential is created once and reused across the application lifetime.
"""

from functools import lru_cache
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from app.config import get_settings
import structlog

logger = structlog.get_logger()


@lru_cache()
def get_credential() -> DefaultAzureCredential | ManagedIdentityCredential:
    """Create and cache the Azure credential.

    Uses ManagedIdentityCredential when AZURE_CLIENT_ID is set (deployed),
    falls back to DefaultAzureCredential for local development.
    """
    settings = get_settings()
    client_id = settings.azure_client_id

    if client_id:
        logger.info("Using ManagedIdentityCredential", client_id=client_id)
        return ManagedIdentityCredential(client_id=client_id)

    logger.info("Using DefaultAzureCredential (local development)")
    return DefaultAzureCredential()