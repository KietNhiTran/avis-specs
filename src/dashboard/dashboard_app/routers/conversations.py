"""Conversations & Matching Activity panel endpoints (#67)."""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from dashboard_app.auth import validate_token
from dashboard_app.models import (
    ConversationsResponse,
    FarmerHistoryResponse,
    MatchingResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/dashboard", tags=["conversations"])


def _get_cosmos():
    from dashboard_app.app import _cosmos
    return _cosmos


@router.get("/conversations", response_model=ConversationsResponse)
async def get_conversations(
    _claims: dict[str, Any] = Depends(validate_token),
):
    """List recent conversations ordered by last message timestamp."""
    cosmos = _get_cosmos()
    if cosmos is None:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    try:
        convos = cosmos.get_recent_conversations(limit=50)
        # Enrich with turn count from the turns array
        for c in convos:
            c["turnCount"] = len(c.get("turns", []))
        return ConversationsResponse(conversations=convos, count=len(convos))
    except Exception:
        logger.exception("Failed to query conversations")
        raise HTTPException(status_code=500, detail="Failed to query conversations")


@router.get("/matching-activity", response_model=MatchingResponse)
async def get_matching_activity(
    _claims: dict[str, Any] = Depends(validate_token),
):
    """List recent matching records ordered by last update."""
    cosmos = _get_cosmos()
    if cosmos is None:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    try:
        matches = cosmos.get_recent_matching_activity(limit=50)
        return MatchingResponse(matches=matches, count=len(matches))
    except Exception:
        logger.exception("Failed to query matching records")
        raise HTTPException(status_code=500, detail="Failed to query matching records")


@router.get("/farmers/{farmer_id}/history", response_model=FarmerHistoryResponse)
async def get_farmer_history(
    farmer_id: str,
    _claims: dict[str, Any] = Depends(validate_token),
):
    """Get combined conversation and matching history for a specific farmer."""
    cosmos = _get_cosmos()
    if cosmos is None:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    try:
        convos = cosmos.get_farmer_conversations(farmer_id)
        for c in convos:
            c["turnCount"] = len(c.get("turns", []))
        matches = cosmos.get_farmer_matches(farmer_id)
        return FarmerHistoryResponse(
            farmerId=farmer_id,
            conversations=convos,
            matches=matches,
        )
    except Exception:
        logger.exception("Failed to query farmer history for %s", farmer_id)
        raise HTTPException(status_code=500, detail="Failed to query farmer history")
