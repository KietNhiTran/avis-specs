"""Azure credential management using DefaultAzureCredential with user-assigned MI support."""

import logging
import os
from functools import lru_cache
from typing import Union

from azure.core.credentials import TokenCredential
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

logger = logging.getLogger(__name__)


@lru_cache()
def get_credential() -> Union[DefaultAzureCredential, ManagedIdentityCredential]:
    """Create and cache an Azure credential.

    Uses ManagedIdentityCredential when AZURE_CLIENT_ID is set (user-assigned MI
    in Azure Container Apps). Falls back to DefaultAzureCredential for local
    development which picks up az login, VS Code, or environment credentials.
    """
    client_id = os.getenv("AZURE_CLIENT_ID")
    if client_id:
        logger.info(
            "Using ManagedIdentityCredential with client_id=%s...",
            client_id[:8],
        )
        return ManagedIdentityCredential(client_id=client_id)
    logger.info("Using DefaultAzureCredential (local development mode)")
    return DefaultAzureCredential()