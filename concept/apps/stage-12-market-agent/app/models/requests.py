"""API request and response models."""

from pydantic import BaseModel, Field
from typing import Optional
from app.models.matching import CriteriaWeights, BuyerMatchScore


class MatchRequest(BaseModel):
    """Request to start or continue a matching session."""

    farmer_id: str = Field(..., alias="farmerId")
    crop_type: str = Field("rice", alias="cropType")
    variety: str = ""
    quantity_kg: float = Field(..., alias="quantityKg")
    criteria_weights: Optional[CriteriaWeights] = Field(None, alias="criteriaWeights")
    session_context: Optional[str] = Field(None, alias="sessionContext")

    model_config = {"populate_by_name": True}


class MatchResponse(BaseModel):
    """Response from matching endpoint."""

    match_id: str = Field(..., alias="matchId")
    farmer_id: str = Field(..., alias="farmerId")
    status: str  # "criteria_needed", "matches_found", "consent_pending", "consent_granted", "no_matches"
    message: str
    scores: list[BuyerMatchScore] = Field(default_factory=list)
    buyer_count: int = Field(0, alias="buyerCount")
    top_match_summary: Optional[str] = Field(None, alias="topMatchSummary")

    model_config = {"populate_by_name": True}


class ConsentRequest(BaseModel):
    """Request to initiate buyer consent."""

    buyer_id: str = Field(..., alias="buyerId")


class ConsentStatusResponse(BaseModel):
    """Consent status response."""

    match_id: str = Field(..., alias="matchId")
    consent_status: str = Field(..., alias="consentStatus")
    buyer_disclosed: bool = Field(False, alias="buyerDisclosed")
    buyer_info: Optional[dict] = Field(None, alias="buyerInfo")
    message: str = ""

    model_config = {"populate_by_name": True}


class MarketAnalyzeRequest(BaseModel):
    """Request from orchestrator for market analysis."""

    farmer_id: str = Field(..., alias="farmerId")
    query: str
    crop_type: str = Field("rice", alias="cropType")
    quantity_kg: Optional[float] = Field(None, alias="quantityKg")
    session_context: Optional[str] = Field(None, alias="sessionContext")

    model_config = {"populate_by_name": True}


class MarketAnalyzeResponse(BaseModel):
    """Response to orchestrator with market analysis."""

    farmer_id: str = Field(..., alias="farmerId")
    response_text: str = Field(..., alias="responseText")
    match_id: Optional[str] = Field(None, alias="matchId")
    action_required: Optional[str] = Field(None, alias="actionRequired")
    metadata: dict = Field(default_factory=dict)

    model_config = {"populate_by_name": True}


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    service: str
    checks: dict = Field(default_factory=dict)