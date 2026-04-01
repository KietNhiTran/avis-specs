"""Weather data retrieval from Cosmos DB (simulated data)."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app.clients.cosmos_client import query_items, read_item
from app.config import get_settings
from app.models import WeatherForecast, WeatherObservation

logger = logging.getLogger(__name__)

_ALERT_CONTAINER = "alert-records"


def get_farmer_region(farmer_id: str) -> str | None:
    """Look up the farmer's region from their profile."""
    settings = get_settings()
    profile = read_item(settings.cosmos_farmer_container, farmer_id, farmer_id)
    if profile and "farm" in profile:
        return profile["farm"].get("regionId")
    logger.warning("No region found for farmer_id=%s", farmer_id)
    return None


def get_weather_observations(region_id: str, days_back: int = 7) -> list[WeatherObservation]:
    """Retrieve recent weather observations for a region from Cosmos DB.

    Weather data is stored in the alert-records container with a type discriminator,
    or may be embedded in farmer-profiles as regional data. For the prototype,
    we query alert-records for weather-observation type documents.
    """
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days_back)).isoformat()

    query = (
        "SELECT * FROM c WHERE c.type = 'weather-observation' "
        "AND c.regionId = @regionId "
        "AND c.timestamp >= @cutoff "
        "ORDER BY c.timestamp DESC"
    )
    parameters = [
        {"name": "@regionId", "value": region_id},
        {"name": "@cutoff", "value": cutoff},
    ]

    results = query_items(_ALERT_CONTAINER, query, parameters, partition_key=region_id)

    observations = []
    for doc in results:
        try:
            observations.append(WeatherObservation(
                timestamp=datetime.fromisoformat(doc["timestamp"]),
                temperature_celsius=doc.get("temperature_celsius", 0.0),
                humidity_percent=doc.get("humidity_percent", 0.0),
                rainfall_mm=doc.get("rainfall_mm", 0.0),
                wind_speed_kmh=doc.get("wind_speed_kmh", 0.0),
                region_id=region_id,
            ))
        except (KeyError, ValueError) as e:
            logger.warning("Skipping malformed weather observation: %s", e)

    logger.info("Retrieved %d weather observations for region=%s", len(observations), region_id)
    return observations


def get_weather_forecast(region_id: str, forecast_days: int = 7) -> list[WeatherForecast]:
    """Retrieve weather forecast data for a region from Cosmos DB."""
    query = (
        "SELECT * FROM c WHERE c.type = 'weather-forecast' "
        "AND c.regionId = @regionId "
        "ORDER BY c.forecast_date ASC"
    )
    parameters = [{"name": "@regionId", "value": region_id}]

    results = query_items(_ALERT_CONTAINER, query, parameters, partition_key=region_id)

    forecasts = []
    for doc in results[:forecast_days]:
        try:
            forecasts.append(WeatherForecast(
                region_id=region_id,
                forecast_date=doc.get("forecast_date", ""),
                temperature_high=doc.get("temperature_high", 0.0),
                temperature_low=doc.get("temperature_low", 0.0),
                rainfall_probability=doc.get("rainfall_probability", 0.0),
                expected_rainfall_mm=doc.get("expected_rainfall_mm", 0.0),
                wind_speed_max_kmh=doc.get("wind_speed_max_kmh", 0.0),
                condition=doc.get("condition", "unknown"),
            ))
        except (KeyError, ValueError) as e:
            logger.warning("Skipping malformed forecast: %s", e)

    logger.info("Retrieved %d forecast entries for region=%s", len(forecasts), region_id)
    return forecasts