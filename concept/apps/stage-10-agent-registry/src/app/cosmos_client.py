"""Cosmos DB client factory — creates and manages the container proxy."""

from __future__ import annotations

import logging
from functools import lru_cache

from azure.cosmos import CosmosClient, ContainerProxy
from azure.cosmos.exceptions import CosmosHttpResponseError

from src.app.config import Settings
from src.app.identity import get_credential

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_cosmos_client(endpoint: str) -> CosmosClient:
    """Create a cached Cosmos DB client authenticated via managed identity."""
    credential = get_credential()
    logger.info("Creating Cosmos DB client for endpoint: %s", endpoint)
    return CosmosClient(url=endpoint, credential=credential)


def get_container(settings: Settings) -> ContainerProxy:
    """Return the Cosmos DB container proxy for the agent registry."""
    client = _get_cosmos_client(settings.cosmos_db_endpoint)
    database = client.get_database_client(settings.cosmos_db_database)
    container = database.get_container_client(settings.cosmos_db_container)
    logger.info(
        "Cosmos DB container proxy ready: %s/%s",
        settings.cosmos_db_database,
        settings.cosmos_db_container,
    )
    return container


def check_cosmos_connectivity(settings: Settings) -> bool:
    """Verify that we can reach Cosmos DB. Used by readiness probe."""
    try:
        client = _get_cosmos_client(settings.cosmos_db_endpoint)
        database = client.get_database_client(settings.cosmos_db_database)
        container = database.get_container_client(settings.cosmos_db_container)
        # Read a single item with a query that returns quickly
        list(container.query_items(
            query="SELECT TOP 1 c.id FROM c",
            enable_cross_partition_query=True,
            max_item_count=1,
        ))
        return True
    except CosmosHttpResponseError as e:
        logger.warning("Cosmos DB connectivity check failed: %s", e.message)
        return False
    except Exception as e:
        logger.warning("Cosmos DB connectivity check failed: %s", str(e))
        return False