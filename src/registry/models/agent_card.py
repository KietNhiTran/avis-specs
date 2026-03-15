"""AgentCard and related Pydantic models per A2A v1.0.

Task: T013 (Phase 2)

Models align with contracts/agent-card.schema.json.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


_SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)

_UUID_V4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)

_LOWERCASE_IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9-]*$")
"""Pattern for lowercase alphanumeric identifiers with hyphens (skill IDs and tags)."""


class AgentInterface(BaseModel):
    """A communication interface declared by an agent (A2A v1.0)."""

    model_config = ConfigDict(extra="forbid")

    type: str = Field(
        ...,
        description="Interface type: 'https' or 'azure-service-bus'.",
    )
    endpoint: str = Field(
        ...,
        description="Fully qualified URI for this interface.",
    )
    version: Optional[str] = Field(
        default=None,
        description="Interface protocol version.",
    )
    description: Optional[str] = Field(
        default=None,
        description="Human-readable description of this interface.",
    )

    @field_validator("type")
    @classmethod
    def _validate_type(cls, v: str) -> str:
        allowed = {"https", "azure-service-bus"}
        if v not in allowed:
            msg = f"Interface type must be one of {sorted(allowed)}, got '{v}'."
            raise ValueError(msg)
        return v


class AgentSkill(BaseModel):
    """A discrete capability provided by an agent (A2A v1.0)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Unique skill identifier within this agent.",
    )
    name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Human-readable skill name.",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="What the skill does.",
    )
    tags: list[str] = Field(
        ...,
        min_length=1,
        description="REQUIRED by A2A v1.0 — discovery and filtering tags.",
    )
    input_schema: Optional[dict[str, Any]] = Field(
        default=None,
        alias="inputSchema",
        description="JSON Schema for skill input data contract.",
    )
    output_schema: Optional[dict[str, Any]] = Field(
        default=None,
        alias="outputSchema",
        description="JSON Schema for skill output data contract.",
    )
    topic_name: Optional[str] = Field(
        default=None,
        alias="topicName",
        pattern=r"^[a-z][a-z0-9-]{0,49}$",
        description="Service Bus topic name associated with this skill.",
    )

    @field_validator("id")
    @classmethod
    def _validate_skill_id(cls, v: str) -> str:
        if not _LOWERCASE_IDENTIFIER_RE.match(v):
            msg = f"Skill id must be lowercase alphanumeric with hyphens, got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("tags")
    @classmethod
    def _validate_tags(cls, v: list[str]) -> list[str]:
        for tag in v:
            if not _LOWERCASE_IDENTIFIER_RE.match(tag):
                msg = f"Tag must match ^[a-z][a-z0-9-]*$, got '{tag}'."
                raise ValueError(msg)
        if len(v) != len(set(v)):
            msg = "Tags must be unique."
            raise ValueError(msg)
        return v


class SecuritySchemeDefinition(BaseModel):
    """Security scheme definition following OpenAPI 3.x model."""

    type: str = Field(
        ...,
        description="Security scheme type.",
    )
    description: Optional[str] = None
    scheme: Optional[str] = Field(
        default=None,
        description="For 'http' type: HTTP authentication scheme.",
    )
    bearer_format: Optional[str] = Field(
        default=None,
        alias="bearerFormat",
        description="For 'http bearer' type: format hint.",
    )
    in_: Optional[str] = Field(
        default=None,
        alias="in",
        description="For 'apiKey' type: location of the API key.",
    )
    name: Optional[str] = Field(
        default=None,
        description="For 'apiKey' type: name of the parameter.",
    )
    open_id_connect_url: Optional[str] = Field(
        default=None,
        alias="openIdConnectUrl",
        description="For 'openIdConnect' type: discovery document URL.",
    )
    flows: Optional[dict[str, Any]] = Field(
        default=None,
        description="For 'oauth2' type: OAuth 2.0 flow configurations.",
    )

    @field_validator("type")
    @classmethod
    def _validate_type(cls, v: str) -> str:
        allowed = {"http", "apiKey", "oauth2", "openIdConnect"}
        if v not in allowed:
            msg = f"Security scheme type must be one of {sorted(allowed)}, got '{v}'."
            raise ValueError(msg)
        return v


