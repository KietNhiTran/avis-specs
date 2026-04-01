"""Buyer-seller matching algorithm with multi-criteria scoring."""

import math
from app.models.buyer import BuyerProfile
from app.models.farmer import FarmerProfile
from app.models.matching import BuyerMatchScore, CriteriaWeights
import structlog

logger = structlog.get_logger()

# Market reference values for score normalization
REFERENCE_PRICE_VND_PER_KG = 12000.0
MAX_DISTANCE_KM = 200.0
MAX_PAYMENT_DAYS = 60


def calculate_distance_km(
    coord1: list[float], coord2: list[float]
) -> float:
    """Calculate approximate distance between two GeoJSON coordinates using Haversine.

    Args:
        coord1: [longitude, latitude] of first point.
        coord2: [longitude, latitude] of second point.

    Returns:
        Distance in kilometers.
    """
    lon1, lat1 = math.radians(coord1[0]), math.radians(coord1[1])
    lon2, lat2 = math.radians(coord2[0]), math.radians(coord2[1])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    earth_radius_km = 6371.0
    return earth_radius_km * c


def _score_price(buyer: BuyerProfile, crop_type: str) -> float:
    """Score buyer on price (higher price = higher score)."""
    for pricing in buyer.pricing:
        if pricing.crop_type == crop_type:
            return min(pricing.price_per_kg / REFERENCE_PRICE_VND_PER_KG, 1.0)
    return 0.3  # Default if no pricing found


def _score_speed(buyer: BuyerProfile) -> float:
    """Score buyer on payment speed (fewer days = higher score)."""
    if buyer.payment_terms:
        days = buyer.payment_terms.days_to_payment
        return max(0.0, 1.0 - (days / MAX_PAYMENT_DAYS))
    return 0.5


def _score_distance(
    farmer: FarmerProfile, buyer: BuyerProfile
) -> float:
    """Score buyer on distance (shorter = higher score)."""
    if not farmer.farm_location or not buyer.collection_point:
        return 0.5  # Unknown distance gets neutral score

    distance = calculate_distance_km(
        farmer.farm_location.coordinates,
        buyer.collection_point.coordinates,
    )
    return max(0.0, 1.0 - (distance / MAX_DISTANCE_KM))


def _score_relationship(buyer: BuyerProfile) -> float:
    """Score buyer on reliability / relationship history."""
    return buyer.reliability_score


def _score_cost(farmer: FarmerProfile, buyer: BuyerProfile) -> float:
    """Estimate transport cost score (lower cost = higher score)."""
    if not farmer.farm_location or not buyer.collection_point:
        return 0.5

    distance = calculate_distance_km(
        farmer.farm_location.coordinates,
        buyer.collection_point.coordinates,
    )
    # Simple cost model: cost increases with distance
    cost_factor = distance / MAX_DISTANCE_KM
    return max(0.0, 1.0 - cost_factor)


def score_buyer(
    farmer: FarmerProfile,
    buyer: BuyerProfile,
    weights: CriteriaWeights,
) -> BuyerMatchScore:
    """Calculate weighted match score for a single buyer.

    Args:
        farmer: The farmer profile.
        buyer: The buyer profile to score.
        weights: Multi-criteria weights from farmer preferences.

    Returns:
        BuyerMatchScore with breakdown and anonymized summary.
    """
    price = _score_price(buyer, farmer.crop_type)
    speed = _score_speed(buyer)
    distance = _score_distance(farmer, buyer)
    relationship = _score_relationship(buyer)
    cost = _score_cost(farmer, buyer)

    overall = (
        weights.price * price
        + weights.speed * speed
        + weights.distance * distance
        + weights.relationship * relationship
        + weights.cost * cost
    )

    # Anonymized summary without PII
    summary = (
        f"Buyer in {buyer.region_id or 'your area'}: "
        f"price {'above' if price > 0.6 else 'near'} market average, "
        f"{'fast' if speed > 0.6 else 'standard'} payment, "
        f"{'nearby' if distance > 0.6 else 'moderate distance'}"
    )

    return BuyerMatchScore(
        buyerId=buyer.buyer_id,
        overallScore=round(overall, 3),
        priceScore=round(price, 3),
        speedScore=round(speed, 3),
        distanceScore=round(distance, 3),
        relationshipScore=round(relationship, 3),
        costScore=round(cost, 3),
        summary=summary,
    )


def rank_buyers(
    farmer: FarmerProfile,
    buyers: list[BuyerProfile],
    weights: CriteriaWeights,
) -> list[BuyerMatchScore]:
    """Score and rank all candidate buyers for a farmer.

    Args:
        farmer: The farmer profile.
        buyers: List of candidate buyer profiles.
        weights: Multi-criteria weights.

    Returns:
        List of BuyerMatchScore sorted by overall score descending.
    """
    scores = [score_buyer(farmer, buyer, weights) for buyer in buyers]
    scores.sort(key=lambda s: s.overall_score, reverse=True)

    logger.info(
        "Buyer ranking completed",
        farmer_id=farmer.farmer_id,
        candidates=len(buyers),
        top_score=scores[0].overall_score if scores else 0.0,
    )
    return scores[:10]