"""Deterministic 4-level severity classification engine.

Classifies weather conditions into severity levels based on configurable
thresholds for agricultural crops.  No LLM dependency — pure
Python logic.
"""
from __future__ import annotations

from dataclasses import dataclass

from climate_agent.models import HazardType, Severity, SEVERITY_LABELS


# ---------------------------------------------------------------------------
# Thresholds (matching issue spec)
# ---------------------------------------------------------------------------

# Temperature extremes
HEAT_CRITICAL = 39.0    # °C
HEAT_HIGH = 37.0
HEAT_MODERATE = 35.5
HEAT_LOW = 35.0
COLD_CRITICAL = 10.0
COLD_HIGH = 12.0
COLD_MODERATE = 13.5
COLD_LOW = 15.0

# Drought — consecutive dry days + humidity
DROUGHT_CRITICAL_DAYS = 21
DROUGHT_HIGH_DAYS = 18
DROUGHT_MODERATE_DAYS = 14
DROUGHT_LOW_DAYS = 10
DROUGHT_HUMIDITY_THRESHOLD = 55.0   # % below which drought worsens

# Flood — cumulative rainfall
FLOOD_CRITICAL_MM = 200.0   # 14-day cumulative
FLOOD_HIGH_MM = 150.0
FLOOD_MODERATE_MM = 100.0
FLOOD_LOW_MM = 70.0

# Pest/disease — humidity + temperature combo
PEST_HUMIDITY_CRITICAL = 95.0
PEST_HUMIDITY_HIGH = 92.0
PEST_HUMIDITY_MODERATE = 88.0
PEST_HUMIDITY_LOW = 85.0
PEST_TEMP_CRITICAL = 32.0
PEST_TEMP_HIGH = 30.0
PEST_TEMP_MODERATE = 29.0
PEST_TEMP_LOW = 28.0


@dataclass(frozen=True, slots=True)
class SeverityResult:
    """Output of the severity classification engine."""

    severity: int
    severity_label: str
    hazard_type: str
    title: str
    description: str


@dataclass(frozen=True, slots=True)
class WeatherSummary:
    """Aggregated weather statistics for classification."""

    avg_temp: float
    max_temp: float
    min_temp: float
    total_rainfall_mm: float
    avg_humidity: float
    max_humidity: float
    dry_streak_days: int   # consecutive days with rainfall < 1mm
    observation_days: int


def classify_severity(summary: WeatherSummary) -> SeverityResult:
    """Evaluate weather summary and return the highest-severity hazard found.

    Checks all four hazard categories and returns the most severe one.
    If no hazard is detected, returns severity 0 (no alert).
    """
    results: list[SeverityResult] = []

    # 1. Temperature — Heat
    heat = _classify_heat(summary.max_temp)
    if heat:
        results.append(heat)

    # 2. Temperature — Cold
    cold = _classify_cold(summary.min_temp)
    if cold:
        results.append(cold)

    # 3. Drought
    drought = _classify_drought(summary.dry_streak_days, summary.avg_humidity)
    if drought:
        results.append(drought)

    # 4. Flood
    flood = _classify_flood(summary.total_rainfall_mm)
    if flood:
        results.append(flood)

    # 5. Pest/disease
    pest = _classify_pest(summary.max_humidity, summary.avg_temp)
    if pest:
        results.append(pest)

    if not results:
        return SeverityResult(
            severity=0,
            severity_label="None",
            hazard_type="none",
            title="No climate risk detected",
            description="Weather conditions are within normal parameters for crop cultivation.",
        )

    # Return highest severity
    return max(results, key=lambda r: r.severity)


def _classify_heat(max_temp: float) -> SeverityResult | None:
    if max_temp >= HEAT_CRITICAL:
        sev = Severity.CRITICAL
    elif max_temp >= HEAT_HIGH:
        sev = Severity.HIGH
    elif max_temp >= HEAT_MODERATE:
        sev = Severity.MODERATE
    elif max_temp >= HEAT_LOW:
        sev = Severity.LOW
    else:
        return None

    return SeverityResult(
        severity=sev,
        severity_label=SEVERITY_LABELS[sev],
        hazard_type=HazardType.TEMPERATURE_HEAT,
        title=f"High temperature — {SEVERITY_LABELS[sev]}",
        description=(
            f"Maximum temperature reached {max_temp}°C, "
            f"exceeding safe thresholds for crops. {'Urgent action required' if sev >= 3 else 'Preventive measures recommended'}."
        ),
    )


