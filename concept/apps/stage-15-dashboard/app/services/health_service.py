"""Health and readiness check service.

Verifies connectivity to all downstream dependencies.
"""

import logging
from azure.core.exceptions import ClientAuthenticationError, HttpResponseError
from app.clients.cosmos_client import get_container
from app.config import get_settings

logger = logging.getLogger(__name__)


def check_liveness() -> dict:
    """Basic liveness check — service is running."""
    return {"status": "healthy", "service": "operations-dashboard"}


def check_readiness() -> dict:
    """Readiness check — verify all dependencies are reachable."""
    checks = {}
    checks["cosmos_db"] = _check_cosmos()
    checks["app_insights"] = _check_appinsights_config()
    checks["agent_registry"] = _check_registry_config()

    overall = "ready" if all(c["status"] == "ok" for c in checks.values()) else "degraded"
    return {"status": overall, "checks": checks}


def _check_cosmos() -> dict:
    """Verify Cosmos DB is reachable."""
    try:
        container = get_container("alert-records")
        list(container.query_items(
            query="SELECT VALUE COUNT(1) FROM c",
            enable_cross_partition_query=True,
            max_item_count=1,
        ))
        return {"status": "ok"}
    except ClientAuthenticationError:
        return {"status": "error", "detail": "Authentication failed — check MI RBAC"}
    except HttpResponseError as e:
        return {"status": "error", "detail": f"HTTP {e.status_code}"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


def _check_appinsights_config() -> dict:
    """Verify App Insights configuration is present."""
    settings = get_settings()
    if settings.appinsights_workspace_id:
        return {"status": "ok"}
    return {"status": "warning", "detail": "Workspace ID not configured"}


def _check_registry_config() -> dict:
    """Verify Agent Registry URL is configured."""
    settings = get_settings()
    if settings.agent_registry_url:
        return {"status": "ok"}
    return {"status": "warning", "detail": "Registry URL not configured"}