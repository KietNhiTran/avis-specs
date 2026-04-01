"""Cosmos DB client factory and operations."""

import logging
from functools import lru_cache
from typing import Any

from azure.cosmos import CosmosClient, PartitionKey
from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError

from app.config import get_settings
from app.identity import get_credential

logger = logging.getLogger(__name__)


@lru_cache()
def get_cosmos_client() -> CosmosClient:
    """Create and cache the Cosmos DB client using managed identity."""
    settings = get_settings()
    logger.info("Initializing Cosmos DB client for endpoint=%s", settings.cosmos_db_endpoint)
    return CosmosClient(
        url=settings.cosmos_db_endpoint,
        credential=get_credential(),
    )


def get_container(container_name: str):
    """Get a Cosmos DB container client."""
    settings = get_settings()
    client = get_cosmos_client()
    database = client.get_database_client(settings.cosmos_db_database)
    return database.get_container_client(container_name)


def read_item(container_name: str, item_id: str, partition_key: str) -> dict[str, Any] | None:
    """Read a single item from Cosmos DB."""
    try:
        container = get_container(container_name)
        return container.read_item(item=item_id, partition_key=partition_key)
    except CosmosResourceNotFoundError:
        logger.warning("Item not found: container=%s, id=%s", container_name, item_id)
        return None
    except CosmosHttpResponseError as e:
        logger.error("Cosmos DB read error: %s (status=%d)", e.message, e.status_code)
        raise


def query_items(container_name: str, query: str, parameters: list[dict] | None = None,
                partition_key: str | None = None) -> list[dict[str, Any]]:
    """Execute a query against a Cosmos DB container."""
    try:
        container = get_container(container_name)
        kwargs: dict[str, Any] = {"query": query, "enable_cross_partition_query": partition_key is None}
        if parameters:
            kwargs["parameters"] = parameters
        if partition_key:
            kwargs["partition_key"] = partition_key
        return list(container.query_items(**kwargs))
    except CosmosHttpResponseError as e:
        logger.error("Cosmos DB query error: %s (status=%d)", e.message, e.status_code)
        raise


def upsert_item(container_name: str, item: dict[str, Any]) -> dict[str, Any]:
    """Upsert an item into Cosmos DB."""
    try:
        container = get_container(container_name)
        return container.upsert_item(body=item)
    except CosmosHttpResponseError as e:
        logger.error("Cosmos DB upsert error: %s (status=%d)", e.message, e.status_code)
        raise