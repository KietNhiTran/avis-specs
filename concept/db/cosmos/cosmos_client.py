"""
Cosmos DB client factory.
"""

import logging

from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

logger = logging.getLogger("cosmos-schema.client")


def get_cosmos_client(
    endpoint: str,
    credential: DefaultAzureCredential | ManagedIdentityCredential,
) -> CosmosClient:
    """Create a Cosmos DB client using managed identity.

    Args:
        endpoint: The Cosmos DB account endpoint URL.
        credential: Azure credential for authentication.

    Returns:
        An authenticated CosmosClient instance.
    """
    logger.info("Creating CosmosClient for %s", endpoint)
    return CosmosClient(url=endpoint, credential=credential)