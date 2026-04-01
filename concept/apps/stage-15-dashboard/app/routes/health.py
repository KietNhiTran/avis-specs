"""Health check route handlers."""

from fastapi import APIRouter
from app.services.health_service import check_liveness, check_readiness

router = APIRouter()


@router.get("/healthz")
def liveness():
    """Liveness probe — confirms the process is running."""
    return check_liveness()


@router.get("/ready")
def readiness():
    """Readiness probe — checks connectivity to Cosmos DB, App Insights, Agent Registry."""
    return check_readiness()