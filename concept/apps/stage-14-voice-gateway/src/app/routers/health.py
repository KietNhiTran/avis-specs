"""Health check endpoints for liveness and readiness probes."""

import logging

from fastapi import APIRouter

from src.app.config import get_settings
from src.app.models import HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/healthz", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    """Liveness probe — confirms the process is running."""
    return HealthResponse(
        status="healthy",
        service="voice-gateway",
        checks={"liveness": "ok"},
    )


@router.get("/ready", response_model=HealthResponse)
async def readiness() -> HealthResponse:
    """Readiness probe — checks connectivity to dependent services.

    Verifies:
    - Cosmos DB is reachable (farmer-profiles container)
    - Speech region is configured
    """
    settings = get_settings()
    checks: dict[str, str] = {}

    # Check Cosmos DB connectivity
    try:
        from src.app.services.cosmos_service import _get_cosmos_client

        client = _get_cosmos_client()
        # List databases triggers auth + network check
        list(client.list_databases())
        checks["cosmos_db"] = "ok"
    except Exception as e:
        logger.warning("Readiness: Cosmos DB check failed: %s", e)
        checks["cosmos_db"] = f"error: {type(e).__name__}"

    # Check Speech config
    if settings.speech_region:
        checks["speech_region"] = "ok"
    else:
        checks["speech_region"] = "error: not configured"

    all_ok = all(v == "ok" for v in checks.values())

    return HealthResponse(
        status="healthy" if all_ok else "degraded",
        service="voice-gateway",
        checks=checks,
    )