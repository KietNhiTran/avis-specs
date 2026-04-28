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


def _get_farmer_context() -> tuple[str, str]:
    """Get farmer_id and region_id from ContextVar (code-injected by orchestrator).

    Returns (farmer_id, region_id). Falls back to empty strings if not set.
    """
    from avis_shared.context_header import agent_farmer_context
    ctx = agent_farmer_context.get()
    return ctx.farmer_id, ctx.region_id


# ---------------------------------------------------------------------------
# Tool 0: get_active_alerts (farmer conversation — check existing alerts)
# ---------------------------------------------------------------------------


@tool(approval_mode="never_require")
def get_active_alerts(
    region_id: Annotated[str, "Region identifier, e.g. 'VN-CT-codo'"] = "",
    farmer_id: Annotated[str, "Farmer identifier, e.g. 'farmer-001-minh'"] = "",
) -> str:
    """Retrieve active climate alerts for a region, optionally filtered by farmer.

    Use this tool FIRST when a farmer asks about weather or climate risks.
    The region_id and farmer_id are auto-filled from the orchestrator context
    if not provided explicitly.
    """
    # Use code-injected context as defaults (reliable, not LLM-dependent)
    ctx_farmer_id, ctx_region_id = _get_farmer_context()
    farmer_id = farmer_id or ctx_farmer_id
    region_id = region_id or ctx_region_id

    if not region_id:
        return json.dumps({"error": "region_id is required but not provided."})

    cosmos = _get_cosmos()
    alerts = cosmos.get_alerts_by_region(region_id, limit=10)

    now = datetime.now(timezone.utc)
    results = []
    for alert in alerts:
        # Check if farmer is affected (if farmer_id provided)
        affected = alert.get("affectedFarmerIds", [])
        if farmer_id and affected and farmer_id not in affected:
            continue

        # Check expiry
        expires_at = alert.get("expiresAt", "")
        is_expired = False
        if expires_at:
            try:
                exp_dt = datetime.fromisoformat(expires_at)
                is_expired = now > exp_dt
            except (ValueError, TypeError):
                pass

        results.append({
            "alertId": alert.get("id", ""),
            "severity": alert.get("severity", 0),
            "severityLabel": alert.get("severityLabel", ""),
            "hazardType": alert.get("hazardType", alert.get("alertType", "")),
            "title": alert.get("title", ""),
            "titleEn": alert.get("titleEn", ""),
            "description": alert.get("description", ""),
            "remediation": alert.get("remediation", ""),
            "sourceReferences": alert.get("sourceReferences", []),
            "triggeredAt": alert.get("triggeredAt", ""),
            "expiresAt": expires_at,
            "isExpired": is_expired,
            "status": "expired" if is_expired else alert.get("status", "active"),
            "affectedFarmerIds": affected,
        })

    return json.dumps({
        "regionId": region_id,
        "farmerId": farmer_id,
        "alertCount": len(results),
        "alerts": results,
    }, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Tool 1: query_weather_data
# ---------------------------------------------------------------------------


@tool(approval_mode="never_require")
def query_weather_data(
    region_id: Annotated[str, "Region identifier, e.g. 'VN-CT-codo'"] = "",
    days: Annotated[int, "Number of recent days to query (default 14)"] = 14,
) -> str:
    """Query recent weather observations for a region and classify climate risk severity.

    The region_id is auto-filled from the orchestrator context if not provided.
    """
    # Use code-injected context as default
    _, ctx_region_id = _get_farmer_context()
    region_id = region_id or ctx_region_id

    if not region_id:
        return json.dumps({"error": "region_id is required but not provided."})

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
# Tool 2: create_alert (scan/assess only — NOT for farmer conversations)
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

    IMPORTANT: Only use this tool during scheduled scans (/api/v1/scan) or
    assessments (/api/v1/assess). Do NOT use during farmer conversations —
    use get_active_alerts instead to retrieve existing alerts.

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
# Tool 3: send_simulated_sms (scan/assess only — NOT for farmer conversations)
# ---------------------------------------------------------------------------


@tool(approval_mode="never_require")
def send_simulated_sms(
    farmer_id: Annotated[str, "Farmer identifier to send SMS to"],
    message: Annotated[str, "SMS message content in the farmer's local language"],
    severity: Annotated[int, "Alert severity level 1-4"],
) -> str:
    """Simulate sending an SMS notification to a farmer for high-severity alerts.

    IMPORTANT: Only use this tool during scheduled scans (/api/v1/scan) or
    assessments (/api/v1/assess). Do NOT use during farmer conversations.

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