SecurityRequirement = dict[str, list[str]]
"""A2A v1.0 security requirement — maps scheme name to required scopes."""


class AgentCapabilities(BaseModel):
    """A2A v1.0 agent capabilities declaration."""

    model_config = ConfigDict(extra="forbid")

    push_notifications: bool = Field(
        default=False,
        alias="pushNotifications",
        description="Agent supports push notification callbacks.",
    )
    streaming: bool = Field(
        default=False,
        description="Agent supports streaming responses (SSE).",
    )
    state_transition_history: bool = Field(
        default=False,
        alias="stateTransitionHistory",
        description="Agent maintains task state transition history.",
    )


class AgentCardSignature(BaseModel):
    """Cryptographic signature for Agent Card integrity verification."""

    model_config = ConfigDict(extra="forbid")

    algorithm: str = Field(..., description="Signature algorithm (e.g., 'RS256').")
    key_id: str = Field(..., alias="keyId", description="Signing key identifier.")
    value: str = Field(..., description="Base64url-encoded signature value.")
    timestamp: Optional[str] = Field(
        default=None,
        description="UTC timestamp when signature was generated.",
    )


class AgentCard(BaseModel):
    """A2A v1.0 Agent Card.

    Served by each agent at /.well-known/agent-card.json.
    Registry validates submitted cards against this model.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    protocol_version: str = Field(
        ...,
        alias="protocolVersion",
        description="MUST be '1.0'.",
    )
    id: str = Field(
        ...,
        description="Globally unique agent identifier (UUID v4).",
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
    description: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Plain-text description of agent capabilities.",
    )
    supported_interfaces: list[AgentInterface] = Field(
        ...,
        alias="supportedInterfaces",
        min_length=1,
        description="Communication interfaces (at least one required).",
    )
    skills: list[AgentSkill] = Field(
        ...,
        description="Discrete capabilities this agent provides.",
    )
    security_schemes: dict[str, SecuritySchemeDefinition] = Field(
        ...,
        alias="securitySchemes",
        description="Security schemes (OpenAPI 3.x model).",
    )
    security: list[SecurityRequirement] = Field(
        ...,
        description="Security requirements callers must satisfy.",
    )
    capabilities: AgentCapabilities = Field(
        ...,
        description="A2A v1.0 protocol capabilities.",
    )
    signatures: Optional[list[AgentCardSignature]] = Field(
        default=None,
        description="Optional cryptographic signatures.",
    )
    preferred_transport: Optional[str] = Field(
        default="JSONRPC",
        alias="preferredTransport",
        description="Preferred transport protocol.",
    )
    supports_authenticated_extended_card: Optional[bool] = Field(
        default=False,
        alias="supportsAuthenticatedExtendedCard",
        description="Supports extended card for authenticated callers.",
    )
    metadata: Optional[dict[str, str]] = Field(
        default=None,
        description="Free-form metadata (keys prefixed with 'avis.').",
    )

    @field_validator("protocol_version")
    @classmethod
    def _validate_protocol_version(cls, v: str) -> str:
        if v != "1.0":
            msg = f"protocolVersion must be '1.0', got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("id")
    @classmethod
    def _validate_uuid(cls, v: str) -> str:
        if not _UUID_V4_RE.match(v):
            msg = f"id must be a valid UUID v4, got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("version")
    @classmethod
    def _validate_semver(cls, v: str) -> str:
        if not _SEMVER_RE.match(v):
            msg = f"version must follow SemVer, got '{v}'."
            raise ValueError(msg)
        return v

    @field_validator("security_schemes")
    @classmethod
    def _validate_has_schemes(cls, v: dict[str, SecuritySchemeDefinition]) -> dict[str, SecuritySchemeDefinition]:
        if not v:
            msg = "securitySchemes must contain at least one entry."
            raise ValueError(msg)
        return v
