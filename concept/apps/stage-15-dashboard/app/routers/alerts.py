"""Alert management endpoints — view and review climate alerts."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from app.models.alerts import AlertRecord, AlertReviewRequest, AlertsSummary
from app.services.alerts_service import get_alerts, update_alert_review

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=AlertsSummary)
def list_alerts(
    severity: str | None = Query(None, description="Filter by severity"),
    region_id: str | None = Query(None, alias="regionId", description="Filter by region"),
    review_status: str | None = Query(None, alias="reviewStatus", description="Filter by review status"),
    max_items: int = Query(50, le=200, description="Maximum alerts to return"),
) -> AlertsSummary:
    """List climate alerts with optional filters."""
    return get_alerts(
        severity=severity,
        region_id=region_id,
        review_status=review_status,
        max_items=max_items,
    )


@router.patch("/{alert_id}/review", response_model=AlertRecord)
def review_alert(
    alert_id: str,
    review: AlertReviewRequest,
    region_id: str = Query(..., alias="regionId"),
) -> AlertRecord:
    """Update the review status of a climate alert."""
    result = update_alert_review(alert_id, region_id, review)
    if not result:
        raise HTTPException(status_code=404, detail=f"Alert not found: {alert_id}")
    return result