"""Managed identity credential factory.

Uses DefaultAzureCredential which works with:
- User-assigned managed identity in Azure (via AZURE_CLIENT_ID)
- Azure CLI / VS Code credentials locally
"""

import logging
from functools import lru_cache

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

from src.app.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache()
def get_credential() -> DefaultAzureCredential | ManagedIdentityCredential:
    """Create and cache the Azure credential.

    If AZURE_CLIENT_ID is set, uses ManagedIdentityCredential for
    the user-assigned identity. Otherwise falls back to
    DefaultAzureCredential for local development.
    """
    settings = get_settings()
    client_id = settings.azure_client_id

    if client_id:
        logger.info("Using ManagedIdentityCredential with client_id=%s", client_id[:8])
        return ManagedIdentityCredential(client_id=client_id)

    logger.info("Using DefaultAzureCredential (local development)")
    return DefaultAzureCredential()