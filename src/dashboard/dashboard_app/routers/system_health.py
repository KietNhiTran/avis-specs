"""System Health panel endpoint (#64)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from dashboard_app.auth import validate_token
from dashboard_app.models import (
    DependencyHealth,
    HealthOverviewResponse,
    HealthStatus,
    ServiceHealth,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/health", tags=["health"])


def _get_appinsights():
    from dashboard_app.app import _appinsights
    return _appinsights


def _classify_service_health(error_rate: float | None) -> HealthStatus:
    """Map error rate to health status."""
    if error_rate is None:
        return HealthStatus.unavailable
    if error_rate > 10:
        return HealthStatus.unavailable
    if error_rate > 2:
        return HealthStatus.degraded
    return HealthStatus.healthy


def _classify_dep_health(success_rate: float | None) -> HealthStatus:
    """Map dependency success rate to health status."""
    if success_rate is None:
        return HealthStatus.unavailable
    if success_rate < 90:
        return HealthStatus.unavailable
    if success_rate < 98:
        return HealthStatus.degraded
    return HealthStatus.healthy


@router.get("/overview", response_model=HealthOverviewResponse)
async def health_overview(
    _claims: dict[str, Any] = Depends(validate_token),
):
    """Aggregated health overview from Application Insights."""
    ai = _get_appinsights()
    if ai is None:
        raise HTTPException(status_code=503, detail="App Insights not available")

    now = datetime.now(timezone.utc).isoformat()

    try:
        svc_rows = ai.get_service_health(minutes=5)
        dep_rows = ai.get_dependency_health(minutes=5)
    except Exception:
        logger.exception("Failed to query App Insights for health overview")
        raise HTTPException(status_code=500, detail="Failed to query health metrics")

    services = [
        ServiceHealth(
            name=row.get("cloud_RoleName", "unknown"),
            status=_classify_service_health(row.get("errorRate")),
            latencyP50Ms=row.get("p50"),
            latencyP95Ms=row.get("p95"),
            latencyP99Ms=row.get("p99"),
            errorRate=row.get("errorRate"),
            requestsPerMinute=row.get("requestsPerMinute"),
            lastChecked=now,
        )
        for row in svc_rows
    ]

    dependencies = [
        DependencyHealth(
            name=row.get("target", "unknown"),
            type=row.get("type", "unknown"),
            status=_classify_dep_health(row.get("successRate")),
            successRate=row.get("successRate"),
            avgDurationMs=row.get("avgDuration"),
        )
        for row in dep_rows
    ]

    return HealthOverviewResponse(
        services=services,
        dependencies=dependencies,
        lastRefreshed=now,
    )
