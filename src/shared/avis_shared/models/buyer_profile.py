"""Buyer profile Cosmos DB document model."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from avis_shared.models.farmer_profile import GeoPoint


class MatchingPreferences(BaseModel):
    """Buyer-side matching criteria weights (0.0–1.0)."""

    price: float = Field(default=0.5)
    speed: float = Field(default=0.5)
    distance: float = Field(default=0.5)
    relationship: float = Field(default=0.5)
    cost: float = Field(default=0.5)


class ConsentDefaults(BaseModel):
    """Buyer-side consent defaults."""

    willing_to_share_contact: bool = Field(
        default=True, alias="willingToShareContact"
    )
    response_window_hours: int = Field(default=24, alias="responseWindowHours")

    model_config = {"populate_by_name": True}


class BuyerProfile(BaseModel):
    """Root document for the buyer-profiles Cosmos DB container.

    Partition key: /buyerId
    """

    id: str
    buyer_id: str = Field(..., alias="buyerId")
    region_id: str = Field(..., alias="regionId")
    name: str
    name_en: str = Field(default="", alias="nameEn")
    buyer_type: str = Field(..., alias="buyerType")
    contact_phone: str = Field(default="", alias="contactPhone")
    contact_email: str = Field(default="", alias="contactEmail")
    location: Optional[GeoPoint] = Field(default=None)
    operating_regions: list[str] = Field(
        default_factory=list, alias="operatingRegions"
    )
    preferred_varieties: list[str] = Field(
        default_factory=list, alias="preferredVarieties"
    )
    capacity_tons_per_month: float = Field(
        default=0.0, alias="capacityTonsPerMonth"
    )
    matching_preferences: Optional[MatchingPreferences] = Field(
        default=None, alias="matchingPreferences"
    )
    consent_defaults: Optional[ConsentDefaults] = Field(
        default=None, alias="consentDefaults"
    )
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")
    last_updated: Optional[datetime] = Field(default=None, alias="lastUpdated")

    model_config = {"populate_by_name": True}
