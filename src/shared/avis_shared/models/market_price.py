"""Market price Cosmos DB document model."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class MarketPrice(BaseModel):
    """Root document for the market-prices Cosmos DB container.

    Partition key: /regionId
    """

    id: str
    region_id: str = Field(..., alias="regionId")
    variety_code: str = Field(..., alias="varietyCode")
    variety_name: str = Field(default="", alias="varietyName")
    date: str
    timestamp: Optional[str] = None
    price_per_kg_vnd: float = Field(..., alias="pricePerKgVnd")
    currency: str = Field(default="VND")
    unit: str = Field(default="kg")
    source: str = Field(default="")

    model_config = {"populate_by_name": True}
