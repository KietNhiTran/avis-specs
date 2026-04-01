"""Managed identity credential management."""

import os
from functools import lru_cache

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential


@lru_cache()
def get_credential() -> DefaultAzureCredential | ManagedIdentityCredential:
    """Create and cache the Azure credential.

    Uses ManagedIdentityCredential with explicit client ID when AZURE_CLIENT_ID
    is set (Container Apps with user-assigned MI), otherwise falls back to
    DefaultAzureCredential for local development.
    """
    client_id = os.environ.get("AZURE_CLIENT_ID")
    if client_id:
        return ManagedIdentityCredential(client_id=client_id)
    return DefaultAzureCredential()