"""Service for climate alert queries and review updates."""

import logging
from datetime import datetime, timezone

from app.clients.cosmos_client import query_items, read_item, patch_item
from app.models.alerts import AlertRecord, AlertsSummary, AlertReviewRequest

logger = logging.getLogger(__name__)

CONTAINER_NAME = "alert-records"


def get_alerts(
    severity: str | None = None,
    region_id: str | None = None,
    review_status: str | None = None,
    max_items: int = 50,
) -> AlertsSummary:
    """Query alert records with optional filters."""
    conditions = ["1=1"]
    parameters = []

    if severity:
        conditions.append("c.severity = @severity")
        parameters.append({"name": "@severity", "value": severity})

    if region_id:
        conditions.append("c.regionId = @regionId")
        parameters.append({"name": "@regionId", "value": region_id})

    if review_status:
        conditions.append("c.reviewStatus = @reviewStatus")
        parameters.append({"name": "@reviewStatus", "value": review_status})

    where_clause = " AND ".join(conditions)
    query = f"SELECT * FROM c WHERE {where_clause} ORDER BY c._ts DESC"

    items = query_items(
        container_name=CONTAINER_NAME,
        query=query,
        parameters=parameters if parameters else None,
        max_items=max_items,
    )

    alerts = [AlertRecord(**item) for item in items]

    # Compute summary stats
    by_severity: dict[str, int] = {}
    pending_reviews = 0
    for alert in alerts:
        by_severity[alert.severity] = by_severity.get(alert.severity, 0) + 1
        if alert.reviewRequired and alert.reviewStatus in (None, "pending"):
            pending_reviews += 1

    return AlertsSummary(
        total=len(alerts),
        by_severity=by_severity,
        pending_reviews=pending_reviews,
        alerts=alerts,
    )


def update_alert_review(
    alert_id: str,
    region_id: str,
    review: AlertReviewRequest,
) -> AlertRecord | None:
    """Update the review status of a climate alert."""
    now = datetime.now(timezone.utc).isoformat()

    operations = [
        {"op": "set", "path": "/reviewStatus", "value": review.reviewStatus},
        {"op": "set", "path": "/updatedAt", "value": now},
    ]
    if review.reviewNotes is not None:
        operations.append(
            {"op": "set", "path": "/reviewNotes", "value": review.reviewNotes}
        )

    result = patch_item(
        container_name=CONTAINER_NAME,
        item_id=alert_id,
        partition_key=region_id,
        operations=operations,
    )
    return AlertRecord(**result) if result else None