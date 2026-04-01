"""Buyer profile data models."""

from pydantic import BaseModel, Field
from typing import Optional


class GeoLocation(BaseModel):
    """GeoJSON point representation."""

    type: str = "Point"
    coordinates: list[float] = Field(
        ..., description="[longitude, latitude]", min_length=2, max_length=2
    )


class PricingSchedule(BaseModel):
    """Buyer pricing information for a crop type."""

    crop_type: str
    variety: str = ""
    price_per_kg: float
    currency: str = "VND"
    quality_grade: str = "standard"


class PaymentTerms(BaseModel):
    """Buyer payment terms."""

    days_to_payment: int
    method: str = "bank_transfer"
    advance_percentage: float = 0.0


class BuyerProfile(BaseModel):
    """Buyer profile stored in Cosmos DB."""

    id: str = Field(..., alias="id")
    buyer_id: str = Field(..., alias="buyerId")
    business_name: str = Field(..., alias="businessName")
    contact_name: str = Field(..., alias="contactName")
    phone: str = ""
    email: str = ""
    region_id: str = Field("", alias="regionId")
    collection_point: Optional[GeoLocation] = Field(None, alias="collectionPoint")
    crop_preferences: list[str] = Field(default_factory=list, alias="cropPreferences")
    pricing: list[PricingSchedule] = Field(default_factory=list)
    payment_terms: Optional[PaymentTerms] = Field(None, alias="paymentTerms")
    capacity_kg_per_month: float = Field(0.0, alias="capacityKgPerMonth")
    reliability_score: float = Field(0.8, alias="reliabilityScore")
    is_active: bool = Field(True, alias="isActive")
    consent_status: str = Field("pending", alias="consentStatus")

    model_config = {"populate_by_name": True}