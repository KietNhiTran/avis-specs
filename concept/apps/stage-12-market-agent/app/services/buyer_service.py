"""Buyer profile retrieval and search service."""

from azure.core.exceptions import HttpResponseError, ResourceNotFoundError
from app.clients.cosmos_client import get_buyer_profiles_container
from app.models.buyer import BuyerProfile
import structlog

logger = structlog.get_logger()


def get_buyer_profile(buyer_id: str) -> BuyerProfile | None:
    """Retrieve a single buyer profile.

    Args:
        buyer_id: The buyer's unique identifier.

    Returns:
        BuyerProfile if found, None otherwise.
    """
    container = get_buyer_profiles_container()

    try:
        item = container.read_item(item=buyer_id, partition_key=buyer_id)
        return BuyerProfile(**item)
    except ResourceNotFoundError:
        logger.warning("Buyer profile not found", buyer_id=buyer_id)
        return None
    except HttpResponseError as e:
        logger.error("Failed to read buyer profile", buyer_id=buyer_id, error=str(e))
        raise


def search_buyers(crop_type: str, region_id: str = "") -> list[BuyerProfile]:
    """Find active buyers matching crop type and optionally region.

    Args:
        crop_type: The crop type to match (e.g., "rice").
        region_id: Optional region filter.

    Returns:
        List of matching active buyer profiles.
    """
    container = get_buyer_profiles_container()

    query = (
        "SELECT * FROM c WHERE c.isActive = true "
        "AND ARRAY_CONTAINS(c.cropPreferences, @cropType)"
    )
    parameters: list[dict] = [{"name": "@cropType", "value": crop_type}]

    if region_id:
        query += " AND c.regionId = @regionId"
        parameters.append({"name": "@regionId", "value": region_id})

    try:
        items = list(
            container.query_items(
                query=query,
                parameters=parameters,
                enable_cross_partition_query=True,
            )
        )
        buyers = [BuyerProfile(**item) for item in items]
        logger.info(
            "Buyer search completed",
            crop_type=crop_type,
            region_id=region_id,
            results=len(buyers),
        )
        return buyers
    except HttpResponseError as e:
        logger.error("Buyer search failed", error=str(e))
        raise