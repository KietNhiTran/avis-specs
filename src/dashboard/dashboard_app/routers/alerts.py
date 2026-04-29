"""Climate Alerts panel endpoints (#66)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from dashboard_app.auth import validate_token
from dashboard_app.models import AlertReviewRequest, AlertsResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/dashboard/alerts", tags=["alerts"])


def _get_cosmos():
    from dashboard_app.app import _cosmos
    return _cosmos


@router.get("", response_model=AlertsResponse)
async def get_alerts(
    region_id: str | None = Query(None, alias="regionId"),
    severity: int | None = Query(None, ge=1, le=4),
    _claims: dict[str, Any] = Depends(validate_token),
):
    """List climate alerts with optional region and severity filters."""
    cosmos = _get_cosmos()
    if cosmos is None:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    try:
        alerts = cosmos.get_alerts(region_id=region_id, severity=severity)
        unreviewed_critical = sum(
            1 for a in alerts
            if a.get("severity") == 4 and not a.get("reviewAction")
        )
        return AlertsResponse(
            alerts=alerts,
            count=len(alerts),
            unreviewedCriticalCount=unreviewed_critical,
        )
    except Exception:
        logger.exception("Failed to query alerts")
        raise HTTPException(status_code=500, detail="Failed to query alerts")


@router.post("/{alert_id}/review")
async def review_alert(
    alert_id: str,
    body: AlertReviewRequest,
    region_id: str = Query(..., alias="regionId"),
    claims: dict[str, Any] = Depends(validate_token),
):
    """Record a human-in-the-loop review decision on a climate alert."""
    cosmos = _get_cosmos()
    if cosmos is None:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    reviewed_by = claims.get("name") or claims.get("sub", "unknown")
    review_timestamp = datetime.now(timezone.utc).isoformat()

    try:
        cosmos.review_alert(
            alert_id=alert_id,
            region_id=region_id,
            reviewed_by=reviewed_by,
            review_action=body.action.value,
            review_timestamp=review_timestamp,
        )
        return {
            "status": "ok",
            "alertId": alert_id,
            "reviewAction": body.action.value,
            "reviewedBy": reviewed_by,
            "reviewTimestamp": review_timestamp,
        }
    except Exception:
        logger.exception("Failed to review alert %s", alert_id)
        raise HTTPException(status_code=500, detail="Failed to review alert")
