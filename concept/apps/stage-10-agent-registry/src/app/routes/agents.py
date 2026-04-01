"""Agent card CRUD and discovery endpoints."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from azure.cosmos import exceptions as cosmos_exceptions

from app.models import (
    AgentCard,
    AgentCardCreate,
    AgentStatus,
    DiscoverRequest,
    DiscoverResponse,
    HeartbeatResponse,
)
from app.repository import AgentRegistryRepository

logger = logging.getLogger(__name__)

router = APIRouter(tags=["agents"])


def get_repository() -> AgentRegistryRepository:
    """Dependency placeholder — overridden in main.py at startup."""
    raise RuntimeError("Repository dependency not configured")


RepoDep = Annotated[AgentRegistryRepository, Depends(get_repository)]


@router.get(
    "/agents",
    response_model=list[AgentCard],
    response_model_by_alias=True,
    summary="List all registered agents",
)
async def list_agents(
    repo: RepoDep,
    status_filter: AgentStatus | None = Query(None, alias="status"),
) -> list[AgentCard]:
    """Return all agent cards, optionally filtered by status."""
    return await repo.list_agents(status_filter=status_filter)


@router.get(
    "/agents/{agent_id}",
    response_model=AgentCard,
    response_model_by_alias=True,
    summary="Get a specific agent card",
)
async def get_agent(agent_id: str, repo: RepoDep) -> AgentCard:
    """Retrieve a single agent card by its ID."""
    agent = await repo.get_agent(agent_id)
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' not found",
        )
    return agent


@router.post(
    "/agents",
    response_model=AgentCard,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new agent",
)
async def create_agent(agent_create: AgentCardCreate, repo: RepoDep) -> AgentCard:
    """Register a new agent card in the registry."""
    try:
        return await repo.create_agent(agent_create)
    except cosmos_exceptions.CosmosResourceExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Agent '{agent_create.agent_id}' already exists",
        )


@router.put(
    "/agents/{agent_id}",
    response_model=AgentCard,
    response_model_by_alias=True,
    summary="Update an existing agent card",
)
async def update_agent(
    agent_id: str, agent_update: AgentCardCreate, repo: RepoDep,
) -> AgentCard:
    """Full replacement update of an agent card."""
    if agent_update.agent_id != agent_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="agentId in body must match path parameter",
        )

    updated = await repo.update_agent(agent_id, agent_update)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' not found",
        )
    return updated


@router.post(
    "/agents/{agent_id}/heartbeat",
    response_model=HeartbeatResponse,
    response_model_by_alias=True,
    summary="Record agent liveness heartbeat",
)
async def record_heartbeat(agent_id: str, repo: RepoDep) -> HeartbeatResponse:
    """Record a heartbeat for the specified agent."""
    timestamp = await repo.record_heartbeat(agent_id)
    if timestamp is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' not found",
        )

    return HeartbeatResponse(
        agentId=agent_id,
        lastHeartbeat=timestamp,
        status="heartbeat_recorded",
    )


@router.post(
    "/agents/discover",
    response_model=DiscoverResponse,
    response_model_by_alias=True,
    summary="Discover agents by required capabilities",
)
async def discover_agents(request: DiscoverRequest, repo: RepoDep) -> DiscoverResponse:
    """Find agents matching ALL requested capabilities."""
    matched = await repo.discover_agents(
        capabilities=request.capabilities,
        status_filter=request.status,
    )

    return DiscoverResponse(
        matchedAgents=matched,
        queryCapabilities=request.capabilities,
        totalMatched=len(matched),
    )