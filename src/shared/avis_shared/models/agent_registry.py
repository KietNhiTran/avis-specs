"""Agent registry entry Cosmos DB document model."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentRegistryEntry(BaseModel):
    """Agent card for the agent-registry Cosmos DB container.

    Partition key: /agentId
    Every AVIS agent self-registers using this schema at startup.
    The schema mirrors the A2A-wrapper agent card used by the orchestrator
    for capability discovery and invocation.
    """

    id: str
    agent_id: str = Field(..., alias="agentId")
    name: str
    description: str
    version: str
    status: str = "active"
    capabilities: list[str] = Field(default_factory=list)
    endpoint: str = ""
    protocol: str = "a2a-wrapper"
    input_schema: Optional[dict[str, Any]] = Field(default=None, alias="inputSchema")
    registered_at: str = Field(default="", alias="registeredAt")
    last_heartbeat: str = Field(default="", alias="lastHeartbeat")

    model_config = {"populate_by_name": True}

    def to_cosmos_dict(self) -> dict:
        """Serialize for Cosmos DB write (camelCase keys)."""
        return self.model_dump(by_alias=True, exclude_none=True)
