"""ConfigEntry and ConfigAuditEvent Pydantic models.

Task: T016 (Phase 2)

Hierarchical configuration and immutable audit trail per data-model.md.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ConfigScope(str, Enum):
    """Configuration scope levels (evaluated highest → lowest priority)."""

    VILLAGE = "village"
    REGION = "region"
    SYSTEM = "system"


class ConfigChangeType(str, Enum):
    """Type of configuration change for audit events."""

    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"


class ConfigEntry(BaseModel):
    """Hierarchical configuration key-value stored in Azure App Configuration.

    Key pattern: avis/{domain}/{key}
    Labels: village:{village-id} → region:{region-id} → system
    """

    key: str = Field(
        ...,
        description="Full key path (e.g., 'avis/messaging/retention-hours').",
    )
    scope: ConfigScope = Field(
        ...,
        description="Configuration scope: system, region, or village.",
    )
    scope_id: Optional[str] = Field(
        default=None,
        alias="scopeId",
        description="Region or village ID. Null for system scope.",
    )
    value: str = Field(
        ...,
        description="Configuration value (stored as string; agents parse to their types).",
    )
    content_type: Optional[str] = Field(
        default=None,
        alias="contentType",
        description="MIME type hint for parsing.",
    )
    last_modified_at: datetime = Field(
        ...,
        alias="lastModifiedAt",
        description="Last modification timestamp.",
    )
    version: str = Field(
        ...,
        description="Optimistic concurrency control via ETag.",
    )

    @field_validator("key")
    @classmethod
    def _validate_key_pattern(cls, v: str) -> str:
        if not v.startswith("avis/"):
            msg = f"Config key must start with 'avis/', got '{v}'."
            raise ValueError(msg)
        return v


class ConfigAuditEvent(BaseModel):
    """Immutable audit record for configuration changes (FR-012).

    Storage: Azure Table Storage (append-only)
    Partition key: key (config key path)
    Row key: timestamp (ISO 8601 UTC)
    """

    audit_id: UUID = Field(
        ...,
        alias="auditId",
        description="Unique event ID.",
    )
    key: str = Field(
        ...,
        description="Config key that was modified.",
    )
    scope: ConfigScope = Field(
        ...,
        description="Configuration scope.",
    )
    scope_id: Optional[str] = Field(
        default=None,
        alias="scopeId",
        description="Scope identifier if region or village.",
    )
    actor_identity: str = Field(
        ...,
        alias="actorIdentity",
        description="Entra ID object ID of actor who made the change.",
    )
    actor_display_name: Optional[str] = Field(
        default=None,
        alias="actorDisplayName",
        description="Human-readable identity for dashboards.",
    )
    old_value: Optional[str] = Field(
        default=None,
        alias="oldValue",
        description="Previous value. Null for first-time creation.",
    )
    new_value: Optional[str] = Field(
        default=None,
        alias="newValue",
        description="New value. Null for deletion.",
    )
    change_type: ConfigChangeType = Field(
        ...,
        alias="changeType",
        description="Type of change: created, updated, or deleted.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC time of change.",
    )
    correlation_id: Optional[UUID] = Field(
        default=None,
        alias="correlationId",
        description="Request correlation ID for tracing.",
    )