def _classify_cold(min_temp: float) -> SeverityResult | None:
    if min_temp <= COLD_CRITICAL:
        sev = Severity.CRITICAL
    elif min_temp <= COLD_HIGH:
        sev = Severity.HIGH
    elif min_temp <= COLD_MODERATE:
        sev = Severity.MODERATE
    elif min_temp <= COLD_LOW:
        sev = Severity.LOW
    else:
        return None

    return SeverityResult(
        severity=sev,
        severity_label=SEVERITY_LABELS[sev],
        hazard_type=HazardType.TEMPERATURE_COLD,
        title=f"Low temperature — {SEVERITY_LABELS[sev]}",
        description=(
            f"Minimum temperature reached {min_temp}°C, posing risk to crop growth."
        ),
    )


def _classify_drought(dry_streak_days: int, avg_humidity: float) -> SeverityResult | None:
    if dry_streak_days >= DROUGHT_CRITICAL_DAYS:
        sev = Severity.CRITICAL
    elif dry_streak_days >= DROUGHT_HIGH_DAYS:
        sev = Severity.HIGH
    elif dry_streak_days >= DROUGHT_MODERATE_DAYS:
        sev = Severity.MODERATE
    elif dry_streak_days >= DROUGHT_LOW_DAYS:
        sev = Severity.LOW
    else:
        return None

    # Humidity below threshold bumps severity up by 1 (capped at 4)
    if avg_humidity < DROUGHT_HUMIDITY_THRESHOLD and sev < Severity.CRITICAL:
        sev = min(sev + 1, Severity.CRITICAL)

    return SeverityResult(
        severity=sev,
        severity_label=SEVERITY_LABELS[sev],
        hazard_type=HazardType.DROUGHT,
        title=f"Drought risk — {SEVERITY_LABELS[sev]}",
        description=(
            f"No significant rainfall for {dry_streak_days} consecutive days. "
            f"Average humidity {avg_humidity:.0f}%."
        ),
    )


def _classify_flood(total_rainfall_mm: float) -> SeverityResult | None:
    if total_rainfall_mm >= FLOOD_CRITICAL_MM:
        sev = Severity.CRITICAL
    elif total_rainfall_mm >= FLOOD_HIGH_MM:
        sev = Severity.HIGH
    elif total_rainfall_mm >= FLOOD_MODERATE_MM:
        sev = Severity.MODERATE
    elif total_rainfall_mm >= FLOOD_LOW_MM:
        sev = Severity.LOW
    else:
        return None

    return SeverityResult(
        severity=sev,
        severity_label=SEVERITY_LABELS[sev],
        hazard_type=HazardType.FLOOD,
        title=f"Flood risk — {SEVERITY_LABELS[sev]}",
        description=(
            f"Cumulative 14-day rainfall reached {total_rainfall_mm:.0f}mm, "
            f"exceeding warning threshold."
        ),
    )


def _classify_pest(max_humidity: float, avg_temp: float) -> SeverityResult | None:
    if max_humidity >= PEST_HUMIDITY_CRITICAL and avg_temp >= PEST_TEMP_CRITICAL:
        sev = Severity.CRITICAL
    elif max_humidity >= PEST_HUMIDITY_HIGH and avg_temp >= PEST_TEMP_HIGH:
        sev = Severity.HIGH
    elif max_humidity >= PEST_HUMIDITY_MODERATE and avg_temp >= PEST_TEMP_MODERATE:
        sev = Severity.MODERATE
    elif max_humidity >= PEST_HUMIDITY_LOW and avg_temp >= PEST_TEMP_LOW:
        sev = Severity.LOW
    else:
        return None

    return SeverityResult(
        severity=sev,
        severity_label=SEVERITY_LABELS[sev],
        hazard_type=HazardType.PEST_DISEASE,
        title=f"Pest/disease risk — {SEVERITY_LABELS[sev]}",
        description=(
            f"Humidity {max_humidity:.0f}% combined with average temperature {avg_temp:.1f}°C "
            f"creates favourable conditions for pest and disease outbreaks."
        ),
    )
