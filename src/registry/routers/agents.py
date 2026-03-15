"""Agent registration and management API endpoints.

Tasks: T025, T026, T027, T028, T029 (Phase 3 — US1)

Endpoints:
    POST   /v1/registry/agents                          — Register agent
    GET    /v1/registry/agents                          — List/discover agents
    GET    /v1/registry/agents/{agentId}                — Agent detail
    PUT    /v1/registry/agents/{agentId}/status          — Update status
    DELETE /v1/registry/agents/{agentId}                — Deregister
    POST   /v1/registry/agents/{agentId}/heartbeat       — Heartbeat
    POST   /v1/registry/agents/{agentId}/card/refresh    — Refresh card
"""

from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response, status

from registry.models.agent import AgentStatus
from registry.models.api import (
    AgentDetailResponse,
    AgentListResponse,
    AgentRegistrationResponse,
    HeartbeatRequest,
    ProblemDetails,
    RegisterAgentRequest,
    ResourceLimits,
    UpdateAgentStatusRequest,
    ValidationProblemDetails,
)
from registry.services.card_resolver import CardResolverError
from registry.services.registry_service import (
    AgentNotFoundError,
    DuplicateAgentError,
    InvalidTransitionError,
    RegistrationError,
    RegistryService,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/registry/agents", tags=["agents"])


def _get_registry_service(request: Request) -> RegistryService:
    """Retrieve the RegistryService from application state."""
    return request.app.state.registry_service


# ── T025: POST /v1/registry/agents ────────────────────────────────────────────


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=AgentRegistrationResponse,
    responses={
        409: {"model": ProblemDetails, "description": "Duplicate agent"},
        422: {"model": ValidationProblemDetails, "description": "Validation failure"},
    },
)
async def register_agent(
    request: Request,
    response: Response,
    body: RegisterAgentRequest,
) -> AgentRegistrationResponse:
    """Register a new agent with the platform.

    Returns 201 with the agent registration and Location header.
    """
    service = _get_registry_service(request)

    try:
        agent = await service.register_agent(
            body,
            registered_by=_get_caller_identity(request),
        )
    except DuplicateAgentError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except RegistrationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    response.headers["Location"] = (
        f"/v1/registry/agents/{agent.agent_id}"
    )

    return AgentRegistrationResponse(
        agentId=agent.agent_id,
        name=agent.name,
        version=agent.version,
        status=AgentStatus(agent.status),
        agentCardUrl=agent.agent_card_url,
        containerImage=agent.container_image,
        resourceLimits=ResourceLimits(
            cpuCores=agent.resource_limits_cpu,
            memoryMb=agent.resource_limits_memory_mb,
        ),
        publishedTopics=agent.published_topics,
        subscribedTopics=agent.subscribed_topics,
        registeredAt=agent.registered_at,
        updatedAt=agent.updated_at,
        tags=agent.tags,
    )


# ── T026: GET /v1/registry/agents ─────────────────────────────────────────────


@router.get(
    "",
    response_model=AgentListResponse,
)
async def list_agents(
    request: Request,
    status_filter: Optional[str] = Query(
        default=None, alias="status", description="Filter by agent status"
    ),
    tags: Optional[str] = Query(
        default=None,
        description="Comma-separated tag keys (AND logic)",
    ),
    page_size: int = Query(
        default=50, alias="pageSize", ge=1, le=100,
        description="Number of results per page",
    ),
    continuation_token: Optional[str] = Query(
        default=None,
        alias="continuationToken",
        description="Token for the next page",
    ),
) -> AgentListResponse:
    """List and discover agents with optional filtering."""
    service = _get_registry_service(request)

    tag_filter = [t.strip() for t in tags.split(",")] if tags else None

    agents, total, next_token = await service.list_agents(
        status_filter=status_filter,
        tag_filter=tag_filter,
        page_size=page_size,
        continuation_token=continuation_token,
    )

    items = [
        AgentRegistrationResponse(
            agentId=a.agent_id,
            name=a.name,
            version=a.version,
            status=AgentStatus(a.status),
            agentCardUrl=a.agent_card_url,
            containerImage=a.container_image,
            resourceLimits=ResourceLimits(
                cpuCores=a.resource_limits_cpu,
                memoryMb=a.resource_limits_memory_mb,
            ),
            publishedTopics=a.published_topics,
            subscribedTopics=a.subscribed_topics,
            registeredAt=a.registered_at,
            updatedAt=a.updated_at,
            tags=a.tags,
        )
        for a in agents
    ]

    return AgentListResponse(
        items=items,
        totalCount=total,
        continuationToken=next_token,
    )


# ── T027: GET /v1/registry/agents/{agentId} ───────────────────────────────────


