"""A2A protocol-facing endpoints.

Serves agent cards in the shape mandated by the A2A Protocol v1.0
specification.  Internal CRUD routes in ``routes/agents.py`` remain
unchanged.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.a2a_adapter import A2AAgentCard, to_a2a_agent_card
from app.repository import AgentRegistryRepository

logger = logging.getLogger(__name__)

router = APIRouter(tags=["a2a"])


def get_repository() -> AgentRegistryRepository:
    """Dependency placeholder — overridden in main.py at startup."""
    raise RuntimeError("Repository dependency not configured")


RepoDep = Annotated[AgentRegistryRepository, Depends(get_repository)]


@router.get(
    "/.well-known/agent-card.json",
    response_model=list[A2AAgentCard],
    response_model_by_alias=True,
    summary="List all agents as A2A-compliant cards",
    description="Returns every registered agent translated to the A2A Agent Card format.",
)
async def list_a2a_cards(repo: RepoDep) -> list[A2AAgentCard]:
    """A2A discovery endpoint — all active agents."""
    agents = await repo.list_agents()
    return [to_a2a_agent_card(a) for a in agents]


@router.get(
    "/agents/{agent_id}/a2a-card",
    response_model=A2AAgentCard,
    response_model_by_alias=True,
    summary="Get a single agent's A2A-compliant card",
    description="Retrieves the specified agent and translates it to the A2A Agent Card format.",
)
async def get_a2a_card(agent_id: str, repo: RepoDep) -> A2AAgentCard:
    """A2A discovery endpoint — single agent."""
    agent = await repo.get_agent(agent_id)
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' not found",
        )
    return to_a2a_agent_card(agent)
