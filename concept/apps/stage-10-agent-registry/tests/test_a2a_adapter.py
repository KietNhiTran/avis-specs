"""Unit tests for app.a2a_adapter — translation from internal to A2A format."""

from __future__ import annotations

import pytest

from app.a2a_adapter import (
    A2AAgentCard,
    A2AAgentInterface,
    A2AAgentSkill,
    A2AProvider,
    to_a2a_agent_card,
)
from tests.helpers import SAMPLE_AGENT, SAMPLE_AGENT_MINIMAL, make_agent_card


class TestToA2AAgentCard:
    """to_a2a_agent_card() translation tests."""

    def test_basic_fields_are_mapped(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)

        assert card.name == SAMPLE_AGENT.name
        assert card.description == SAMPLE_AGENT.description
        assert card.version == SAMPLE_AGENT.version

    def test_endpoint_becomes_url_and_interface(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)

        assert card.url == SAMPLE_AGENT.endpoint
        assert len(card.supported_interfaces) == 1
        iface = card.supported_interfaces[0]
        assert isinstance(iface, A2AAgentInterface)
        assert iface.url == SAMPLE_AGENT.endpoint
        assert iface.protocol_binding == "jsonrpc-over-https"
        assert iface.protocol_version == "1.0"

    def test_capabilities_become_skills(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)

        assert len(card.skills) == len(SAMPLE_AGENT.capabilities)
        for skill, cap in zip(card.skills, SAMPLE_AGENT.capabilities):
            assert isinstance(skill, A2AAgentSkill)
            assert skill.id == cap
            assert skill.name == cap
            assert cap in skill.tags

    def test_provider_from_metadata(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)

        assert isinstance(card.provider, A2AProvider)
        assert card.provider.organization == "AVIS Platform"
        assert card.provider.url == "https://avis.example.com"

    def test_documentation_url_from_metadata(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)
        assert card.documentation_url == "https://docs.avis.example.com/climate"

    def test_default_input_output_modes(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)

        assert card.default_input_modes == ["application/json"]
        assert card.default_output_modes == ["application/json"]

    def test_capabilities_object_defaults(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)

        assert card.capabilities.streaming is False
        assert card.capabilities.push_notifications is False
        assert card.capabilities.extensions == []

    def test_minimal_agent_produces_valid_card(self) -> None:
        """An agent with no capabilities/endpoint/metadata still yields valid A2A."""
        card = to_a2a_agent_card(SAMPLE_AGENT_MINIMAL)

        assert card.name == "Minimal Agent"
        assert card.skills == []
        assert card.supported_interfaces == []
        assert card.provider.organization == "AVIS Platform"
        assert card.documentation_url is None
        assert card.icon_url is None

    def test_metadata_icon_url(self) -> None:
        agent = make_agent_card(
            agentId="icon-agent",
            metadata={"icon_url": "https://cdn.example.com/icon.png"},
        )
        card = to_a2a_agent_card(agent)
        assert card.icon_url == "https://cdn.example.com/icon.png"

    def test_return_type_is_a2a_model(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)
        assert isinstance(card, A2AAgentCard)


class TestA2AAgentCardSerialization:
    """Verify that the A2A model serializes with correct camelCase aliases."""

    def test_serialized_keys_use_aliases(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)
        data = card.model_dump(by_alias=True)

        assert "supportedInterfaces" in data
        assert "defaultInputModes" in data
        assert "defaultOutputModes" in data
        assert "securitySchemes" in data
        assert "documentationUrl" in data

        # Verify nested alias
        assert "protocolBinding" in data["supportedInterfaces"][0]
        assert "pushNotifications" in data["capabilities"]

    def test_json_round_trip(self) -> None:
        card = to_a2a_agent_card(SAMPLE_AGENT)
        json_str = card.model_dump_json(by_alias=True)
        restored = A2AAgentCard.model_validate_json(json_str)

        assert restored.name == card.name
        assert restored.version == card.version
        assert len(restored.skills) == len(card.skills)
