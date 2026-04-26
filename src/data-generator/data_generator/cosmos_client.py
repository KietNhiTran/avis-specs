"""Shared Cosmos DB client for upserting and clearing seed data.

Uses DefaultAzureCredential — zero hardcoded keys.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache

from azure.cosmos import CosmosClient, ContainerProxy
from azure.identity import DefaultAzureCredential

logger = logging.getLogger(__name__)

DATABASE_NAME = os.environ.get("COSMOS_DATABASE", "avis-db")


@lru_cache(maxsize=1)
def _get_cosmos_client() -> CosmosClient:
    endpoint = os.environ.get("COSMOS_ENDPOINT")
    if not endpoint:
        raise EnvironmentError(
            "COSMOS_ENDPOINT environment variable is required. "
            "Example: https://zd-cosmos-avis-dev-sea.documents.azure.com:443/"
        )
    credential = DefaultAzureCredential()
    return CosmosClient(url=endpoint, credential=credential)


def get_container(container_name: str) -> ContainerProxy:
    """Return a Cosmos DB container proxy for the given container name."""
    client = _get_cosmos_client()
    database = client.get_database_client(DATABASE_NAME)
    return database.get_container_client(container_name)


def upsert_items(
    container_name: str,
    items: list[dict],
    *,
    dry_run: bool = False,
    verbose: bool = False,
) -> int:
    """Upsert a list of items into a Cosmos DB container.

    Returns the number of items successfully upserted.
    """
    if dry_run:
        for item in items:
            logger.info("[DRY-RUN] Would upsert %s into %s", item.get("id"), container_name)
        return len(items)

    container = get_container(container_name)
    success = 0
    for item in items:
        item_id = item.get("id", "unknown")
        try:
            container.upsert_item(item)
            success += 1
            if verbose:
                logger.info("  Upserted: %s", item_id)
        except Exception:
            logger.exception("  Failed to upsert %s into %s", item_id, container_name)
    return success


def clear_container(container_name: str, partition_key_path: str) -> int:
    """Delete all items in a container. Returns the number of items deleted.

    partition_key_path is the property name without leading slash, e.g. 'farmerId'.
    """
    container = get_container(container_name)
    query = "SELECT c.id, c[@pk] AS pk FROM c"
    params: list[dict] = [{"name": "@pk", "value": partition_key_path}]
    items = list(container.query_items(query=query, parameters=params, enable_cross_partition_query=True))

    deleted = 0
    for item in items:
        try:
            container.delete_item(item=item["id"], partition_key=item["pk"])
            deleted += 1
        except Exception:
            logger.exception("  Failed to delete %s from %s", item["id"], container_name)
    return deleted
