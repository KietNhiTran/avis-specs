"""Unit tests for the deterministic severity classification engine."""
from __future__ import annotations

import pytest

from climate_agent.models import HazardType, Severity
from climate_agent.services.severity_engine import (
    WeatherSummary,
    classify_severity,
)


class TestClassifySeverity:
    """Tests for classify_severity()."""

    def test_normal_weather_returns_no_alert(self, normal_weather):
        result = classify_severity(normal_weather)
        assert result.severity == 0
        assert result.hazard_type == "none"

    def test_heat_critical(self, heat_critical_weather):
        result = classify_severity(heat_critical_weather)
        assert result.severity == Severity.CRITICAL
        assert result.hazard_type == HazardType.TEMPERATURE_HEAT
        assert "40" in result.description  # max_temp in description

    def test_cold_high(self, cold_high_weather):
        result = classify_severity(cold_high_weather)
        assert result.severity == Severity.HIGH
        assert result.hazard_type == HazardType.TEMPERATURE_COLD

    def test_drought_moderate(self, drought_moderate_weather):
        result = classify_severity(drought_moderate_weather)
        assert result.severity == Severity.MODERATE
        assert result.hazard_type == HazardType.DROUGHT

    def test_drought_low_humidity_bumps_severity(self, drought_low_humidity_weather):
        """Drought severity should increase by 1 when avg_humidity < 55%."""
        result = classify_severity(drought_low_humidity_weather)
        # Base: 11 dry days → LOW (1), bump +1 → MODERATE (2)
        assert result.severity == Severity.MODERATE
        assert result.hazard_type == HazardType.DROUGHT

    def test_flood_high(self, flood_high_weather):
        result = classify_severity(flood_high_weather)
        assert result.severity == Severity.HIGH
        assert result.hazard_type == HazardType.FLOOD

    def test_pest_moderate(self, pest_moderate_weather):
        result = classify_severity(pest_moderate_weather)
        assert result.severity >= Severity.MODERATE
        assert result.hazard_type == HazardType.PEST_DISEASE

    def test_highest_severity_wins(self):
        """When multiple hazards fire, the most severe should be returned."""
        summary = WeatherSummary(
            avg_temp=30.0,
            max_temp=40.0,       # Critical heat
            min_temp=11.0,       # High cold
            total_rainfall_mm=160.0,  # High flood
            avg_humidity=75.0,
            max_humidity=80.0,
            dry_streak_days=0,
            observation_days=14,
        )
        result = classify_severity(summary)
        assert result.severity == Severity.CRITICAL

    def test_severity_label_matches_enum(self):
        summary = WeatherSummary(
            avg_temp=32.0,
            max_temp=35.2,
            min_temp=28.0,
            total_rainfall_mm=30.0,
            avg_humidity=70.0,
            max_humidity=75.0,
            dry_streak_days=0,
            observation_days=14,
        )
        result = classify_severity(summary)
        assert result.severity == Severity.LOW
        assert result.severity_label == "Low"

    def test_heat_low_threshold_boundary(self):
        """Exactly at the LOW heat threshold (35.0°C)."""
        summary = WeatherSummary(
            avg_temp=32.0,
            max_temp=35.0,
            min_temp=28.0,
            total_rainfall_mm=30.0,
            avg_humidity=70.0,
            max_humidity=75.0,
            dry_streak_days=0,
            observation_days=14,
        )
        result = classify_severity(summary)
        assert result.severity == Severity.LOW
        assert result.hazard_type == HazardType.TEMPERATURE_HEAT

    def test_below_all_thresholds(self):
        """Just below every threshold — no alert."""
        summary = WeatherSummary(
            avg_temp=28.0,
            max_temp=34.9,
            min_temp=15.1,
            total_rainfall_mm=69.0,
            avg_humidity=70.0,
            max_humidity=84.0,
            dry_streak_days=9,
            observation_days=14,
        )
        result = classify_severity(summary)
        assert result.severity == 0


class TestSeverityResultFields:
    """Verify result dataclass fields are populated."""

    def test_result_has_descriptive_title(self, heat_critical_weather):
        result = classify_severity(heat_critical_weather)
        # Title should contain hazard description and severity level
        assert "High temperature" in result.title or "Critical" in result.title

    def test_result_description_has_numeric_data(self, flood_high_weather):
        result = classify_severity(flood_high_weather)
        assert "160" in result.description  # total_rainfall_mm
