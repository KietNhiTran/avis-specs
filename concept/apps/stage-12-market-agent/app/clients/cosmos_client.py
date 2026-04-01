"""Cosmos DB client factory using managed identity (Entra RBAC)."""

from functools import lru_cache
from azure.cosmos import CosmosClient
from azure.cosmos.container import ContainerProxy
from azure.cosmos.database import DatabaseProxy
from app.config import get_settings
from app.identity import get_credential
import structlog

logger = structlog.get_logger()


@lru_cache()
def get_cosmos_client() -> CosmosClient:
    """Create and cache the Cosmos DB client with managed identity."""
    settings = get_settings()
    credential = get_credential()

    logger.info("Initializing Cosmos DB client", endpoint=settings.cosmos_db_endpoint)
    return CosmosClient(url=settings.cosmos_db_endpoint, credential=credential)


@lru_cache()
def get_database() -> DatabaseProxy:
    """Get the AVIS database proxy."""
    settings = get_settings()
    client = get_cosmos_client()
    return client.get_database_client(settings.cosmos_db_database)


def get_buyer_profiles_container() -> ContainerProxy:
    """Get the buyer-profiles container proxy."""
    settings = get_settings()
    db = get_database()
    return db.get_container_client(settings.cosmos_buyer_profiles_container)


def get_matching_records_container() -> ContainerProxy:
    """Get the matching-records container proxy."""
    settings = get_settings()
    db = get_database()
    return db.get_container_client(settings.cosmos_matching_records_container)


def get_farmer_profiles_container() -> ContainerProxy:
    """Get the farmer-profiles container proxy."""
    settings = get_settings()
    db = get_database()
    return db.get_container_client(settings.cosmos_farmer_profiles_container)