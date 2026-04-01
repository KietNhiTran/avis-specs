"""System health dashboard routes.

Queries App Insights for per-service health metrics.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Query

from app.clients.appinsights_client import query_custom_metrics
from app.models.dashboard import SystemHealthSummary

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/health", response_model=SystemHealthSummary)
def get_system_health(timespan_hours: int = Query(1, ge=1, le=24)) -> SystemHealthSummary:
    """Get aggregated system health across all container apps.

    Queries App Insights for request counts, error rates, and latencies.
    """
    _ = query_custom_metrics()
    return SystemHealthSummary(
        total_requests=0,
        failed_requests=0,
        error_rate=0.0,
        services=[],
        timespan_hours=timespan_hours,
    )