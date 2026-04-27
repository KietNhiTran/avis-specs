"""Matching record Cosmos DB document model."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ConsentStatus(str, Enum):
    """Consent state machine states."""

    CRITERIA_GATHERING = "criteria-gathering"
    MATCHING = "matching"
    CONSENT_REQUESTED = "consent-requested"
    CONSENT_GRANTED = "consent-granted"
    CONSENT_DENIED = "consent-denied"
    EXPIRED = "expired"
    DISCLOSED = "disclosed"


# Valid state transitions
CONSENT_TRANSITIONS: dict[ConsentStatus, list[ConsentStatus]] = {
    ConsentStatus.CRITERIA_GATHERING: [ConsentStatus.MATCHING],
    ConsentStatus.MATCHING: [ConsentStatus.CONSENT_REQUESTED],
    ConsentStatus.CONSENT_REQUESTED: [
        ConsentStatus.CONSENT_GRANTED,
        ConsentStatus.CONSENT_DENIED,
        ConsentStatus.EXPIRED,
    ],
    ConsentStatus.CONSENT_GRANTED: [ConsentStatus.DISCLOSED],
    ConsentStatus.CONSENT_DENIED: [ConsentStatus.MATCHING],
    ConsentStatus.EXPIRED: [ConsentStatus.MATCHING],
    ConsentStatus.DISCLOSED: [],
}


class MatchDimensions(BaseModel):
    """Per-criterion scores for a match."""

    price: float = Field(default=0.0)
    speed: float = Field(default=0.0)
    distance: float = Field(default=0.0)
    relationship: float = Field(default=0.0)
    cost: float = Field(default=0.0)


class CriteriaWeights(BaseModel):
    """Farmer-specified matching criteria weights (0.0–1.0)."""

    price: float = Field(default=0.0)
    speed: float = Field(default=0.0)
    distance: float = Field(default=0.0)
    relationship: float = Field(default=0.0)
    cost: float = Field(default=0.0)


class ConsentAuditEntry(BaseModel):
    """Single audit trail entry for a consent state transition."""

    from_state: str = Field(..., alias="fromState")
    to_state: str = Field(..., alias="toState")
    timestamp: str
    reason: str = ""

    model_config = {"populate_by_name": True}


class MatchingRecord(BaseModel):
    """Root document for the matching-records Cosmos DB container.

    Partition key: /matchId
    """

    id: str
    match_id: str = Field(..., alias="matchId")
    farmer_id: str = Field(..., alias="farmerId")
    buyer_id: str = Field(default="", alias="buyerId")
    region_id: str = Field(default="", alias="regionId")
    variety_code: str = Field(default="", alias="varietyCode")
    variety_name: str = Field(default="", alias="varietyName")
    estimated_quantity_kg: float = Field(default=0.0, alias="estimatedQuantityKg")
    proposed_price_per_kg_vnd: float = Field(
        default=0.0, alias="proposedPricePerKgVnd"
    )
    criteria_weights: Optional[CriteriaWeights] = Field(
        default=None, alias="criteriaWeights"
    )
    match_score: float = Field(default=0.0, alias="matchScore")
    match_dimensions: Optional[MatchDimensions] = Field(
        default=None, alias="matchDimensions"
    )
    ranked_buyers: list[dict] = Field(default_factory=list, alias="rankedBuyers")
    current_buyer_index: int = Field(default=0, alias="currentBuyerIndex")
    consent_status: str = Field(
        default=ConsentStatus.CRITERIA_GATHERING.value, alias="consentStatus"
    )
    consent_audit_trail: list[ConsentAuditEntry] = Field(
        default_factory=list, alias="consentAuditTrail"
    )
    farmer_consent_status: str = Field(
        default="pending", alias="farmerConsentStatus"
    )
    farmer_consent_granted_at: Optional[str] = Field(
        default=None, alias="farmerConsentGrantedAt"
    )
    farmer_consent_scope: list[str] = Field(
        default_factory=list, alias="farmerConsentScope"
    )
    consent_granted_at: Optional[str] = Field(
        default=None, alias="consentGrantedAt"
    )
    consent_requested_at: Optional[str] = Field(
        default=None, alias="consentRequestedAt"
    )
    farmer_notified_at: Optional[str] = Field(
        default=None, alias="farmerNotifiedAt"
    )
    buyer_notified_at: Optional[str] = Field(
        default=None, alias="buyerNotifiedAt"
    )
    status: str = Field(default="active")
    created_at: Optional[str] = Field(default=None, alias="createdAt")
    last_updated: Optional[str] = Field(default=None, alias="lastUpdated")

    model_config = {"populate_by_name": True}

    def to_cosmos_dict(self) -> dict:
        """Serialize for Cosmos DB write (camelCase keys)."""
        return self.model_dump(by_alias=True, exclude_none=True)
