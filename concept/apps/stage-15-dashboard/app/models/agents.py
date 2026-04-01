"""Agent registry models."""

from pydantic import BaseModel
from typing import Optional


class AgentCard(BaseModel):
    """Agent registration card from the A2A registry."""
    agentId: str
    name: str
    status: str
    capabilities: list[str] = []
    endpoint: Optional[str] = None
    lastHeartbeat: Optional[str] = None
    description: Optional[str] = None
    inputSchema: Optional[dict] = None
    outputSchema: Optional[dict] = None


class AgentSummary(BaseModel):
    """Summary of all agents from registry."""
    total: int
    active: int
    inactive: int
    agents: list[AgentCard] = []