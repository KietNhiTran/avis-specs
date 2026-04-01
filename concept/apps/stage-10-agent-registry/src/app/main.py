"""FastAPI application entrypoint for the Agent Registry service."""

from __future__ import annotations

import logging
import os

import uvicorn
from azure.cosmos import CosmosClient
from fastapi import FastAPI

from app.config import get_settings
from app.identity import get_credential
from app.repository import AgentRegistryRepository
from app.routes import a2a as a2a_routes
from app.routes import agents as agents_routes
from app.routes import health as health_routes
from app.telemetry import configure_telemetry

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    # Configure OpenTelemetry
    configure_telemetry(service_name="avis-agent-registry")

    # Build FastAPI app
    app = FastAPI(
        title="AVIS Agent Registry",
        description="A2A agent cards and discovery service for the AVIS Asia platform",
        version="1.0.0",
        docs_url="/docs",
        redoc_url=None,
    )

    # Initialize Azure clients and repository
    repository = _create_repository(settings)

    # Wire up dependency overrides for both route modules
    agents_routes.get_repository = lambda: repository  # type: ignore[assignment]
    health_routes.get_repository = lambda: repository  # type: ignore[assignment]
    a2a_routes.get_repository = lambda: repository  # type: ignore[assignment]

    # Override the Depends callables used by the routers
    app.dependency_overrides[agents_routes.get_repository] = lambda: repository
    app.dependency_overrides[health_routes.get_repository] = lambda: repository
    app.dependency_overrides[a2a_routes.get_repository] = lambda: repository

    # Include routers
    app.include_router(agents_routes.router)
    app.include_router(health_routes.router)
    app.include_router(a2a_routes.router)

    logger.info(
        "Agent Registry started (env=%s, cosmos=%s, db=%s, container=%s)",
        settings.environment,
        settings.cosmos_db_endpoint[:40] + "..." if len(settings.cosmos_db_endpoint) > 40 else settings.cosmos_db_endpoint,
        settings.cosmos_db_database,
        settings.cosmos_db_container,
    )

    return app


def _create_repository(settings: object) -> AgentRegistryRepository:
    """Create the Cosmos DB-backed repository with managed identity auth."""
    from app.config import Settings

    assert isinstance(settings, Settings)

    credential = get_credential()

    cosmos_client = CosmosClient(
        url=settings.cosmos_db_endpoint,
        credential=credential,
    )
    database = cosmos_client.get_database_client(settings.cosmos_db_database)
    container = database.get_container_client(settings.cosmos_db_container)

    return AgentRegistryRepository(container=container)


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        log_level="info",
    )