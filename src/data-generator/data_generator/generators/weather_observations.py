"""Generate simulated daily weather observations for all seed regions.

Produces 90+ days of data per region with scenario-driven extreme events
that trigger all 4 Climate Agent severity levels.
"""

from __future__ import annotations

import hashlib
import random
from datetime import datetime, timedelta, timezone

from data_generator.reference_data.regions import SEED_REGIONS, Region

CONTAINER_NAME = "weather-observations"
HISTORY_DAYS = 90

# Southeast Asian seasonal baselines
_BASE_TEMP_MIN = 24.0
_BASE_TEMP_MAX = 33.0
_BASE_HUMIDITY_MIN = 65.0
_BASE_HUMIDITY_MAX = 90.0
_BASE_RAINFALL_MIN = 0.0
_BASE_RAINFALL_MAX = 40.0

# Scenario-specific extreme event parameters
_SCENARIO_EXTREMES: dict[str, dict] = {
    "heat-stress": {
        "temp_spike": (36.0, 40.0),
        "humidity_drop": (45.0, 60.0),
        "rainfall_drop": (0.0, 2.0),
        "extreme_pct": 0.15,
    },
    "flood": {
        "temp_normal": (26.0, 31.0),
        "humidity_spike": (90.0, 98.0),
        "rainfall_spike": (60.0, 120.0),
        "extreme_pct": 0.12,
    },
    "drought": {
        "temp_spike": (34.0, 38.0),
        "humidity_drop": (40.0, 55.0),
        "rainfall_drop": (0.0, 0.5),
        "drought_streak_days": 16,
        "extreme_pct": 0.15,
    },
    "pest-disease": {
        "temp_range": (28.0, 34.0),
        "humidity_spike": (85.0, 98.0),
        "rainfall_moderate": (15.0, 45.0),
        "extreme_pct": 0.12,
    },
    "normal": {
        "extreme_pct": 0.05,
    },
}

# Severity thresholds (matching Climate Agent spec)
_SEVERITY_LEVELS = {
    1: "Low",       # monitoring
    2: "Moderate",  # preventive
    3: "High",      # immediate action
    4: "Critical",  # emergency
}


def _deterministic_seed(region_id: str, date_str: str) -> int:
    """Create a deterministic random seed from region + date for reproducibility."""
    h = hashlib.md5(f"{region_id}:{date_str}".encode()).hexdigest()
    return int(h[:8], 16)


def _classify_severity(temp: float, rainfall: float, humidity: float, scenario: str) -> int:
    """Assign a severity level (1-4) based on weather values and scenario."""
    if scenario == "heat-stress":
        if temp >= 39.0:
            return 4
        if temp >= 37.0:
            return 3
        if temp >= 35.5:
            return 2
        if temp >= 34.0:
            return 1
    elif scenario == "flood":
        if rainfall >= 100.0:
            return 4
        if rainfall >= 80.0:
            return 3
        if rainfall >= 60.0:
            return 2
        if rainfall >= 40.0:
            return 1
    elif scenario == "drought":
        if rainfall <= 0.1 and humidity < 45.0:
            return 4
        if rainfall <= 0.5 and humidity < 50.0:
            return 3
        if rainfall <= 2.0 and humidity < 55.0:
            return 2
        if rainfall <= 5.0 and humidity < 60.0:
            return 1
    elif scenario == "pest-disease":
        if humidity >= 95.0 and temp >= 32.0:
            return 4
        if humidity >= 92.0 and temp >= 30.0:
            return 3
        if humidity >= 88.0 and temp >= 29.0:
            return 2
        if humidity >= 85.0 and temp >= 28.0:
            return 1
    return 0  # no alert


