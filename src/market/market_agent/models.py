"""Pydantic models for Market Agent requests, responses, and data.

Shared models are imported from avis_shared and re-exported for convenience.
Market-specific models (MatchRequest, ConsentRequest, etc.) are defined locally.
"""
from __future__ import annotations

from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

# --- Re-export shared models so existing imports keep working ---------------
from avis_shared.models import (  # noqa: F401
    AgentRegistryEntry,
    BuyerProfile,
    ConsentAuditEntry,
    ConsentStatus,
    CONSENT_TRANSITIONS,
    CriteriaWeights,
    MarketPrice,
    MatchDimensions,
    MatchingRecord,
)


# ---------------------------------------------------------------------------
# Request / Response — API contracts
# ---------------------------------------------------------------------------

class MatchRequest(BaseModel):
    """POST /api/v1/match body."""

    farmer_id: str = Field(..., alias="farmerId")
    region_id: str = Field(..., alias="regionId")
    session_id: Optional[str] = Field(default=None, alias="sessionId")
    message: Optional[str] = Field(default=None, alias="message")

    model_config = {"populate_by_name": True}


class ConsentRequest(BaseModel):
    """POST /api/v1/match/{matchId}/consent body."""

    action: str = Field(..., description="'grant' or 'deny'")
    farmer_id: str = Field(..., alias="farmerId")

    model_config = {"populate_by_name": True}


class MatchMetadata(BaseModel):
    """Inter-agent protocol metadata."""

    confidence_score: float = Field(default=0.0, alias="confidenceScore")
    llm_tokens_used: int = Field(default=0, alias="llmTokensUsed")
    processing_time_ms: int = Field(default=0, alias="processingTimeMs")

    model_config = {"populate_by_name": True}


class MatchResponse(BaseModel):
    """Structured response for POST /api/v1/match."""

    correlation_id: str = Field(
        default_factory=lambda: str(uuid4()), alias="correlationId"
    )
    session_id: Optional[str] = Field(default=None, alias="sessionId")
    match_id: Optional[str] = Field(default=None, alias="matchId")
    farmer_id: str = Field(..., alias="farmerId")
    region_id: str = Field(..., alias="regionId")
    consent_status: Optional[str] = Field(default=None, alias="consentStatus")
    message: str = Field(default="")
    ranked_buyers: list[dict[str, Any]] = Field(
        default_factory=list, alias="rankedBuyers"
    )
    market_context: Optional[str] = Field(default=None, alias="marketContext")
    source_references: list[str] = Field(
        default_factory=list, alias="sourceReferences"
    )
    metadata: MatchMetadata = Field(default_factory=MatchMetadata)
    timestamp: str = Field(default="")

    model_config = {"populate_by_name": True}


class ConsentResponse(BaseModel):
    """Structured response for POST /api/v1/match/{matchId}/consent."""

    correlation_id: str = Field(
        default_factory=lambda: str(uuid4()), alias="correlationId"
    )
    match_id: str = Field(..., alias="matchId")
    consent_status: str = Field(..., alias="consentStatus")
    message: str = Field(default="")
    buyer_details: Optional[dict[str, Any]] = Field(
        default=None, alias="buyerDetails"
    )

    model_config = {"populate_by_name": True}


class ActivityResponse(BaseModel):
    """GET /api/v1/match/activity response."""

    correlation_id: str = Field(
        default_factory=lambda: str(uuid4()), alias="correlationId"
    )
    active_sessions: int = Field(default=0, alias="activeSessions")
    consent_pending: int = Field(default=0, alias="consentPending")
    completed_matches: int = Field(default=0, alias="completedMatches")

    model_config = {"populate_by_name": True}
