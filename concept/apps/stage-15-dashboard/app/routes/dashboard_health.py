"""System health dashboard routes.

Queries App Insights for per-service health metrics.
"""

from fastapi import APIRouter
from app.clients.appinsights_client import query_system_metrics_sync
from app.models.dashboard import SystemHealthSummary, ServiceHealth

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/health", response_model=SystemHealthSummary)
def get_system_health(timespan_hours: int = 1):
    """Get aggregated system health across all container apps.

    Queries App Insights for request counts