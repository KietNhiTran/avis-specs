"""Azure credential management using DefaultAzureCredential."""

from __future__ import annotations

import logging
from functools import lru_cache

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from azure.core.credentials import TokenCredential

from app.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_credential() -> TokenCredential:
    """Create and cache an Azure credential.

    Uses ManagedIdentityCredential when AZURE_CLIENT_ID is set (user-assigned MI),
    otherwise falls back to DefaultAzureCredential for local development.
    """
    settings = get_settings()
    client_id = settings.azure_client_id

    if client_id:
        logger.info("Using ManagedIdentityCredential with client_id=%s...", client_id[:8])
        return ManagedIdentityCredential(client_id=client_id)

    logger.info("AZURE_CLIENT_ID not set — using DefaultAzureCredential (local dev)")
    return DefaultAzureCredential()