@router.get(
    "/{agent_id}",
    response_model=AgentDetailResponse,
    responses={404: {"model": ProblemDetails}},
)
async def get_agent(
    request: Request,
    agent_id: UUID,
) -> AgentDetailResponse:
    """Retrieve agent detail with cached Agent Card."""
    service = _get_registry_service(request)

    try:
        agent = await service.get_agent(agent_id)
    except AgentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    cached_card = await service._card_resolver.get_cached_card(agent_id)

    return AgentDetailResponse(
        agentId=agent.agent_id,
        name=agent.name,
        version=agent.version,
        status=AgentStatus(agent.status),
        agentCardUrl=agent.agent_card_url,
        containerImage=agent.container_image,
        resourceLimits=ResourceLimits(
            cpuCores=agent.resource_limits_cpu,
            memoryMb=agent.resource_limits_memory_mb,
        ),
        publishedTopics=agent.published_topics,
        subscribedTopics=agent.subscribed_topics,
        registeredAt=agent.registered_at,
        updatedAt=agent.updated_at,
        tags=agent.tags,
        agentCard=cached_card,
    )


# ── T027: PUT /v1/registry/agents/{agentId}/status ────────────────────────────


@router.put(
    "/{agent_id}/status",
    response_model=AgentRegistrationResponse,
    responses={
        404: {"model": ProblemDetails},
        409: {"model": ProblemDetails, "description": "Invalid transition"},
    },
)
async def update_agent_status(
    request: Request,
    agent_id: UUID,
    body: UpdateAgentStatusRequest,
) -> AgentRegistrationResponse:
    """Update agent lifecycle status with state machine validation."""
    service = _get_registry_service(request)

    try:
        agent = await service.update_agent_status(
            agent_id=agent_id,
            target_status=AgentStatus(body.status),
            error_message=body.error_message,
        )
    except AgentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except InvalidTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return AgentRegistrationResponse(
        agentId=agent.agent_id,
        name=agent.name,
        version=agent.version,
        status=AgentStatus(agent.status),
        agentCardUrl=agent.agent_card_url,
        containerImage=agent.container_image,
        resourceLimits=ResourceLimits(
            cpuCores=agent.resource_limits_cpu,
            memoryMb=agent.resource_limits_memory_mb,
        ),
        publishedTopics=agent.published_topics,
        subscribedTopics=agent.subscribed_topics,
        registeredAt=agent.registered_at,
        updatedAt=agent.updated_at,
        tags=agent.tags,
    )


# ── T027: DELETE /v1/registry/agents/{agentId} ────────────────────────────────


@router.delete(
    "/{agent_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def deregister_agent(
    request: Request,
    agent_id: UUID,
) -> None:
    """Deregister an agent.  Idempotent — returns 204 even if not found."""
    service = _get_registry_service(request)
    await service.deregister_agent(agent_id)


# ── T028: POST /v1/registry/agents/{agentId}/heartbeat ────────────────────────


@router.post(
    "/{agent_id}/heartbeat",
    response_model=AgentRegistrationResponse,
    responses={404: {"model": ProblemDetails}},
)
async def heartbeat(
    request: Request,
    agent_id: UUID,
    body: HeartbeatRequest,
) -> AgentRegistrationResponse:
    """Accept heartbeat with CPU/memory metrics."""
    service = _get_registry_service(request)

    try:
        agent = await service.update_heartbeat(
            agent_id=agent_id,
            cpu_usage_pct=body.cpu_usage_pct,
            memory_usage_mb=body.memory_usage_mb,
        )
    except AgentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return AgentRegistrationResponse(
        agentId=agent.agent_id,
        name=agent.name,
        version=agent.version,
        status=AgentStatus(agent.status),
        agentCardUrl=agent.agent_card_url,
        containerImage=agent.container_image,
        resourceLimits=ResourceLimits(
            cpuCores=agent.resource_limits_cpu,
            memoryMb=agent.resource_limits_memory_mb,
        ),
        publishedTopics=agent.published_topics,
        subscribedTopics=agent.subscribed_topics,
        registeredAt=agent.registered_at,
        updatedAt=agent.updated_at,
        tags=agent.tags,
    )


# ── T029: POST /v1/registry/agents/{agentId}/card/refresh ─────────────────────


@router.post(
    "/{agent_id}/card/refresh",
    response_model=AgentDetailResponse,
    responses={
        404: {"model": ProblemDetails},
        422: {"model": ProblemDetails, "description": "Card validation failed"},
    },
)
async def refresh_card(
    request: Request,
    agent_id: UUID,
) -> AgentDetailResponse:
    """Re-fetch and re-validate the agent's A2A Agent Card."""
    service = _get_registry_service(request)

    try:
        agent = await service.get_agent(agent_id)
    except AgentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    try:
        card = await service.refresh_card(agent_id)
    except CardResolverError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return AgentDetailResponse(
        agentId=agent.agent_id,
        name=agent.name,
        version=agent.version,
        status=AgentStatus(agent.status),
        agentCardUrl=agent.agent_card_url,
        containerImage=agent.container_image,
        publishedTopics=agent.published_topics,
        subscribedTopics=agent.subscribed_topics,
        registeredAt=agent.registered_at,
        updatedAt=agent.updated_at,
        tags=agent.tags,
        agentCard=card,
    )


# ── Helpers ────────────────────────────────────────────────────────────────────


def _get_caller_identity(request: Request) -> str:
    """Extract caller identity from request context.

    In production, this comes from the Entra ID JWT (added by auth
    middleware in Phase 7).  For now, use a default value.
    """
    return getattr(request.state, "caller_identity", "system")
