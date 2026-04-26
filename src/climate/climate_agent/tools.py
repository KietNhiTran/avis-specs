"""Agent Framework @tool functions for the Climate Agent.

All LLM-callable tools use the @tool decorator.  The docstring becomes the
tool schema visible to the model.  Type hints auto-generate JSON schemas.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Annotated

from agent_framework import tool

from climate_agent.models import (
    AlertRecord,
    HazardType,
    SEVERITY_LABELS,
    WeatherObservation,
)
from climate_agent.services.cosmos_service import CosmosService
from climate_agent.services.severity_engine import (
    WeatherSummary,
    classify_severity,
)

logger = logging.getLogger(__name__)

# Module-level service singleton — initialised on first import by app startup
_cosmos: CosmosService | None = None


def init_tools(cosmos: CosmosService) -> None:
    """Wire the shared CosmosService instance into tool functions."""
    global _cosmos  # noqa: PLW0603
    _cosmos = cosmos


def _get_cosmos() -> CosmosService:
    if _cosmos is None:
        raise RuntimeError("Tools not initialised — call init_tools() first")
    return _cosmos


# ---------------------------------------------------------------------------
# Tool 1: query_weather_data
# ---------------------------------------------------------------------------


@tool(approval_mode="never_require")
def query_weather_data(
    region_id: Annotated[str, "Region identifier, e.g. 'mekong-delta-01'"],
    days: Annotated[int, "Number of recent days to query (default 14)"] = 14,
) -> str:
    """Query recent weather observations for a region and classify climate risk severity.

    Returns a JSON object with weather summary statistics (avg/max/min temperature,
    total rainfall, humidity, dry streak days) and the severity classification
    result (severity 1-4, hazard type, title, description).
    """
    cosmos = _get_cosmos()
    raw = cosmos.get_weather_observations(region_id, days=days)

    if not raw:
        return json.dumps({
            "regionId": region_id,
            "observationDays": 0,
            "severity": 0,
            "severityLabel": "None",
            "message": "No weather observations found for this region.",
        })

    observations = [WeatherObservation(**doc) for doc in raw]

    temps = [o.temperature_celsius for o in observations]
    rainfalls = [o.rainfall_mm for o in observations]
    humidities = [o.humidity_percent for o in observations]

    # Calculate dry streak (consecutive days < 1mm rainfall, most recent first)
    dry_streak = 0
    for o in observations:
        if o.rainfall_mm < 1.0:
            dry_streak += 1
        else:
            break

    summary = WeatherSummary(
        avg_temp=sum(temps) / len(temps),
        max_temp=max(temps),
        min_temp=min(temps),
        total_rainfall_mm=sum(rainfalls),
        avg_humidity=sum(humidities) / len(humidities),
        max_humidity=max(humidities),
        dry_streak_days=dry_streak,
        observation_days=len(observations),
    )

    result = classify_severity(summary)

    return json.dumps({
        "regionId": region_id,
        "observationDays": summary.observation_days,
        "weather": {
            "avgTemp": round(summary.avg_temp, 1),
            "maxTemp": round(summary.max_temp, 1),
            "minTemp": round(summary.min_temp, 1),
            "totalRainfallMm": round(summary.total_rainfall_mm, 1),
            "avgHumidity": round(summary.avg_humidity, 1),
            "maxHumidity": round(summary.max_humidity, 1),
            "dryStreakDays": summary.dry_streak_days,
        },
        "severity": result.severity,
        "severityLabel": result.severity_label,
        "hazardType": result.hazard_type,
        "title": result.title,
        "description": result.description,
    })


# ---------------------------------------------------------------------------
# Tool 2: create_alert
# ---------------------------------------------------------------------------


@tool(approval_mode="never_require")
def create_alert(
    region_id: Annotated[str, "Region identifier"],
    farmer_id: Annotated[str, "Farmer identifier"],
    severity: Annotated[int, "Severity level 1-4"],
    hazard_type: Annotated[str, "Hazard type, e.g. 'temperature-heat', 'drought', 'flood', 'pest-disease'"],
    title: Annotated[str, "Alert title in the farmer's local language"],
    description: Annotated[str, "Alert description in the farmer's local language"],
    remediation: Annotated[str, "Remediation guidance in the farmer's local language with source references"],
    source_references: Annotated[str, "JSON array of source document titles used for remediation"],
) -> str:
    """Create a climate risk alert record in the database.

    Sets opsReviewFlag=true for severity 3+ and humanReviewRequired=true for
    severity 4 (Critical).  Returns the created alert record as JSON.
    """
    cosmos = _get_cosmos()
    now = datetime.now(timezone.utc).isoformat()

    # Parse source_references from JSON string
    try:
        refs = json.loads(source_references) if source_references else []
    except (json.JSONDecodeError, TypeError):
        refs = [source_references] if source_references else []

    alert = AlertRecord(
        regionId=region_id,
        farmerId=farmer_id,
        severity=severity,
        severityLabel=SEVERITY_LABELS.get(severity, "Unknown"),
        hazardType=hazard_type,
        title=title,
        description=description,
        remediation=remediation,
        sourceReferences=refs,
        humanReviewRequired=severity >= 4,
        opsReviewFlag=severity >= 3,
        triggeredAt=now,
        createdAt=now,
    )

    # Generate SMS payload for severity 3+
    sms_payload = None
    if severity >= 3:
        sms_payload = (
            f"[AVIS ALERT - {SEVERITY_LABELS.get(severity, '')}] "
            f"{title}. {description[:100]}..."
        )
        alert.sms_payload = sms_payload
        logger.warning("SMS payload generated for alert %s: %s", alert.id, sms_payload[:80])

    cosmos.create_alert(alert)

    return json.dumps({
        "alertId": alert.id,
        "regionId": region_id,
        "farmerId": farmer_id,
        "severity": severity,
        "severityLabel": SEVERITY_LABELS.get(severity, "Unknown"),
        "hazardType": hazard_type,
        "humanReviewRequired": alert.human_review_required,
        "opsReviewFlag": alert.ops_review_flag,
        "smsPayload": sms_payload,
        "createdAt": now,
    })


# ---------------------------------------------------------------------------
# Tool 3: send_simulated_sms
# ---------------------------------------------------------------------------


@tool(approval_mode="never_require")
def send_simulated_sms(
    farmer_id: Annotated[str, "Farmer identifier to send SMS to"],
    message: Annotated[str, "SMS message content in the farmer's local language"],
    severity: Annotated[int, "Alert severity level 1-4"],
) -> str:
    """Simulate sending an SMS notification to a farmer for high-severity alerts.

    This logs the SMS payload but does NOT actually send an SMS.
    Returns the simulated SMS payload as JSON.
    """
    now = datetime.now(timezone.utc).isoformat()

    sms_record = {
        "farmerId": farmer_id,
        "severity": severity,
        "severityLabel": SEVERITY_LABELS.get(severity, "Unknown"),
        "message": message[:160],  # SMS character limit
        "channel": "sms-simulated",
        "status": "logged",
        "sentAt": now,
    }

    logger.warning(
        "SIMULATED SMS to %s [severity=%d]: %s",
        farmer_id,
        severity,
        message[:80],
    )

    return json.dumps(sms_record)
