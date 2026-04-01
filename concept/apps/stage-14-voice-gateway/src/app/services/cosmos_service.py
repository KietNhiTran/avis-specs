"""Cosmos DB client for farmer profile lookups.

Uses managed identity via DefaultAzureCredential — no connection
strings or access keys.
"""

import logging
from functools import lru_cache
from typing import Any

from azure.cosmos import CosmosClient

from src.app.config import get_settings
from src.app.identity import get_credential

logger = logging.getLogger(__name__)


@lru_cache()
def _get_cosmos_client() -> CosmosClient:
    """Create and cache the Cosmos DB client with managed identity."""
    settings = get_settings()
    credential = get_credential()
    return CosmosClient(
        url=settings.cosmos_db_endpoint,
        credential=credential,
    )


def _get_container(container_name: str):
    """Get a Cosmos DB container reference."""
    settings = get_settings()
    client = _get_cosmos_client()
    database = client.get_database_client(settings.cosmos_db_database)
    return database.get_container_client(container_name)


def get_farmer_profile(farmer_id: str) -> dict[str, Any] | None:
    """Read a farmer profile from Cosmos DB.

    Args:
        farmer_id: The partition key and document ID for the farmer.

    Returns:
        Farmer profile dict, or None if not found.
    """
    try:
        container = _get_container("farmer-profiles")
        item = container.read_item(item=farmer_id, partition_key=farmer_id)
        logger.info("Loaded farmer profile for %s", farmer_id)
        return dict(item)
    except Exception as e:
        error_code = getattr(e, "status_code", None)
        if error_code == 404:
            logger.warning("Farmer profile not found: %s", farmer_id)
            return None
        logger.error("Error reading farmer profile %s: %s", farmer_id, e)
        raise


def get_conversation(farmer_id: str, session_id: str) -> dict[str, Any] | None:
    """Read a conversation session from Cosmos DB.

    Args:
        farmer_id: Partition key.
        session_id: Document ID.

    Returns:
        Conversation dict, or None if not found.
    """
    try:
        container = _get_container("conversations")
        item = container.read_item(item=session_id, partition_key=farmer_id)
        return dict(item)
    except Exception as e:
        error_code = getattr(e, "status_code", None)
        if error_code == 404:
            return None
        logger.error("Error reading conversation %s: %s", session_id, e)
        raise


def upsert_conversation(conversation: dict[str, Any]) -> dict[str, Any]:
    """Create or update a conversation document.

    Args:
        conversation: The conversation document with farmerId partition key.

    Returns:
        The upserted document.
    """
    try:
        container = _get_container("conversations")
        result = container.upsert_item(body=conversation)
        logger.info("Upserted conversation %s", conversation.get("id", "unknown"))
        return dict(result)
    except Exception as e:
        logger.error("Error upserting conversation: %s", e)
        raise