"""Operations Dashboard — FastAPI application entry point.

Provides the ops team with read-only views into AVIS system health,
agent status, alert management, and orchestration flow visualization.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.clients.registry_client import close_http_client
from app.routers import health, agents, alerts, metrics, flows, conversations, matching
from app.telemetry import configure_telemetry

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup and shutdown."""
    logger.info("Operations Dashboard starting up")
    configure_telemetry(app)
    yield
    logger.info("Operations Dashboard shutting down")
    await close_http_client()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    app = FastAPI(
        title="AVIS Operations Dashboard",
        description="Read-only operations dashboard for the AVIS Asia platform.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "PATCH"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
    app.include_router(alerts.router, prefix="/api/alerts", tags=["alerts"])
    app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])
    app.include_router(flows.router, prefix="/api/flows", tags=["flows"])
    app.include_router(conversations.router, prefix="/api/conversations", tags=["conversations"])
    app.include_router(matching.router, prefix="/api/matching", tags=["matching"])

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=get_settings().port,
        reload=False,
    )