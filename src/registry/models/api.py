"""Shared API request/response models.

Task: T018 (Phase 2)

Models align with contracts/registry-api.yaml components section.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from registry.models.agent import AgentStatus
from registry.models.agent_card import AgentCard


class ResourceLimits(BaseModel):
    """ACA container resource limits."""

    cpu_cores: str = Field(
        ...,
        alias="cpuCores",
        description="CPU cores limit for ACA container.",
    )
    memory_mb: int = Field(
        ...,
        alias="memoryMb",
        description="Memory limit in MB for ACA container.",
    )

    @field_validator("cpu_cores")
    @classmethod
    def _validate_cpu(cls, v: str) -> str:
        allowed = {"0.25", "0.5", "0.75", "1.0", "1.25", "1.5", "1.75", "2.0"}
        if v not in allowed:
            msg = f"cpuCores must be one of {sorted(allowed)}, got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("memory_mb")
    @classmethod
    def _validate_memory(cls, v: int) -> int:
        allowed = {512, 1024, 2048, 4096}
        if v not in allowed:
            msg = f"memoryMb must be one of {sorted(allowed)}, got {v}."
            raise ValueError(msg)
        return v


class RegisterAgentRequest(BaseModel):
    """Request body for POST /v1/registry/agents."""

    model_config = ConfigDict(populate_by_name=True)

    agent_card_url: str = Field(
        ...,
        alias="agentCardUrl",
        description="HTTPS URL to the agent's /.well-known/agent-card.json.",
    )
    container_image: str = Field(
        ...,
        alias="containerImage",
        description="ACR image reference.",
    )
    managed_identity_client_id: UUID = Field(
        ...,
        alias="managedIdentityClientId",
        description="Client ID of the User-Assigned Managed Identity.",
    )
    resource_limits: ResourceLimits = Field(
        ...,
        alias="resourceLimits",
        description="Container resource limits.",
    )
    tags: Optional[dict[str, str]] = Field(
        default=None,
        description="Arbitrary metadata tags.",
    )

    @field_validator("agent_card_url")
    @classmethod
    def _validate_https(cls, v: str) -> str:
        if not v.startswith("https://"):
            msg = "agentCardUrl must be an HTTPS URL."
            raise ValueError(msg)
        return v


class UpdateAgentStatusRequest(BaseModel):
    """Request body for PUT /v1/registry/agents/{agentId}/status."""

    model_config = ConfigDict(populate_by_name=True)

    status: AgentStatus = Field(
        ...,
        description="Target lifecycle status.",
    )
    error_message: Optional[str] = Field(
        default=None,
        alias="errorMessage",
        description="Error description when transitioning to 'error' state.",
    )
    correlation_id: Optional[UUID] = Field(
        default=None,
        alias="correlationId",
        description="Correlation ID for this status change event.",
    )


class HeartbeatRequest(BaseModel):
    """Request body for POST /v1/registry/agents/{agentId}/heartbeat."""

    model_config = ConfigDict(populate_by_name=True)

    agent_id: UUID = Field(
        ...,
        alias="agentId",
        description="Agent identifier.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC time of heartbeat emission.",
    )
    cpu_usage_pct: Optional[float] = Field(
        default=None,
        alias="cpuUsagePct",
        ge=0,
        le=100,
        description="CPU usage percentage.",
    )
    memory_usage_mb: Optional[int] = Field(
        default=None,
        alias="memoryUsageMb",
        ge=0,
        description="Memory usage in MB.",
    )
    correlation_id: Optional[UUID] = Field(
        default=None,
        alias="correlationId",
        description="Correlation ID for tracing.",
    )


class AgentRegistrationResponse(BaseModel):
    """Response for agent registration and status endpoints."""

    model_config = ConfigDict(populate_by_name=True)

    agent_id: UUID = Field(..., alias="agentId")
    name: str
    version: str
    status: AgentStatus
    agent_card_url: str = Field(..., alias="agentCardUrl")
    container_image: Optional[str] = Field(default=None, alias="containerImage")
    resource_limits: Optional[ResourceLimits] = Field(
        default=None, alias="resourceLimits"
    )
    published_topics: list[str] = Field(default_factory=list, alias="publishedTopics")
    subscribed_topics: list[str] = Field(default_factory=list, alias="subscribedTopics")
    registered_at: datetime = Field(..., alias="registeredAt")
    updated_at: datetime = Field(..., alias="updatedAt")
    tags: Optional[dict[str, str]] = None


class AgentDetailResponse(AgentRegistrationResponse):
    """Response for GET /v1/registry/agents/{agentId} — includes cached card."""

    model_config = ConfigDict(populate_by_name=True)

    agent_card: Optional[AgentCard] = Field(
        default=None,
        alias="agentCard",
        description="Cached A2A v1.0 Agent Card.",
    )
    card_cached_at: Optional[datetime] = Field(
        default=None,
        alias="cardCachedAt",
        description="When the registry last refreshed the Agent Card cache.",
    )


class AgentListResponse(BaseModel):
    """Response for GET /v1/registry/agents — paginated agent list."""

    model_config = ConfigDict(populate_by_name=True)

    items: list[AgentRegistrationResponse] = Field(
        ...,
        description="List of agent registrations.",
    )
    total_count: int = Field(
        ...,
        alias="totalCount",
        description="Total number of agents matching the filter.",
    )
    continuation_token: Optional[str] = Field(
        default=None,
        alias="continuationToken",
        description="Token for next page; absent if no more results.",
    )


class ProblemDetails(BaseModel):
    """RFC 7807 Problem Details response."""

    type: str = Field(..., description="Problem type URI.")
    title: str = Field(..., description="Short human-readable summary.")
    status: int = Field(..., description="HTTP status code.")
    detail: Optional[str] = Field(
        default=None,
        description="Detailed human-readable explanation.",
    )
    instance: Optional[str] = Field(
        default=None,
        description="URI identifying the specific occurrence.",
    )
    correlation_id: Optional[UUID] = Field(
        default=None,
        alias="correlationId",
        description="Correlation ID for tracing.",
    )


class ValidationProblemDetails(ProblemDetails):
    """RFC 7807 Problem Details with validation errors."""

    errors: Optional[dict[str, list[str]]] = Field(
        default=None,
        description="Field-level validation errors.",
    )
