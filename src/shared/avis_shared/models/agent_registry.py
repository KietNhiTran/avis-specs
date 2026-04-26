"""Agent registry entry Cosmos DB document model."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class AgentRegistryEntry(BaseModel):
    """Agent card for the agent-registry Cosmos DB container.

    Partition key: /agentId
    Every AVIS agent self-registers using this schema at startup.
    """

    id: str
    agent_id: str = Field(..., alias="agentId")
    name: str
    description: str
    version: str
    status: str = "active"
    intents: list[str] = Field(default_factory=list)
    endpoint: Optional[str] = None
    protocol: str = "a2a-wrapper"
    registered_at: str = Field(default="", alias="registeredAt")
    last_heartbeat: str = Field(default="", alias="lastHeartbeat")

    model_config = {"populate_by_name": True}

    def to_cosmos_dict(self) -> dict:
        """Serialize for Cosmos DB write (camelCase keys)."""
        return self.model_dump(by_alias=True)
