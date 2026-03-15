"""MessageEnvelope, MessagePart, and PushNotificationConfig Pydantic models.

Task: T015 (Phase 2)

Models align with contracts/message-envelope.schema.json including all A2A
v1.0 fields.
"""

from __future__ import annotations

import re
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

_UUID_V4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)

_TOPIC_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,49}$")

_SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)


class TaskState(str, Enum):
    """A2A v1.0 task lifecycle states."""

    SUBMITTED = "TASK_STATE_SUBMITTED"
    WORKING = "TASK_STATE_WORKING"
    INPUT_REQUIRED = "TASK_STATE_INPUT_REQUIRED"
    COMPLETED = "TASK_STATE_COMPLETED"
    CANCELED = "TASK_STATE_CANCELED"
    FAILED = "TASK_STATE_FAILED"
    UNKNOWN = "TASK_STATE_UNKNOWN"
    REJECTED = "TASK_STATE_REJECTED"
    AUTH_REQUIRED = "TASK_STATE_AUTH_REQUIRED"


class MessageRole(str, Enum):
    """A2A v1.0 message role."""

    USER = "ROLE_USER"
    AGENT = "ROLE_AGENT"


class MessagePartType(str, Enum):
    """A2A v1.0 multi-part content type."""

    TEXT = "text"
    DATA = "data"
    FILE = "file"


class MessagePart(BaseModel):
    """A2A v1.0 multi-part message content block."""

    type: MessagePartType = Field(
        ...,
        description="Content type of this part.",
    )
    mime_type: Optional[str] = Field(
        default=None,
        alias="mimeType",
        description="MIME type of the part content.",
    )
    content: Any = Field(
        default=None,
        description="Part content (type-dependent: string, object, or file reference).",
    )
    metadata: Optional[dict[str, str]] = Field(
        default=None,
        description="Optional metadata for this part.",
    )


class PushNotificationAuthConfig(BaseModel):
    """Authentication configuration for push notification callback."""

    type: Optional[str] = Field(
        default=None,
        description="Authentication type for the callback.",
    )
    credentials: Optional[str] = Field(
        default=None,
        description="Reference to credentials in Key Vault.",
    )


class PushNotificationConfig(BaseModel):
    """A2A v1.0 push notification configuration."""

    callback_url: str = Field(
        ...,
        alias="callbackUrl",
        description="HTTPS URL for task state update callbacks.",
    )
    authentication: Optional[PushNotificationAuthConfig] = Field(
        default=None,
        description="Authentication for the callback URL.",
    )
    events: Optional[list[str]] = Field(
        default=None,
        description="Task state transitions to receive notifications for.",
    )

    @field_validator("callback_url")
    @classmethod
    def _validate_https(cls, v: str) -> str:
        if not v.startswith("https://"):
            msg = "callbackUrl must be an HTTPS URL."
            raise ValueError(msg)
        return v


class MessageEnvelope(BaseModel):
    """Standard AVIS platform message envelope for inter-agent communication.

    Storage: Azure Service Bus (in-flight + retention)
    """

    model_config = ConfigDict(populate_by_name=True)

    protocol_version: str = Field(
        ...,
        alias="protocolVersion",
        description="AVIS platform envelope version. MUST be '1.0'.",
    )
    message_id: UUID = Field(
        ...,
        alias="messageId",
        description="Unique message identifier (UUID v4).",
    )
    correlation_id: UUID = Field(
        ...,
        alias="correlationId",
        description="Distributed trace correlation identifier (UUID v4).",
    )
    source_agent_id: UUID = Field(
        ...,
        alias="sourceAgentId",
        description="Registry ID of the publishing agent (UUID v4).",
    )
    target_topic: str = Field(
        ...,
        alias="targetTopic",
        min_length=1,
        max_length=50,
        description="Service Bus topic name.",
    )
    schema_version: str = Field(
        ...,
        alias="schemaVersion",
        description="SemVer version of the payload schema.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC timestamp when the message was published.",
    )
    payload: dict[str, Any] = Field(
        ...,
        description="Agent-specific data contract payload.",
    )
    claim_check_uri: Optional[str] = Field(
        default=None,
        alias="claimCheckUri",
        description="OneLake URI for payloads exceeding 200 KB.",
    )
    reply_to_topic: Optional[str] = Field(
        default=None,
        alias="replyToTopic",
        pattern=r"^[a-z][a-z0-9-]{0,49}$",
        description="Topic for response messages in request-response patterns.",
    )
    session_id: Optional[str] = Field(
        default=None,
        alias="sessionId",
        max_length=128,
        description="Service Bus session ID for ordered delivery.",
    )
    dead_letter_reason: Optional[str] = Field(
        default=None,
        alias="deadLetterReason",
        max_length=500,
        description="Reason for dead-lettering (set by platform, not producers).",
    )
    task_state: Optional[TaskState] = Field(
        default=None,
        alias="taskState",
        description="A2A v1.0 task lifecycle state.",
    )
    context_id: Optional[UUID] = Field(
        default=None,
        alias="contextId",
        description="A2A v1.0 context identifier for message threading.",
    )
    role: Optional[MessageRole] = Field(
        default=None,
        description="A2A v1.0 message role (ROLE_USER or ROLE_AGENT).",
    )
    parts: Optional[list[MessagePart]] = Field(
        default=None,
        description="A2A v1.0 multi-part message content.",
    )
    push_notification_config: Optional[PushNotificationConfig] = Field(
        default=None,
        alias="pushNotificationConfig",
        description="A2A v1.0 push notification configuration.",
    )

    @field_validator("protocol_version")
    @classmethod
    def _validate_protocol_version(cls, v: str) -> str:
        if v != "1.0":
            msg = f"protocolVersion must be '1.0', got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("target_topic")
    @classmethod
    def _validate_target_topic(cls, v: str) -> str:
        if not _TOPIC_NAME_RE.match(v):
            msg = f"targetTopic must match ^[a-z][a-z0-9-]{{0,49}}$, got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("schema_version")
    @classmethod
    def _validate_semver(cls, v: str) -> str:
        if not _SEMVER_RE.match(v):
            msg = f"schemaVersion must follow SemVer, got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("claim_check_uri")
    @classmethod
    def _validate_claim_check(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.startswith("https://"):
            msg = "claimCheckUri must be an HTTPS URI."
            raise ValueError(msg)
        return v
