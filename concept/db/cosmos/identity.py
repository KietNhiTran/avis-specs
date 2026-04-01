"""
Azure credential management.

Uses ManagedIdentityCredential when AZURE_CLIENT_ID is set (user-assigned MI),
otherwise falls back to DefaultAzureCredential for local development.
"""

import logging
from functools import lru_cache

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

logger = logging.getLogger("cosmos-schema.identity")


@lru_cache()
def get_credential(
    client_id: str | None = None,
) -> DefaultAzureCredential | ManagedIdentityCredential:
    """Create and cache an Azure credential.

    Args:
        client_id: User-assigned managed identity client ID. When provided,
                   uses ManagedIdentityCredential. Otherwise uses
                   DefaultAzureCredential (works with az login locally).

    Returns:
        A credential suitable for Cosmos DB authentication.
    """
    if client_id:
        logger.info("Using ManagedIdentityCredential (client_id=%s…)", client_id[:8])
        return ManagedIdentityCredential(client_id=client_id)

    logger.info("Using DefaultAzureCredential (local development mode)")
    return DefaultAzureCredential()