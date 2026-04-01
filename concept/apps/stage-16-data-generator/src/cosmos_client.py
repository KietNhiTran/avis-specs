"""Cosmos DB client factory and data operations."""

import logging
from typing import Any

from azure.cosmos import CosmosClient, ContainerProxy

from src.identity import get_credential

logger = logging.getLogger(__name__)

_cosmos_clients: dict[str, CosmosClient] = {}


def _get_cosmos_client(endpoint: str) -> CosmosClient:
    """Get or create a cached Cosmos DB client for the given endpoint."""
    if endpoint not in _cosmos_clients:
        credential = get_credential()
        _cosmos_clients[endpoint] = CosmosClient(
            url=endpoint,
            credential=credential,
        )
        logger.info("Created Cosmos DB client for %s", endpoint)
    return _cosmos_clients[endpoint]


def get_container(endpoint: str, database: str, container_name: str) -> ContainerProxy:
    """Get a reference to a Cosmos DB container."""
    client = _get_cosmos_client(endpoint)
    db = client.get_database_client(database)
    return db.get_container_client(container_name)


def upsert_items(
    container: ContainerProxy,
    items: list[dict[str, Any]],
    entity_type: str,
) -> int:
    """Upsert a list of items into a Cosmos DB container.

    Returns the count of successfully upserted items.
    """
    success_count = 0
    for item in items:
        try:
            container.upsert_item(body=item)
            success_count += 1
            logger.debug("Upserted %s: %s", entity_type, item.get("id", "unknown"))
        except Exception:
            logger.exception(
                "Failed to upsert %s: %s", entity_type, item.get("id", "unknown")
            )
    return success_count