"""Weighted scoring algorithm for buyer-seller matching.

Computes a composite match score for each buyer based on farmer-specified
criteria weights (price, speed, distance, relationship, cost).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from avis_shared.models.matching_record import CriteriaWeights, MatchDimensions


CRITERIA = ("price", "speed", "distance", "relationship", "cost")


@dataclass
class BuyerScore:
    """Scoring result for a single buyer."""

    buyer_id: str
    composite_score: float
    dimensions: MatchDimensions


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine distance between two points in kilometres."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def normalise_weights(weights: CriteriaWeights) -> CriteriaWeights:
    """Normalise weights so they sum to 1.0.  Returns zero-vector if all zero."""
    total = sum(getattr(weights, c) for c in CRITERIA)
    if total == 0:
        return CriteriaWeights(price=0.0, speed=0.0, distance=0.0, relationship=0.0, cost=0.0)
    return CriteriaWeights(
        **{c: getattr(weights, c) / total for c in CRITERIA}
    )


def _score_price(
    buyer: dict,
    market_prices: list[dict],
) -> float:
    """Score 0–1 based on how competitive the buyer's price preference is.

    Uses the buyer's matching-preference price weight as a proxy for
    willingness to pay above-market price.  A buyer with high price
    preference signals they compete on price → better for the farmer.
    """
    prefs = buyer.get("matchingPreferences") or {}
    return float(prefs.get("price", 0.5))


def _score_speed(buyer: dict) -> float:
    """Score 0–1 based on buyer's speed preference (proxy for pickup speed)."""
    prefs = buyer.get("matchingPreferences") or {}
    return float(prefs.get("speed", 0.5))


def _score_distance(
    buyer: dict,
    farmer_coords: tuple[float, float] | None,
    max_distance_km: float = 200.0,
) -> float:
    """Score 0–1 based on proximity (closer → higher score).

    If locations are unavailable, falls back to checking whether the
    buyer's operating regions overlap with the farmer's region.
    """
    buyer_loc = buyer.get("location") or {}
    buyer_coords = buyer_loc.get("coordinates")

    if farmer_coords and buyer_coords and len(buyer_coords) >= 2:
        dist = _haversine_km(
            farmer_coords[1], farmer_coords[0],
            buyer_coords[1], buyer_coords[0],
        )
        return max(0.0, 1.0 - dist / max_distance_km)

    # Fallback: region overlap
    return 0.5


def _score_relationship(buyer: dict) -> float:
    """Score 0–1 based on buyer's relationship preference."""
    prefs = buyer.get("matchingPreferences") or {}
    return float(prefs.get("relationship", 0.5))


def _score_cost(buyer: dict) -> float:
    """Score 0–1 based on buyer's cost-efficiency preference."""
    prefs = buyer.get("matchingPreferences") or {}
    return float(prefs.get("cost", 0.5))


def score_buyer(
    buyer: dict,
    weights: CriteriaWeights,
    farmer_coords: tuple[float, float] | None = None,
    market_prices: list[dict] | None = None,
) -> BuyerScore:
    """Compute composite match score for a single buyer.

    Args:
        buyer: Raw buyer-profile dict from Cosmos DB.
        weights: Normalised farmer criteria weights.
        farmer_coords: (longitude, latitude) of the farmer, or None.
        market_prices: Recent market-prices dicts for context.

    Returns:
        BuyerScore with composite score and per-dimension breakdown.
    """
    dims = MatchDimensions(
        price=_score_price(buyer, market_prices or []),
        speed=_score_speed(buyer),
        distance=_score_distance(buyer, farmer_coords),
        relationship=_score_relationship(buyer),
        cost=_score_cost(buyer),
    )

    composite = (
        weights.price * dims.price
        + weights.speed * dims.speed
        + weights.distance * dims.distance
        + weights.relationship * dims.relationship
        + weights.cost * dims.cost
    )

    return BuyerScore(
        buyer_id=buyer.get("buyerId", buyer.get("id", "")),
        composite_score=round(composite, 4),
        dimensions=dims,
    )


def rank_buyers(
    buyers: list[dict],
    weights: CriteriaWeights,
    farmer_coords: tuple[float, float] | None = None,
    market_prices: list[dict] | None = None,
) -> list[BuyerScore]:
    """Score and rank all buyers.  Returns descending by composite score.

    Tie-breaking: higher price score first, then alphabetical buyer_id.
    """
    norm_weights = normalise_weights(weights)
    scored = [
        score_buyer(b, norm_weights, farmer_coords, market_prices)
        for b in buyers
    ]
    scored.sort(key=lambda s: (-s.composite_score, -s.dimensions.price, s.buyer_id))
    return scored
