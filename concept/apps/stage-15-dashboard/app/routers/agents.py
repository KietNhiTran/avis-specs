"""Agent registry endpoints — read-only views of registered agents."""

from fastapi import APIRouter, Query, HTTPException

from app.clients.registry_client import list_agents, get_agent
from app.models.dashboard import AgentSummary

router = APIRouter()


@router.get("", response_model=list[AgentSummary])
async def get_agents(
    status: str | None = Query(default=None, description="Filter by agent status"),
):
    """List all registered agents from the Agent Registry service."""
    agents = await list_agents(status_filter=status)
    return [AgentSummary(**a) for a in agents]


@router.get("/{agent_id}")
async def get_agent_detail(agent_id: str):
    """Get a specific agent's full details."""
    agent = await get_agent(agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent