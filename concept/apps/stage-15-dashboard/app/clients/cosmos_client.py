"""Cosmos DB client for read-only dashboard queries and alert review updates."""

import logging
import time
from functools import lru_cache
from typing import Any

from azure.cosmos import CosmosClient, PartitionKey
from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError
from azure.identity import CredentialUnavailableError

from app.identity import get_credential
from app.config import get_settings

logger = logging.getLogger(__name__)

# Maximum number of items to return from any query
MAX_QUERY_RESULTS = 100


@lru_cache()
def get_cosmos_client() -> CosmosClient:
    """Create and cache a Cosmos DB client using managed identity."""
    settings = get_settings()
    credential = get_credential()

    if not settings.cosmos_endpoint:
        raise ValueError("COSMOS_DB_ENDPOINT is not configured")

    logger.info("Initializing Cosmos DB client for endpoint: %s", settings.cosmos_endpoint)
    return CosmosClient(url=settings.cosmos_endpoint, credential=credential)


def _get_container(container_name: str):
    """Get a Cosmos DB container reference."""
    settings = get_settings()
    client = get_cosmos_client()
    database = client.get_database_client(settings.cosmos_database)
    return database.get_container_client(container_name)


def query_items(
    container_name: str,
    query: str,
    parameters: list[dict[str, Any]] | None = None,
    partition_key: str | None = None,
    max_items: int = MAX_QUERY_RESULTS,
) -> list[dict]:
    """
    Query items from a Cosmos DB container with a hard result limit.

    Args:
        container_name: Name of the container to query.
        query: SQL query string with @parameter placeholders.
        parameters: List of parameter dicts [{"name": "@param", "value": val}].
        partition_key: Optional partition key for cross-partition optimization.
        max_items: Maximum total results to return (hard cap, not page size).

    Returns:
        List of matching documents, capped at max_items.
    """
    try:
        container = _get_container(container_name)

        query_kwargs: dict[str, Any] = {
            "query": query,
            "max_item_count": min(max_items, MAX_QUERY_RESULTS),
            "enable_cross_partition_query": partition_key is None,
        }
        if parameters:
            query_kwargs["parameters"] = parameters
        if partition_key:
            query_kwargs["partition_key"] = partition_key

        items_iter = container.query_items(**query_kwargs)

        # Enforce hard cap on total results to prevent unbounded memory usage
        results: list[dict] = []
        for item in items_iter:
            results.append(item)
            if len(results) >= max_items:
                break

        logger.debug(
            "Queried %d items from container '%s'", len(results), container_name
        )
        return results

    except CredentialUnavailableError:
        logger.error(
            "Authentication failed for Cosmos DB. "
            "Verify managed identity has 'Cosmos DB Built-in Data Contributor' role."
        )
        raise
    except CosmosHttpResponseError as e:
        if e.status_code == 403:
            logger.error(
                "Authorization failed for Cosmos DB container '%s'. "
                "Check RBAC role assignments for managed identity.",
                container_name,
            )
        else:
            logger.error(
                "Cosmos DB query error on container '%s': %s", container_name, e.message
            )
        raise


def read_item(container_name: str, item_id: str, partition_key: str) -> dict | None:
    """Read a single item by ID and partition key."""
    try:
        container = _get_container(container_name)
        item = container.read_item(item=item_id, partition_key=partition_key)
        return dict(item)
    except CosmosResourceNotFoundError:
        logger.warning(
            "Item '%s' not found in container '%s'", item_id, container_name
        )
        return None
    except CosmosHttpResponseError as e:
        logger.error("Cosmos DB read error: %s", e.message)
        raise


def patch_item(
    container_name: str,
    item_id: str,
    partition_key: str,
    operations: list[dict[str, Any]],
) -> dict:
    """
    Patch an item using Cosmos DB partial update.

    Args:
        container_name: Container name.
        item_id: Document ID.
        partition_key: Partition key value.
        operations: List of patch operations, e.g.:
            [{"op": "set", "path": "/reviewStatus", "value": "reviewed"}]

    Returns:
        Updated document.
    """
    try:
        container = _get_container(container_name)
        result = container.patch_item(
            item=item_id,
            partition_key=partition_key,
            patch_operations=operations,
        )
        logger.info(
            "Patched item '%s' in container '%s'", item_id, container_name
        )
        return dict(result)
    except CosmosResourceNotFoundError:
        logger.warning(
            "Item '%s' not found for patch in container '%s'", item_id, container_name
        )
        raise
    except CosmosHttpResponseError as e:
        if e.status_code == 403:
            logger.error(
                "Authorization failed for Cosmos DB patch. "
                "Verify managed identity has 'Cosmos DB Built-in Data Contributor' role."
            )
        else:
            logger.error("Cosmos DB patch error: %s", e.message)
        raise