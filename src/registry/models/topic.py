"""Topic Pydantic model.

Task: T014 (Phase 2)

Named messaging channel on Azure Service Bus per data-model.md.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

_TOPIC_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,49}$")


class Topic(BaseModel):
    """Service Bus topic managed by the platform.

    Storage: Azure Table Storage
    Partition key: "TOPICS"
    Row key: topicName
    """

    topic_name: str = Field(
        ...,
        alias="topicName",
        min_length=1,
        max_length=50,
        description="Unique topic name on Service Bus namespace.",
    )
    description: Optional[str] = Field(
        default=None,
        description="Human-readable purpose.",
    )
    retention_hours: int = Field(
        default=72,
        alias="retentionHours",
        ge=1,
        le=336,
        description="Message retention in hours (default 72, max 336 = 14 days).",
    )
    max_size_mb: int = Field(
        default=1024,
        alias="maxSizeMb",
        description="Topic max size in MB.",
    )
    partition_count: int = Field(
        default=1,
        alias="partitionCount",
        ge=1,
        le=32,
        description="Number of Service Bus partitions (1 for ordering guarantees).",
    )
    owner_agent_id: UUID = Field(
        ...,
        alias="ownerAgentId",
        description="Agent that declared/owns this topic.",
    )
    created_at: datetime = Field(
        ...,
        alias="createdAt",
        description="Creation timestamp.",
    )
    alert_threshold_pct: int = Field(
        default=80,
        alias="alertThresholdPct",
        ge=1,
        le=100,
        description="Alert when utilisation >= this % (FR-009a).",
    )

    @field_validator("topic_name")
    @classmethod
    def _validate_topic_name(cls, v: str) -> str:
        if not _TOPIC_NAME_RE.match(v):
            msg = f"topicName must match ^[a-z][a-z0-9-]{{0,49}}$, got '{v}'."
            raise ValueError(msg)
        return v