def _generate_day(region: Region, date: datetime, rng: random.Random) -> dict:
    """Generate a single day's weather observation."""
    scenario = region.weather_scenario
    extremes = _SCENARIO_EXTREMES.get(scenario, _SCENARIO_EXTREMES["normal"])
    extreme_pct = extremes["extreme_pct"]

    is_extreme = rng.random() < extreme_pct

    if is_extreme and scenario == "heat-stress":
        temp = rng.uniform(*extremes["temp_spike"])
        humidity = rng.uniform(*extremes["humidity_drop"])
        rainfall = rng.uniform(*extremes["rainfall_drop"])
    elif is_extreme and scenario == "flood":
        temp = rng.uniform(*extremes["temp_normal"])
        humidity = rng.uniform(*extremes["humidity_spike"])
        rainfall = rng.uniform(*extremes["rainfall_spike"])
    elif is_extreme and scenario == "drought":
        temp = rng.uniform(*extremes["temp_spike"])
        humidity = rng.uniform(*extremes["humidity_drop"])
        rainfall = rng.uniform(*extremes["rainfall_drop"])
    elif is_extreme and scenario == "pest-disease":
        temp = rng.uniform(*extremes["temp_range"])
        humidity = rng.uniform(*extremes["humidity_spike"])
        rainfall = rng.uniform(*extremes["rainfall_moderate"])
    else:
        temp = rng.uniform(_BASE_TEMP_MIN, _BASE_TEMP_MAX)
        humidity = rng.uniform(_BASE_HUMIDITY_MIN, _BASE_HUMIDITY_MAX)
        rainfall = rng.uniform(_BASE_RAINFALL_MIN, _BASE_RAINFALL_MAX)
        # Heat-stress and drought non-extreme days should have low rainfall
        # to avoid false flood classification
        if scenario in ("heat-stress", "drought"):
            rainfall = rng.uniform(0.0, 5.0)

    severity = _classify_severity(temp, rainfall, humidity, scenario)
    date_str = date.strftime("%Y-%m-%d")

    return {
        "id": f"wx-{region.region_id}-{date_str}",
        "regionId": region.region_id,
        "date": date_str,
        "timestamp": date.isoformat(),
        "temperatureCelsius": round(temp, 1),
        "rainfallMm": round(rainfall, 1),
        "humidityPercent": round(humidity, 1),
        "windSpeedKmh": round(rng.uniform(2.0, 25.0), 1),
        "weatherScenario": scenario,
        "alertSeverity": severity,
        "alertSeverityLabel": _SEVERITY_LEVELS.get(severity, "None"),
        "source": "avis-data-generator",
    }


def generate() -> list[dict]:
    """Generate 90 days of weather observations for all seed regions."""
    today = datetime.now(timezone.utc).replace(hour=6, minute=0, second=0, microsecond=0)
    start_date = today - timedelta(days=HISTORY_DAYS)
    records: list[dict] = []

    for region in SEED_REGIONS:
        # For drought scenario, inject a streak of dry days
        drought_streak_start = None
        if region.weather_scenario == "drought":
            streak_days = _SCENARIO_EXTREMES["drought"]["drought_streak_days"]
            # Place the streak in the middle third of the range
            drought_streak_start = HISTORY_DAYS // 3
            drought_streak_end = drought_streak_start + streak_days

        for day_offset in range(HISTORY_DAYS):
            date = start_date + timedelta(days=day_offset)
            date_str = date.strftime("%Y-%m-%d")
            rng = random.Random(_deterministic_seed(region.region_id, date_str))

            # Force drought streak for drought-scenario regions
            if (
                region.weather_scenario == "drought"
                and drought_streak_start is not None
                and drought_streak_start <= day_offset < drought_streak_end
            ):
                temp = rng.uniform(34.0, 38.0)
                humidity = rng.uniform(40.0, 52.0)
                rainfall = rng.uniform(0.0, 0.3)
                severity = _classify_severity(temp, rainfall, humidity, "drought")
                records.append({
                    "id": f"wx-{region.region_id}-{date_str}",
                    "regionId": region.region_id,
                    "date": date_str,
                    "timestamp": date.isoformat(),
                    "temperatureCelsius": round(temp, 1),
                    "rainfallMm": round(rainfall, 1),
                    "humidityPercent": round(humidity, 1),
                    "windSpeedKmh": round(rng.uniform(2.0, 25.0), 1),
                    "weatherScenario": region.weather_scenario,
                    "alertSeverity": severity,
                    "alertSeverityLabel": _SEVERITY_LEVELS.get(severity, "None"),
                    "source": "avis-data-generator",
                })
            else:
                records.append(_generate_day(region, date, rng))

    return records
