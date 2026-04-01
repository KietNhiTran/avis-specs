"""Farmer profile data models (read-only from this agent's perspective)."""

from pydantic import BaseModel, Field
from typing import Optional


class FarmLocation(BaseModel):
    """Farm location as GeoJSON."""

    type: str = "Point"
    coordinates: list[float] = Field(
        ..., description="[longitude, latitude]", min_length=2, max_length=2
    )


class FarmerProfile(BaseModel):
    """Farmer profile from Cosmos DB (subset relevant to matching)."""

    id: str = Field(..., alias="id")
    farmer_id: str = Field(..., alias="farmerId")
    name: str = ""
    region_id: str = Field("", alias="regionId")
    farm_location: Optional[FarmLocation] = Field(None, alias="farmLocation")
    crop_type: str = Field("rice", alias="cropType")
    variety: str = ""
    farm_area_hectares: float = Field(0.0, alias="farmAreaHectares")

    model_config = {"populate_by_name": True}