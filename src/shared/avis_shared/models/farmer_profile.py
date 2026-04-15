from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class GeoPoint(BaseModel):
    """GeoJSON Point geometry."""

    type: str = Field(default="Point", alias="type")
    coordinates: list[float] = Field(
        ...,
        alias="coordinates",
        description="[longitude, latitude] in WGS84",
        min_length=2,
        max_length=2,
    )


class PersonalVerification(BaseModel):
    """Challenge fields used for conversational personal-info authentication."""

    birthday: str = Field(..., alias="birthday", description="YYYY-MM-DD")
    village: str = Field(..., alias="village")
    national_id: Optional[str] = Field(default=None, alias="nationalId")
    phone_number: Optional[str] = Field(default=None, alias="phoneNumber")


class SeasonalField(BaseModel):
    """A field + season + crop combination (the core agronomic construct)."""

    seasonal_field_id: str = Field(..., alias="seasonalFieldId")
    season: str = Field(..., alias="season")
    year: int = Field(..., alias="year")
    crop: str = Field(default="rice", alias="crop")
    variety: str = Field(..., alias="variety")
    planting_date: Optional[datetime] = Field(default=None, alias="plantingDate")
    expected_harvest_date: Optional[datetime] = Field(
        default=None, alias="expectedHarvestDate"
    )
    area_hectares: float = Field(..., alias="areaHectares")
    status_phase: Optional[str] = Field(default=None, alias="statusPhase")


class FarmField(BaseModel):
    """A physical plot of land with its current seasonal planting."""

    field_id: str = Field(..., alias="fieldId")
    geometry: Optional[GeoPoint] = Field(default=None, alias="geometry")
    current_seasonal_field: Optional[SeasonalField] = Field(
        default=None, alias="currentSeasonalField"
    )


class Farm(BaseModel):
    """Logical grouping of fields owned by a farmer."""

    farm_id: str = Field(..., alias="farmId")
    location_description: str = Field(..., alias="locationDescription")
    total_area_hectares: float = Field(..., alias="totalAreaHectares")
    fields: list[FarmField] = Field(default_factory=list, alias="fields")


class ConsentSettings(BaseModel):
    """Farmer consent for data sharing and recommendations."""

    allow_market_recommendations: bool = Field(
        default=False, alias="allowMarketRecommendations"
    )
    allow_data_sharing_with_buyers: bool = Field(
        default=False, alias="allowDataSharingWithBuyers"
    )
    consent_given_date: Optional[datetime] = Field(
        default=None, alias="consentGivenDate"
    )


class FarmerProfile(BaseModel):
    """Root document for the farmer-profiles Cosmos DB container.

    Partition key: /farmerId
    """

    id: str = Field(..., alias="id")
    farmer_id: str = Field(..., alias="farmerId")
    name: str = Field(..., alias="name")
    personal_verification: PersonalVerification = Field(
        ..., alias="personalVerification"
    )
    location: Optional[GeoPoint] = Field(default=None, alias="location")
    phone: Optional[str] = Field(default=None, alias="phone")
    language: str = Field(default="vi-VN", alias="language")
    cooperative_name: Optional[str] = Field(default=None, alias="cooperativeName")
    farms: list[Farm] = Field(default_factory=list, alias="farms")
    consent_settings: Optional[ConsentSettings] = Field(
        default=None, alias="consentSettings"
    )
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")
    last_updated: Optional[datetime] = Field(default=None, alias="lastUpdated")

    model_config = {"populate_by_name": True}
