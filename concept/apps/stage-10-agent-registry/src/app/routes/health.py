"""Health and readiness check endpoints."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.models import HealthResponse, ReadyResponse
from app.repository import AgentRegistryRepository

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])

SERVICE_NAME = "agent-registry"
SERVICE_VERSION = "1.0.0"


def get_repository() -> AgentRegistryRepository:
    """Dependency placeholder — overridden in main.py at startup."""
    raise RuntimeError("Repository dependency not configured")


RepoDep = Annotated[AgentRegistryRepository, Depends(get_repository)]


@router.get(
    "/healthz",
    response_model=HealthResponse,
    summary="Liveness probe",
)
async def healthz() -> HealthResponse:
    """Liveness probe — returns OK if the process is running."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        service=SERVICE_NAME,
        version=SERVICE_VERSION,
        environment=settings.environment,
    )


@router.get(
    "/ready",
    response_model=ReadyResponse,
    summary="Readiness probe — checks Cosmos DB connectivity",
)
async def ready(repo: RepoDep) -> JSONResponse:
    """Readiness probe — verifies downstream dependency connectivity."""
    cosmos_ok = await repo.check_connectivity()

    overall_status = "ready" if cosmos_ok else "not_ready"
    http_status = status.HTTP_200_OK if cosmos_ok else status.HTTP_503_SERVICE_UNAVAILABLE

    body = ReadyResponse(
        status=overall_status,
        service=SERVICE_NAME,
        cosmos_db="connected" if cosmos_ok else "unreachable",
    )

    return JSONResponse(content=body.model_dump(), status_code=http_status)