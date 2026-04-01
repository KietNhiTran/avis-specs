"""Health check endpoints.

Liveness: confirms the process is running.
Readiness: confirms downstream dependencies are reachable.
"""

import logging

from fastapi import APIRouter

from app.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/healthz")
def liveness():
    """Liveness probe for Container Apps.

    Returns 200 if the process is running. Does not check dependencies.
    """
    return {"status": "alive"}


@router.get("/readyz")
def readiness():
    """Readiness probe for Container Apps.

    Checks that critical configuration is present.
    Does a lightweight dependency check.
    """
    settings = get_settings()
    checks = {
        "cosmos_db_endpoint": bool(settings.cosmos_db_endpoint),
        "appinsights_workspace_id": bool(settings.appinsights_workspace_id),
        "registry_url": bool(settings.registry_url),
    }

    all_ready = all(checks.values())

    if not all_ready:
        logger.warning("Readiness check failed: %s", checks)

    # If Cosmos DB endpoint is configured, try a lightweight connection test
    if settings.cosmos_db_endpoint:
        try:
            from app.clients.cosmos_client import get_cosmos_client

            client = get_cosmos_client()
            # Reading account properties is the lightest call
            client.get_database_client(settings.cosmos_db_database)
            checks["cosmos_connection"] = True
        except Exception as e:
            logger.warning("Cosmos DB readiness check failed: %s", str(e))
            checks["cosmos_connection"] = False
            all_ready = False

    return {
        "status": "ready" if all_ready else "degraded",
        "checks": checks,
    }