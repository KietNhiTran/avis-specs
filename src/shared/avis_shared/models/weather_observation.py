"""Weather observation Cosmos DB document model."""
from __future__ import annotations

from pydantic import BaseModel, Field


class WeatherObservation(BaseModel):
    """Weather observation document from the weather-observations container.

    Partition key: /regionId
    """

    id: str
    region_id: str = Field(..., alias="regionId")
    date: str
    timestamp: str
    temperature_celsius: float = Field(..., alias="temperatureCelsius")
    rainfall_mm: float = Field(..., alias="rainfallMm")
    humidity_percent: float = Field(..., alias="humidityPercent")
    wind_speed_kmh: float = Field(default=0.0, alias="windSpeedKmh")
    weather_scenario: str = Field(default="", alias="weatherScenario")
    alert_severity: int = Field(default=0, alias="alertSeverity")
    source: str = ""

    model_config = {"populate_by_name": True}
