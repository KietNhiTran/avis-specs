"""Azure credential management using DefaultAzureCredential."""

import os
import logging
from functools import lru_cache

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

logger = logging.getLogger(__name__)

_credential = None


def get_credential():
    """
    Return a cached Azure credential.

    Uses ManagedIdentityCredential when AZURE_CLIENT_ID is set (user-assigned MI),
    otherwise falls back to DefaultAzureCredential (local development).
    """
    global _credential
    if _credential is not None:
        return _credential

    client_id = os.getenv("AZURE_CLIENT_ID")
    if client_id:
        logger.info("Using ManagedIdentityCredential with client_id=%s", client_id[:8] + "...")
        _credential = ManagedIdentityCredential(client_id=client_id)
    else:
        logger.info("Using DefaultAzureCredential (local development)")
        _credential = DefaultAzureCredential()

    return _credential


def close_credential():
    """Close the cached credential on shutdown."""
    global _credential
    if _credential is not None:
        if hasattr(_credential, "close"):
            _credential.close()
        _credential = None
        logger.info("Azure credential closed.")