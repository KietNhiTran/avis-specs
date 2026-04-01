"""Managed identity credential management."""

import logging
from functools import lru_cache

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

from app.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache()
def get_credential() -> DefaultAzureCredential | ManagedIdentityCredential:
    """Create and cache the Azure credential.

    Uses ManagedIdentityCredential with explicit client ID when AZURE_CLIENT_ID
    is set (production with user-assigned MI). Falls back to DefaultAzureCredential
    for local development with az login.
    """
    settings = get_settings()
    if settings.azure_client_id:
        logger.info("Using ManagedIdentityCredential with client_id=%s", settings.azure_client_id[:8] + "...")
        return ManagedIdentityCredential(client_id=settings.azure_client_id)
    logger.info("Using DefaultAzureCredential (local development)")
    return DefaultAzureCredential()