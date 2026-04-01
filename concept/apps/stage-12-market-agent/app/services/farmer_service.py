"""Farmer profile retrieval service."""

from azure.core.exceptions import HttpResponseError, ResourceNotFoundError
from app.clients.cosmos_client import get_farmer_profiles_container
from app.models.farmer import FarmerProfile
import structlog

logger = structlog.get_logger()


def get_farmer_profile(farmer_id: str) -> FarmerProfile | None:
    """Retrieve a farmer profile from Cosmos DB.

    Args:
        farmer_id: The farmer's unique identifier.

    Returns:
        FarmerProfile if found, None otherwise.
    """
    container = get_farmer_profiles_container()

    try:
        item = container.read_item(item=farmer_id, partition_key=farmer_id)
        logger.info("Farmer profile retrieved", farmer_id=farmer_id)
        return FarmerProfile(**item)
    except ResourceNotFoundError:
        logger.warning("Farmer profile not found", farmer_id=farmer_id)
        return None
    except HttpResponseError as e:
        logger.error("Failed to read farmer profile", farmer_id=farmer_id, error=str(e))
        raise