"""Matching record data models."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CriteriaWeights(BaseModel):
    """Multi-criteria trade-off weights from farmer walkthrough."""

    price: float = Field(0.2, ge=0.0, le=1.0)
    speed: float = Field(0.2, ge=0.0, le=1.0)
    distance: float = Field(0.2, ge=0.0, le=1.0)
    relationship: float = Field(0.2, ge=0.0, le=1.0)
    cost: float = Field(0.2, ge=0.0, le=1.0)


class BuyerMatchScore(BaseModel):
    """Individual buyer match score breakdown."""

    buyer_id: str = Field(..., alias="buyerId")
    overall_score: float = Field(..., alias="overallScore")
    price_score: float = Field(0.0, alias="priceScore")
    speed_score: float = Field(0.0, alias="speedScore")
    distance_score: float = Field(0.0, alias="distanceScore")
    relationship_score: float = Field(0.0, alias="relationshipScore")
    cost_score: float = Field(0.0, alias="costScore")
    # Anonymized summary - no PII until consent
    summary: str = ""

    model_config = {"populate_by_name": True}


class MatchingRecord(BaseModel):
    """Matching record in Cosmos DB."""

    id: str = Field(..., alias="id")
    farmer_id: str = Field(..., alias="farmerId")
    match_id: str = Field(..., alias="matchId")
    buyer_id: str = Field("", alias="buyerId")
    crop_type: str = Field("rice", alias="cropType")
    quantity_kg: float = Field(0.0, alias="quantityKg")
    criteria_weights: Optional[CriteriaWeights] = Field(None, alias="criteriaWeights")
    scores: list[BuyerMatchScore] = Field(default_factory=list)
    selected_buyer_id: Optional[str] = Field(None, alias="selectedBuyerId")
    consent_status: str = Field("none", alias="consentStatus")
    consent_requested_at: Optional[str] = Field(None, alias="consentRequestedAt")
    consent_responded_at: Optional[str] = Field(None, alias="consentRespondedAt")
    buyer_disclosed: bool = Field(False, alias="buyerDisclosed")
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(), alias="createdAt"
    )
    updated_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(), alias="updatedAt"
    )

    model_config = {"populate_by_name": True}