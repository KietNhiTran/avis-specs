"""Shared test fixtures for the Climate Agent test suite."""
from __future__ import annotations

import pytest

from climate_agent.services.severity_engine import WeatherSummary


@pytest.fixture
def normal_weather() -> WeatherSummary:
    """Weather within safe parameters — no alert expected."""
    return WeatherSummary(
        avg_temp=30.0,
        max_temp=33.0,
        min_temp=25.0,
        total_rainfall_mm=50.0,
        avg_humidity=75.0,
        max_humidity=80.0,
        dry_streak_days=3,
        observation_days=14,
    )


@pytest.fixture
def heat_critical_weather() -> WeatherSummary:
    return WeatherSummary(
        avg_temp=37.0,
        max_temp=40.0,
        min_temp=30.0,
        total_rainfall_mm=10.0,
        avg_humidity=60.0,
        max_humidity=70.0,
        dry_streak_days=5,
        observation_days=14,
    )


@pytest.fixture
def cold_high_weather() -> WeatherSummary:
    return WeatherSummary(
        avg_temp=14.0,
        max_temp=18.0,
        min_temp=11.5,
        total_rainfall_mm=30.0,
        avg_humidity=80.0,
        max_humidity=85.0,
        dry_streak_days=0,
        observation_days=14,
    )


@pytest.fixture
def drought_moderate_weather() -> WeatherSummary:
    return WeatherSummary(
        avg_temp=32.0,
        max_temp=34.0,
        min_temp=27.0,
        total_rainfall_mm=5.0,
        avg_humidity=60.0,
        max_humidity=65.0,
        dry_streak_days=15,
        observation_days=14,
    )


@pytest.fixture
def drought_low_humidity_weather() -> WeatherSummary:
    """Drought with humidity < 55% — severity should be bumped."""
    return WeatherSummary(
        avg_temp=33.0,
        max_temp=34.0,
        min_temp=28.0,
        total_rainfall_mm=2.0,
        avg_humidity=48.0,
        max_humidity=52.0,
        dry_streak_days=11,
        observation_days=14,
    )


@pytest.fixture
def flood_high_weather() -> WeatherSummary:
    return WeatherSummary(
        avg_temp=28.0,
        max_temp=30.0,
        min_temp=25.0,
        total_rainfall_mm=160.0,
        avg_humidity=90.0,
        max_humidity=95.0,
        dry_streak_days=0,
        observation_days=14,
    )


@pytest.fixture
def pest_moderate_weather() -> WeatherSummary:
    return WeatherSummary(
        avg_temp=29.5,
        max_temp=32.0,
        min_temp=27.0,
        total_rainfall_mm=40.0,
        avg_humidity=85.0,
        max_humidity=90.0,
        dry_streak_days=0,
        observation_days=14,
    )
