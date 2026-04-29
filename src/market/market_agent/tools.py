"""Agent Framework @tool functions for the Market Agent.

All LLM-callable tools use the @tool decorator.  The docstring becomes the
tool schema visible to the model.  Type hints auto-generate JSON schemas.
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Annotated

from agent_framework import tool

from avis_shared.models.matching_record import (
    ConsentStatus,
    CriteriaWeights,
    MatchDimensions,
    MatchingRecord,
)
from market_agent.services.consent_machine import (
    InvalidTransitionError,
    is_expired,
    record_farmer_consent,
    transition,
    advance_to_next_buyer,
)
from market_agent.services.cosmos_service import CosmosService
from market_agent.services.privacy_gate import gate_buyer_response
from market_agent.services.scoring_engine import rank_buyers

logger = logging.getLogger(__name__)

# Module-level service singleton — initialised on first import by app startup
_cosmos: CosmosService | None = None


def init_tools(cosmos: CosmosService) -> None:
    """Wire the shared CosmosService instance into tool functions."""
    global _cosmos  # noqa: PLW0603
    _cosmos = cosmos


def _get_cosmos() -> CosmosService:
    if _cosmos is None:
        raise RuntimeError("Tools not initialised — call init_tools() first")
    return _cosmos


def _get_farmer_context() -> tuple[str, str]:
    """Get farmer_id and region_id from ContextVar (code-injected by orchestrator).

    Returns (farmer_id, region_id). Falls back to empty strings if not set.
    """
    from avis_shared.context_header import agent_farmer_context
    ctx = agent_farmer_context.get()
    return ctx.farmer_id, ctx.region_id


# ---------------------------------------------------------------------------
# Tool 0: get_matching_status
# ---------------------------------------------------------------------------

@tool(approval_mode="never_require")
def get_matching_status(
    farmer_id: Annotated[str, "Farmer identifier (auto-filled from context)"] = "",
) -> str:
    """Check the current matching/consent status for this farmer.

    Call this at the START of every turn to determine where the farmer is
    in the buyer-matching flow. Returns the latest matching record with
    matchId, consentStatus, currentBuyerIndex, and ranked buyer count.
    If no matching record exists, the farmer is in criteria-gathering phase.

    The farmer_id is auto-filled from the orchestrator context if not provided.
    """
    ctx_farmer_id, _ = _get_farmer_context()
    farmer_id = farmer_id or ctx_farmer_id

    if not farmer_id:
        return json.dumps({
            "phase": "criteria-gathering",
            "message": "No farmer context — start criteria collection.",
        })

    cosmos = _get_cosmos()

    # Check session context first (same turn created a match)
    from avis_shared.context_header import agent_farmer_context
    ctx = agent_farmer_context.get()
    session_match_id = ctx.extra.get("match_id", "")

    record_dict = None
    if session_match_id:
        record_dict = cosmos.get_matching_record(session_match_id)

    if not record_dict:
        record_dict = cosmos.get_latest_matching_record_by_farmer(farmer_id)

    if not record_dict:
        return json.dumps({
            "phase": "criteria-gathering",
            "farmerId": farmer_id,
            "matchId": None,
            "message": "No matching record found. Collect the farmer's 5 criteria.",
        })

    record = MatchingRecord(**record_dict)

    # Terminal states mean the previous flow is done — start fresh
    terminal_states = {
        ConsentStatus.DISCLOSED.value,
        ConsentStatus.CONSENT_DENIED.value,
        ConsentStatus.EXPIRED.value,
    }
    if record.consent_status in terminal_states:
        return json.dumps({
            "phase": "criteria-gathering",
            "farmerId": farmer_id,
            "matchId": None,
            "previousMatchId": record.match_id,
            "previousStatus": record.consent_status,
            "message": (
                f"Previous matching session ({record.consent_status}) is complete. "
                "Start a new criteria collection for a fresh match."
            ),
        })

    # Check for consent expiry
    if is_expired(record):
        from market_agent.services.consent_machine import transition as _transition
        record = _transition(record, ConsentStatus.EXPIRED, reason="24-hour timeout")
        from market_agent.services.consent_machine import advance_to_next_buyer as _advance
        record = _advance(record)
        cosmos.update_matching_record(record)

    # Build current buyer summary (privacy-gated)
    current_buyer_summary = None
    if record.ranked_buyers and record.current_buyer_index < len(record.ranked_buyers):
        current = record.ranked_buyers[record.current_buyer_index]
        current_buyer_summary = {
            "buyerId": current.get("buyerId", ""),
            "buyerType": current.get("buyerType", ""),
            "compositeScore": current.get("compositeScore", 0),
            "rank": record.current_buyer_index + 1,
        }

    return json.dumps({
        "phase": record.consent_status,
        "farmerId": farmer_id,
        "matchId": record.match_id,
        "consentStatus": record.consent_status,
        "currentBuyerIndex": record.current_buyer_index,
        "totalRankedBuyers": len(record.ranked_buyers) if record.ranked_buyers else 0,
        "currentBuyer": current_buyer_summary,
        "farmerConsentStatus": record.farmer_consent_status,
        "weights": record.criteria_weights.model_dump() if record.criteria_weights else None,
    }, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tool 1: query_buyer_profiles
# ---------------------------------------------------------------------------

@tool(approval_mode="never_require")
def query_buyer_profiles(
    region_id: Annotated[str, "Region identifier, e.g. 'VN-CT-codo'"] = "",
) -> str:
    """Query buyer profiles available in a region.

    The region_id is auto-filled from the orchestrator context if not provided.
    """
    _, ctx_region_id = _get_farmer_context()
    region_id = region_id or ctx_region_id

    if not region_id:
        return json.dumps({"error": "region_id is required but not provided."})

    cosmos = _get_cosmos()
    buyers = cosmos.get_buyers_by_region(region_id)

    # Strip PII — tools always return privacy-gated data
    safe_buyers = [
        gate_buyer_response(b, ConsentStatus.CRITERIA_GATHERING.value)
        for b in buyers
    ]

    return json.dumps({
        "regionId": region_id,
        "buyerCount": len(safe_buyers),
        "buyers": safe_buyers,
    }, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tool 2: query_market_prices
# ---------------------------------------------------------------------------

@tool(approval_mode="never_require")
def query_market_prices(
    region_id: Annotated[str, "Region identifier, e.g. 'VN-CT-codo'"] = "",
    days: Annotated[int, "Number of recent days to query (default 30)"] = 30,
) -> str:
    """Query recent market prices for crop varieties in a region.

    The region_id is auto-filled from the orchestrator context if not provided.
    """
    _, ctx_region_id = _get_farmer_context()
    region_id = region_id or ctx_region_id

    if not region_id:
        return json.dumps({"error": "region_id is required but not provided."})

    cosmos = _get_cosmos()
    prices = cosmos.get_market_prices(region_id, days=days)

    if not prices:
        return json.dumps({
            "regionId": region_id,
            "days": days,
            "priceCount": 0,
            "message": "No market price data found for this region.",
        })

    # Compute summary stats per variety
    by_variety: dict[str, list[float]] = {}
    for p in prices:
        code = p.get("varietyCode", "unknown")
        by_variety.setdefault(code, []).append(p.get("pricePerKgVnd", 0.0))

    summaries = []
    for code, price_list in by_variety.items():
        avg = sum(price_list) / len(price_list)
        latest = price_list[0] if price_list else 0.0
        trend = "stable"
        if len(price_list) >= 7:
            recent_avg = sum(price_list[:7]) / 7
            older_avg = sum(price_list[7:]) / max(len(price_list) - 7, 1)
            if recent_avg > older_avg * 1.03:
                trend = "rising"
            elif recent_avg < older_avg * 0.97:
                trend = "declining"
        summaries.append({
            "varietyCode": code,
            "averagePriceVnd": round(avg),
            "latestPriceVnd": round(latest),
            "dataPoints": len(price_list),
            "trend": trend,
        })

    return json.dumps({
        "regionId": region_id,
        "days": days,
        "priceCount": len(prices),
        "varieties": summaries,
    }, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tool 3: compute_match_scores
# ---------------------------------------------------------------------------

@tool(approval_mode="never_require")
def compute_match_scores(
    region_id: Annotated[str, "Region identifier, e.g. 'VN-CT-codo'"] = "",
    farmer_id: Annotated[str, "Farmer identifier, e.g. 'farmer-001-minh'"] = "",
    price_weight: Annotated[float, "Weight for price criterion (0.0-1.0)"] = 0.5,
    speed_weight: Annotated[float, "Weight for speed criterion (0.0-1.0)"] = 0.5,
    distance_weight: Annotated[float, "Weight for distance criterion (0.0-1.0)"] = 0.5,
    relationship_weight: Annotated[float, "Weight for relationship criterion (0.0-1.0)"] = 0.5,
    cost_weight: Annotated[float, "Weight for cost criterion (0.0-1.0)"] = 0.5,
) -> str:
    """Compute weighted match scores for all eligible buyers in a region.

    The farmer_id and region_id are auto-filled from the orchestrator context
    if not provided.
    """
    ctx_farmer_id, ctx_region_id = _get_farmer_context()
    farmer_id = farmer_id or ctx_farmer_id
    region_id = region_id or ctx_region_id

    if not region_id or not farmer_id:
        return json.dumps({"error": "farmer_id and region_id are required."})

    cosmos = _get_cosmos()

    weights = CriteriaWeights(
        price=max(0.0, min(1.0, price_weight)),
        speed=max(0.0, min(1.0, speed_weight)),
        distance=max(0.0, min(1.0, distance_weight)),
        relationship=max(0.0, min(1.0, relationship_weight)),
        cost=max(0.0, min(1.0, cost_weight)),
    )

    buyers = cosmos.get_buyers_by_region(region_id)
    if not buyers:
        return json.dumps({
            "regionId": region_id,
            "matchCount": 0,
            "message": "No buyers found for this region.",
        })

    # Get farmer coords for distance scoring
    farmer = cosmos.get_farmer_profile(farmer_id)
    farmer_coords = None
    if farmer:
        loc = farmer.get("location") or {}
        coords = loc.get("coordinates")
        if coords and len(coords) >= 2:
            farmer_coords = (coords[0], coords[1])

    market_prices = cosmos.get_market_prices(region_id)

    ranked = rank_buyers(buyers, weights, farmer_coords, market_prices)

    # Build privacy-gated response
    ranked_response = []
    for score in ranked:
        buyer_raw = next(
            (b for b in buyers if b.get("buyerId") == score.buyer_id), {}
        )
        safe_buyer = gate_buyer_response(
            buyer_raw, ConsentStatus.CRITERIA_GATHERING.value
        )
        ranked_response.append({
            "buyerId": score.buyer_id,
            "compositeScore": score.composite_score,
            "dimensions": score.dimensions.model_dump(),
            "buyerType": safe_buyer.get("buyerType", ""),
            "capacityTonsPerMonth": safe_buyer.get("capacityTonsPerMonth", 0),
            "preferredVarieties": safe_buyer.get("preferredVarieties", []),
        })

    # Create a matching record in Cosmos so request_buyer_consent can find it
    now = datetime.now(timezone.utc).isoformat()
    match_id = f"match-{uuid.uuid4().hex[:12]}"
    top_buyer_id = ranked_response[0]["buyerId"] if ranked_response else ""
    top_score = ranked_response[0]["compositeScore"] if ranked_response else 0.0
    top_dims = ranked_response[0]["dimensions"] if ranked_response else {}

    record = MatchingRecord(
        id=match_id,
        matchId=match_id,
        farmerId=farmer_id,
        regionId=region_id,
        buyerId=top_buyer_id,
        criteriaWeights=weights,
        matchScore=top_score,
        matchDimensions=MatchDimensions(**top_dims) if top_dims else None,
        rankedBuyers=ranked_response,
        currentBuyerIndex=0,
        consentStatus=ConsentStatus.MATCHING.value,
        consentAuditTrail=[],
        createdAt=now,
        lastUpdated=now,
    )
    cosmos.create_matching_record(record)
    # Store match_id in session context so other tools can find it reliably
    from avis_shared.context_header import agent_farmer_context
    ctx = agent_farmer_context.get()
    ctx.extra["match_id"] = match_id
    logger.info("Created matching record %s for farmer %s", match_id, farmer_id)

    return json.dumps({
        "regionId": region_id,
        "farmerId": farmer_id,
        "matchId": match_id,
        "matchCount": len(ranked_response),
        "weights": weights.model_dump(),
        "rankedBuyers": ranked_response,
    }, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tool 4: request_buyer_consent
# ---------------------------------------------------------------------------

@tool(approval_mode="never_require")
def request_buyer_consent(
    match_id: Annotated[str, "Matching record ID (optional — auto-discovered from farmer)"] = "",
    buyer_id: Annotated[str, "Buyer ID to request consent from (optional — uses top buyer)"] = "",
) -> str:
    """Request consent from a buyer to share their contact details with the farmer.

    The match_id is auto-discovered from the farmer's latest matching record
    if not provided. The buyer_id defaults to the top-ranked buyer.
    """
    cosmos = _get_cosmos()

    # Auto-discover match_id from farmer context if LLM didn't provide it
    record_dict = cosmos.get_matching_record(match_id) if match_id else None
    if not record_dict:
        # Try session context fallback
        from avis_shared.context_header import agent_farmer_context
        ctx = agent_farmer_context.get()
        session_match_id = ctx.extra.get("match_id", "")
        if session_match_id:
            logger.info("Auto-discovering match from session context: %s", session_match_id)
            record_dict = cosmos.get_matching_record(session_match_id)
            if record_dict:
                match_id = session_match_id
    if not record_dict:
        # Last resort: find latest matching record for this farmer from Cosmos
        from avis_shared.context_header import agent_farmer_context
        ctx = agent_farmer_context.get()
        if ctx.farmer_id:
            records = cosmos.get_matching_records_by_farmer(ctx.farmer_id)
            if records:
                record_dict = records[0]  # Most recent
                match_id = record_dict.get("matchId", record_dict.get("id", ""))
                logger.info("Auto-discovered match %s for farmer %s", match_id, ctx.farmer_id)
    if not record_dict:
        return json.dumps({"error": f"No matching record found. match_id={match_id}"})

    record = MatchingRecord(**record_dict)

    # Auto-fill buyer_id from the record's current top buyer if not provided
    if not buyer_id:
        buyer_id = record.buyer_id or ""
        if not buyer_id and record.ranked_buyers:
            idx = record.current_buyer_index or 0
            if idx < len(record.ranked_buyers):
                buyer_id = record.ranked_buyers[idx].get("buyerId", "")
        logger.info("Auto-filled buyer_id: %s", buyer_id)

    # Handle expiry if stuck in consent-requested
    if is_expired(record):
        record = transition(record, ConsentStatus.EXPIRED, reason="24-hour timeout")
        record = advance_to_next_buyer(record)
        cosmos.update_matching_record(record)

    try:
        current = ConsentStatus(record.consent_status)

        # Advance through prerequisite states if needed
        if current == ConsentStatus.CRITERIA_GATHERING:
            record = transition(
                record, ConsentStatus.MATCHING,
                reason="Advancing to matching phase",
            )

        # Step 1: Record farmer consent to share their info with buyer
        if record.farmer_consent_status != "granted":
            record = record_farmer_consent(
                record,
                granted=True,
                reason=f"Farmer agreed to share info with buyer {buyer_id}",
            )
            logger.info(
                "Farmer consent recorded for match %s — scope: %s",
                match_id, record.farmer_consent_scope,
            )

        # Set the target buyer on the record
        record.buyer_id = buyer_id

        # Step 2: Transition to consent-requested (farmer consent guard passes)
        record = transition(
            record, ConsentStatus.CONSENT_REQUESTED,
            reason=f"Consent request sent to buyer {buyer_id}",
        )
        cosmos.update_matching_record(record)

        # ── MVP SIMULATION ──────────────────────────────────────────
        # Production: send SMS/push notification to buyer via mobile
        # app gateway, then await async callback at
        # POST /api/v1/match/{matchId}/consent
        # MVP: buyer always grants consent immediately
        logger.info(
            "Consent request sent to buyer %s for match %s (simulated)",
            buyer_id, match_id,
        )
        logger.info(
            "Buyer %s granted consent for match %s (simulated — MVP)",
            buyer_id, match_id,
        )
        # ── END MVP SIMULATION ──────────────────────────────────────

        # Step 3: Record the buyer's consent decision
        record = transition(
            record, ConsentStatus.CONSENT_GRANTED,
            reason=f"Buyer {buyer_id} granted consent (simulated)",
        )
        record = transition(
            record, ConsentStatus.DISCLOSED,
            reason="Auto-disclose after mutual consent",
        )

    except InvalidTransitionError as exc:
        return json.dumps({"error": str(exc), "currentState": record.consent_status})

    cosmos.update_matching_record(record)

    # Return full buyer details (now disclosed)
    buyer = cosmos.get_buyer_profile(buyer_id)
    buyer_details = None
    if buyer:
        buyer_details = gate_buyer_response(buyer, record.consent_status)

    return json.dumps({
        "matchId": match_id,
        "consentStatus": record.consent_status,
        "buyerId": buyer_id,
        "farmerConsentStatus": record.farmer_consent_status,
        "farmerConsentScope": record.farmer_consent_scope,
        "buyerConsentSimulated": True,
        "buyerDetails": buyer_details,
    }, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tool 5: skip_current_buyer
# ---------------------------------------------------------------------------

@tool(approval_mode="never_require")
def skip_current_buyer(
    match_id: Annotated[str, "Matching record ID (optional — auto-discovered from farmer)"] = "",
) -> str:
    """Skip the current buyer and advance to the next ranked buyer.

    The match_id is auto-discovered from the farmer's latest matching record
    if not provided.
    """
    cosmos = _get_cosmos()

    # Auto-discover match_id
    record_dict = cosmos.get_matching_record(match_id) if match_id else None
    if not record_dict:
        from avis_shared.context_header import agent_farmer_context
        ctx = agent_farmer_context.get()
        session_match_id = ctx.extra.get("match_id", "")
        if session_match_id:
            record_dict = cosmos.get_matching_record(session_match_id)
            if record_dict:
                match_id = session_match_id
    if not record_dict:
        from avis_shared.context_header import agent_farmer_context
        ctx = agent_farmer_context.get()
        if ctx.farmer_id:
            records = cosmos.get_matching_records_by_farmer(ctx.farmer_id)
            if records:
                record_dict = records[0]
                match_id = record_dict.get("matchId", record_dict.get("id", ""))
    if not record_dict:
        return json.dumps({"error": f"No matching record found. match_id={match_id}"})

    record = MatchingRecord(**record_dict)

    try:
        current = ConsentStatus(record.consent_status)
        # If consent was requested, deny it first to enable the transition
        if current == ConsentStatus.CONSENT_REQUESTED:
            record = transition(
                record, ConsentStatus.CONSENT_DENIED,
                reason="Farmer skipped current buyer",
            )

        record = advance_to_next_buyer(record)

    except InvalidTransitionError as exc:
        return json.dumps({"error": str(exc), "currentState": record.consent_status})

    cosmos.update_matching_record(record)

    next_buyer_available = bool(record.buyer_id)
    return json.dumps({
        "matchId": match_id,
        "consentStatus": record.consent_status,
        "currentBuyerIndex": record.current_buyer_index,
        "buyerId": record.buyer_id,
        "message": (
            f"Advanced to buyer #{record.current_buyer_index + 1}."
            if next_buyer_available
            else "No more buyers available in the ranked list."
        ),
    }, ensure_ascii=False)
