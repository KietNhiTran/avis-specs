"""HealthEvent Pydantic model.

Task: T017 (Phase 2)

Point-in-time health signal emitted by agents and platform components per
data-model.md.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class HealthStatus(str, Enum):
    """Agent health status for health events."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class HealthEvent(BaseModel):
    """Health signal emitted by each agent via heartbeat.

    Storage: Azure Monitor Custom Metrics + Log Analytics
    Retention: Log Analytics workspace (90 days default)
    """

    event_id: UUID = Field(
        ...,
        alias="eventId",
        description="Unique event ID.",
    )
    agent_id: UUID = Field(
        ...,
        alias="agentId",
        description="Agent emitting the event.",
    )
    agent_name: str = Field(
        ...,
        alias="agentName",
        description="Human-readable name (denormalised for log queries).",
    )
    status: HealthStatus = Field(
        ...,
        description="Health status at event time.",
    )
    cpu_usage_pct: Optional[float] = Field(
        default=None,
        alias="cpuUsagePct",
        ge=0,
        le=100,
        description="Container CPU utilisation at event time.",
    )
    memory_usage_mb: Optional[int] = Field(
        default=None,
        alias="memoryUsageMb",
        ge=0,
        description="Container memory usage in MB.",
    )
    error_message: Optional[str] = Field(
        default=None,
        alias="errorMessage",
        description="Present if status is 'error'.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC time of health signal.",
    )
    correlation_id: Optional[UUID] = Field(
        default=None,
        alias="correlationId",
        description="Correlation ID for tracing.",
    )
