"""FastAPI application for the AVIS Operations Dashboard.

Provides a unified view of system health, agent registry, climate alerts,
conversations, and orchestration flow for the operations team.

Endpoints:
  GET  /healthz                                       — liveness probe
  GET  /readyz                                        — readiness probe
  GET  /api/v1/agents/registry                        — agent registry (#65)
  GET  /api/v1/dashboard/alerts                       — climate alerts (#66)
  POST /api/v1/dashboard/alerts/{alertId}/review       — alert review (#66)
  GET  /api/v1/dashboard/conversations                — conversations (#67)
  GET  /api/v1/dashboard/matching-activity             — matching records (#67)
  GET  /api/v1/dashboard/farmers/{farmerId}/history    — farmer drill-down (#67)
  GET  /api/v1/health/overview                        — system health (#64)
  GET  /api/v1/dashboard/orchestration/recent          — recent sessions (#68)
  GET  /api/v1/dashboard/orchestration/trace/{opId}    — trace detail (#68)
  GET  /api/v1/dashboard/orchestration/history         — historical traces (#68)
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from dashboard_app.config import get_settings
from dashboard_app.routers import agents, alerts, conversations, orchestration, system_health
from dashboard_app.routers.health import router as health_router
from dashboard_app.telemetry import setup_telemetry

logger = logging.getLogger(__name__)

logging.basicConfig(level=logging.INFO)
logging.getLogger("dashboard_app").setLevel(logging.DEBUG)
logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("azure.core").setLevel(logging.WARNING)

# Module-level singletons (initialised in lifespan)
_cosmos = None
_appinsights = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle for the Dashboard."""
    global _cosmos, _appinsights  # noqa: PLW0603

    settings = get_settings()

    # 1. Telemetry
    setup_telemetry()

    # 2. Cosmos DB client (read-only + alert-records write)
    if settings.cosmos_endpoint:
        try:
            from dashboard_app.services.cosmos_reader import CosmosReader
            _cosmos = CosmosReader()
            logger.info("Cosmos DB client initialised")
        except Exception:
            logger.warning("Cosmos DB client init failed", exc_info=True)

    # 3. App Insights query client
    if settings.applicationinsights_connection_string:
        try:
            from dashboard_app.services.appinsights_reader import AppInsightsReader
            _appinsights = AppInsightsReader()
            if settings.log_analytics_workspace_id:
                _appinsights.configure(settings.log_analytics_workspace_id)
                logger.info("App Insights query client initialised — workspace=%s", settings.log_analytics_workspace_id)
            else:
                logger.warning("App Insights client created but LOG_ANALYTICS_WORKSPACE_ID not set — KQL queries disabled")
        except Exception:
            logger.warning("App Insights client init failed", exc_info=True)

    logger.info("Dashboard started — %s v%s", settings.service_name, settings.service_version)
    yield
    logger.info("Dashboard shutting down")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AVIS Operations Dashboard",
    version="0.1.0",
    lifespan=lifespan,
)

FastAPIInstrumentor.instrument_app(app)

# --- Register routers ---
app.include_router(health_router)
app.include_router(agents.router)
app.include_router(alerts.router)
app.include_router(conversations.router)
app.include_router(system_health.router)
app.include_router(orchestration.router)

# --- Static files (React SPA) ---
# In production, the Docker build copies the React build output here.
# In dev, this directory may not exist — that's fine.
_static_dir = Path(__file__).parent / "static"
if _static_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(_static_dir), html=True), name="static")
