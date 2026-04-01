"""Pydantic models for agent cards and API contracts."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AgentStatus(str, Enum):
    """Agent lifecycle status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PLANNED = "planned"
    DEGRADED = "degraded"


class AgentCardBase(BaseModel):
    """Shared fields for agent card creation and storage."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    name: str = Field(..., alias="name", description="Human-readable agent name")
    description: str = Field("", alias="description", description="Agent purpose description")
    status: AgentStatus = Field(AgentStatus.ACTIVE, alias="status")
    version: str = Field("1.0.0", alias="version")
    endpoint: str = Field("", alias="endpoint", description="Internal endpoint URL")
    capabilities: list[str] = Field(default_factory=list, alias="capabilities")
    input_schema: dict[str, Any] = Field(
        default_factory=dict,
        alias="inputSchema",
        description="JSON Schema for agent input",
    )
    output_schema: dict[str, Any] = Field(
        default_factory=dict,
        alias="outputSchema",
        description="JSON Schema for agent output",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        alias="metadata",
        description="Arbitrary agent metadata",
    )


class AgentCardCreate(AgentCardBase):
    """Request body for creating/registering an agent."""

    agent_id: str = Field(..., alias="agentId", description="Unique agent identifier")


class AgentCard(AgentCardBase):
    """Full agent card as stored and returned by the API."""

    agent_id: str = Field(..., alias="agentId")
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        alias="createdAt",
    )
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        alias="updatedAt",
    )
    last_heartbeat: str | None = Field(None, alias="lastHeartbeat")


class HeartbeatResponse(BaseModel):
    """Response after recording a heartbeat."""

    model_config = ConfigDict(serialize_by_alias=True)

    agent_id: str = Field(..., alias="agentId")
    last_heartbeat: str = Field(..., alias="lastHeartbeat")
    status: str


class DiscoverRequest(BaseModel):
    """Request body for agent discovery query."""

    capabilities: list[str] = Field(
        ..., description="Required capabilities to match against"
    )
    status: AgentStatus | None = Field(
        AgentStatus.ACTIVE,
        description="Filter by agent status (default: active)",
    )


class DiscoverResponse(BaseModel):
    """Response for agent discovery query."""

    model_config = ConfigDict(serialize_by_alias=True)

    matched_agents: list[AgentCard] = Field(
        default_factory=list, alias="matchedAgents"
    )
    query_capabilities: list[str] = Field(
        default_factory=list, alias="queryCapabilities"
    )
    total_matched: int = Field(0, alias="totalMatched")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    service: str
    version: str
    environment: str


class ReadyResponse(BaseModel):
    """Readiness check response."""

    status: str
    service: str
    cosmos_db: str