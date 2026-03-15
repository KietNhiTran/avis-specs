"""Agent and AgentStatus Pydantic models.

Task: T012 (Phase 2)

Defines the Agent entity with lifecycle state machine validation and all
fields from data-model.md.
"""

from __future__ import annotations

import re
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AgentStatus(str, Enum):
    """Agent lifecycle state.

    State machine transitions (data-model.md):
        pending  → starting, rejected
        starting → active, error
        active   → inactive, error
        inactive → active, error, stopped
        error    → active (recover), stopped
        stopped  → (terminal)
        rejected → (terminal)
    """

    PENDING = "pending"
    STARTING = "starting"
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    STOPPED = "stopped"
    REJECTED = "rejected"


# Valid state transitions per the data-model.md state machine
_VALID_TRANSITIONS: dict[AgentStatus, set[AgentStatus]] = {
    AgentStatus.PENDING: {AgentStatus.STARTING, AgentStatus.REJECTED},
    AgentStatus.STARTING: {AgentStatus.ACTIVE, AgentStatus.ERROR},
    AgentStatus.ACTIVE: {AgentStatus.INACTIVE, AgentStatus.ERROR},
    AgentStatus.INACTIVE: {AgentStatus.ACTIVE, AgentStatus.ERROR, AgentStatus.STOPPED},
    AgentStatus.ERROR: {AgentStatus.ACTIVE, AgentStatus.STOPPED},
    AgentStatus.STOPPED: set(),
    AgentStatus.REJECTED: set(),
}


def is_valid_transition(current: AgentStatus, target: AgentStatus) -> bool:
    """Check whether a state transition is allowed."""
    return target in _VALID_TRANSITIONS.get(current, set())


_SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)

_VALID_CPU_VALUES = {"0.25", "0.5", "0.75", "1.0", "1.25", "1.5", "1.75", "2.0"}


class Agent(BaseModel):
    """Agent entity — the central deployable unit.

    Storage: Azure Table Storage
    Partition key: agentId (UUID v4)
    Row key: "AGENT"
    """

    model_config = ConfigDict(use_enum_values=True)

    agent_id: UUID = Field(
        ...,
        alias="agentId",
        description="Globally unique agent identifier (UUID v4). Immutable once assigned.",
    )
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Human-readable agent name.",
    )
    version: str = Field(
        ...,
        description="Agent software version (SemVer).",
    )
    status: AgentStatus = Field(
        ...,
        description="Current lifecycle state.",
    )
    agent_card_url: str = Field(
        ...,
        alias="agentCardUrl",
        description="HTTPS URL to agent's /.well-known/agent-card.json endpoint.",
    )
    container_image: str = Field(
        ...,
        alias="containerImage",
        description="ACR image reference.",
    )
    resource_limits_cpu: str = Field(
        ...,
        alias="resourceLimitsCpu",
        description="ACA CPU limit.",
    )
    resource_limits_memory_mb: int = Field(
        ...,
        alias="resourceLimitsMemoryMb",
        description="ACA memory limit in MB.",
    )
    registered_at: datetime = Field(
        ...,
        alias="registeredAt",
        description="Timestamp when agent was first registered (ISO 8601 UTC).",
    )
    updated_at: datetime = Field(
        ...,
        alias="updatedAt",
        description="Last status change timestamp (ISO 8601 UTC).",
    )
    registered_by: str = Field(
        ...,
        alias="registeredBy",
        description="Entra ID object ID of registering principal.",
    )
    published_topics: list[str] = Field(
        default_factory=list,
        alias="publishedTopics",
        description="Service Bus topic names this agent publishes to.",
    )
    subscribed_topics: list[str] = Field(
        default_factory=list,
        alias="subscribedTopics",
        description="Service Bus topic names this agent subscribes to.",
    )
    tags: Optional[dict[str, str]] = Field(
        default=None,
        description="Arbitrary metadata.",
    )

    @field_validator("version")
    @classmethod
    def _validate_semver(cls, v: str) -> str:
        if not _SEMVER_RE.match(v):
            msg = f"Version '{v}' does not follow SemVer (MAJOR.MINOR.PATCH)."
            raise ValueError(msg)
        return v

    @field_validator("resource_limits_cpu")
    @classmethod
    def _validate_cpu(cls, v: str) -> str:
        if v not in _VALID_CPU_VALUES:
            msg = f"CPU limit '{v}' is not an ACA-supported value. Must be one of {sorted(_VALID_CPU_VALUES)}."
            raise ValueError(msg)
        return v

    @field_validator("agent_card_url")
    @classmethod
    def _validate_https_url(cls, v: str) -> str:
        if not v.startswith("https://"):
            msg = "agentCardUrl must be an HTTPS URL."
            raise ValueError(msg)
        return v
