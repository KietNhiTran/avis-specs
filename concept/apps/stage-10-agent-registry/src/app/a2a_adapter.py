"""A2A protocol adapter — translates internal AgentCard to A2A-compliant format.

This module provides a thin wrapper that converts the internal (proprietary)
agent card representation into the shape mandated by the A2A Protocol v1.0
specification (https://a2a-protocol.org/latest/specification/).

Internal routes and storage remain unchanged; only the A2A-facing endpoints
use these models.

See: docs/decisions/2026-04-01-a2a-wrapper-over-full-compliance.md
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models import AgentCard


# ── A2A-compliant Pydantic models ──────────────────────────────────────────


class A2AProvider(BaseModel):
    """Organization that hosts the agent (A2A §5.3)."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    organization: str = Field(..., alias="organization")
    url: str = Field("", alias="url")


class A2AAgentSkill(BaseModel):
    """A discrete capability exposed by an agent (A2A §5.6)."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    id: str = Field(..., alias="id")
    name: str = Field(..., alias="name")
    description: str = Field("", alias="description")
    tags: list[str] = Field(default_factory=list, alias="tags")
    examples: list[str] = Field(default_factory=list, alias="examples")
    input_modes: list[str] = Field(
        default_factory=lambda: ["application/json"],
        alias="inputModes",
    )
    output_modes: list[str] = Field(
        default_factory=lambda: ["application/json"],
        alias="outputModes",
    )


class A2AAgentCapabilities(BaseModel):
    """Agent runtime capabilities (A2A §5.5)."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    streaming: bool = Field(False, alias="streaming")
    push_notifications: bool = Field(False, alias="pushNotifications")
    extensions: list[str] = Field(default_factory=list, alias="extensions")


class A2AAgentInterface(BaseModel):
    """Network interface for reaching the agent (A2A §5.4)."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    url: str = Field(..., alias="url")
    protocol_binding: str = Field("jsonrpc-over-https", alias="protocolBinding")
    protocol_version: str = Field("1.0", alias="protocolVersion")


class A2AAgentCard(BaseModel):
    """Full A2A-compliant agent card (A2A §5.2).

    This is the shape served at ``/.well-known/agent-card.json`` and
    ``/agents/{agent_id}/a2a-card``.
    """

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    name: str = Field(..., alias="name")
    description: str = Field("", alias="description")
    version: str = Field("1.0.0", alias="version")
    url: str = Field("", alias="url")
    documentation_url: str | None = Field(None, alias="documentationUrl")
    icon_url: str | None = Field(None, alias="iconUrl")
    provider: A2AProvider = Field(
        default_factory=lambda: A2AProvider(organization="AVIS Platform"),
        alias="provider",
    )
    supported_interfaces: list[A2AAgentInterface] = Field(
        default_factory=list,
        alias="supportedInterfaces",
    )
    capabilities: A2AAgentCapabilities = Field(
        default_factory=A2AAgentCapabilities,
        alias="capabilities",
    )
    skills: list[A2AAgentSkill] = Field(default_factory=list, alias="skills")
    default_input_modes: list[str] = Field(
        default_factory=lambda: ["application/json"],
        alias="defaultInputModes",
    )
    default_output_modes: list[str] = Field(
        default_factory=lambda: ["application/json"],
        alias="defaultOutputModes",
    )
    security_schemes: dict[str, Any] = Field(
        default_factory=dict, alias="securitySchemes",
    )


# ── Translation logic ──────────────────────────────────────────────────────


def to_a2a_agent_card(agent: AgentCard) -> A2AAgentCard:
    """Convert an internal *AgentCard* to an *A2AAgentCard*.

    Mapping strategy
    ----------------
    * ``capabilities`` (list[str]) → ``skills`` (each capability becomes
      a skill with ``id = name = capability``).
    * ``endpoint`` → ``supportedInterfaces[0].url`` and top-level ``url``.
    * ``metadata`` → cherry-picked into ``provider``, ``documentationUrl``,
      ``iconUrl`` when the corresponding keys exist.
    * Fields with no internal counterpart (``streaming``, ``pushNotifications``)
      default to ``False``.
    """
    # Build skills from flat capabilities list
    skills = [
        A2AAgentSkill(id=cap, name=cap, description=cap, tags=[cap])
        for cap in agent.capabilities
    ]

    # Build interface from endpoint
    interfaces: list[A2AAgentInterface] = []
    if agent.endpoint:
        interfaces.append(
            A2AAgentInterface(url=agent.endpoint),
        )

    # Extract optional metadata overrides
    meta = agent.metadata or {}
    provider_org = str(meta.get("provider_organization", "AVIS Platform"))
    provider_url = str(meta.get("provider_url", ""))
    doc_url = meta.get("documentationUrl") or meta.get("documentation_url")
    icon_url = meta.get("iconUrl") or meta.get("icon_url")

    return A2AAgentCard(
        name=agent.name,
        description=agent.description,
        version=agent.version,
        url=agent.endpoint,
        documentationUrl=str(doc_url) if doc_url else None,
        iconUrl=str(icon_url) if icon_url else None,
        provider=A2AProvider(organization=provider_org, url=provider_url),
        supportedInterfaces=interfaces,
        capabilities=A2AAgentCapabilities(),
        skills=skills,
        defaultInputModes=["application/json"],
        defaultOutputModes=["application/json"],
    )
