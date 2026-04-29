"""Agent Registry panel endpoints (#65)."""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from dashboard_app.auth import validate_token
from dashboard_app.models import AgentRegistryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


def _get_cosmos():
    from dashboard_app.app import _cosmos
    return _cosmos


@router.get("/registry", response_model=AgentRegistryResponse)
async def get_agent_registry(_claims: dict[str, Any] = Depends(validate_token)):
    """List all registered agents from the agent-registry container."""
    cosmos = _get_cosmos()
    if cosmos is None:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    try:
        agents = cosmos.get_all_agents()
        return AgentRegistryResponse(agents=agents, count=len(agents))
    except Exception:
        logger.exception("Failed to query agent registry")
        raise HTTPException(status_code=500, detail="Failed to query agent registry")
