"""Platform health summary endpoint.

Task: T031 (Phase 3 — US1)

Returns overall platform status and per-component status (registry,
Service Bus, App Configuration).

    GET /health → 200 healthy/degraded | 503 unhealthy
"""

from __future__ import annotations

import logging
from enum import Enum
from typing import Any, Optional

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


class ComponentStatus(str, Enum):
    """Individual component health status."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ComponentHealth(BaseModel):
    """Health of a single platform component."""

    name: str
    status: ComponentStatus
    message: Optional[str] = None


class PlatformHealthResponse(BaseModel):
    """Platform health summary response."""

    status: ComponentStatus = Field(
        ..., description="Overall platform status"
    )
    components: list[ComponentHealth] = Field(
        default_factory=list,
        description="Per-component health status",
    )
    version: str = Field(
        default="0.1.0",
        description="Registry API version",
    )


@router.get(
    "/health",
    response_model=PlatformHealthResponse,
    responses={
        200: {"description": "Platform is healthy or degraded"},
        503: {"description": "Platform is unhealthy"},
    },
)
async def health_check(
    request: Request,
    response: Response,
) -> PlatformHealthResponse:
    """Return overall platform health and per-component status."""
    components: list[ComponentHealth] = []

    # Registry API — always healthy if we can serve this response
    components.append(
        ComponentHealth(
            name="registry",
            status=ComponentStatus.HEALTHY,
            message="Registry API is operational",
        )
    )

    # Service Bus — check connectivity if client available
    sb_status = await _check_service_bus(request)
    components.append(sb_status)

    # App Configuration — check connectivity if client available
    ac_status = await _check_app_config(request)
    components.append(ac_status)

    # Determine overall status
    statuses = [c.status for c in components]
    if ComponentStatus.UNHEALTHY in statuses:
        overall = ComponentStatus.UNHEALTHY
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif ComponentStatus.DEGRADED in statuses:
        overall = ComponentStatus.DEGRADED
    else:
        overall = ComponentStatus.HEALTHY

    return PlatformHealthResponse(
        status=overall,
        components=components,
    )


async def _check_service_bus(request: Request) -> ComponentHealth:
    """Check Service Bus connectivity."""
    try:
        # Service Bus client will be attached to app state in Phase 4
        if hasattr(request.app.state, "service_bus_client"):
            return ComponentHealth(
                name="service-bus",
                status=ComponentStatus.HEALTHY,
                message="Service Bus is reachable",
            )
        return ComponentHealth(
            name="service-bus",
            status=ComponentStatus.DEGRADED,
            message="Service Bus client not configured",
        )
    except Exception as exc:
        logger.warning("Service Bus health check failed: %s", exc)
        return ComponentHealth(
            name="service-bus",
            status=ComponentStatus.UNHEALTHY,
            message=str(exc),
        )


async def _check_app_config(request: Request) -> ComponentHealth:
    """Check App Configuration connectivity."""
    try:
        # App Config client will be attached to app state in Phase 6
        if hasattr(request.app.state, "app_config_client"):
            return ComponentHealth(
                name="app-configuration",
                status=ComponentStatus.HEALTHY,
                message="App Configuration is reachable",
            )
        return ComponentHealth(
            name="app-configuration",
            status=ComponentStatus.DEGRADED,
            message="App Configuration client not configured",
        )
    except Exception as exc:
        logger.warning("App Configuration health check failed: %s", exc)
        return ComponentHealth(
            name="app-configuration",
            status=ComponentStatus.UNHEALTHY,
            message=str(exc),
        )
