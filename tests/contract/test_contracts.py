"""Contract validation tests for AVIS API specifications.

Task: T058 (Phase 8)

Validates:
- registry-api.yaml (OpenAPI 3.1) structure
- agent-card.schema.json (JSON Schema Draft 7)
- message-envelope.schema.json (JSON Schema Draft 7)
- Pydantic model compliance with JSON Schema contracts
"""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

import pytest

# Base directory for contract files
_CONTRACTS_DIR = Path(__file__).parent.parent.parent / "specs" / "001-platform-infra-runtime" / "contracts"


class TestAgentCardSchema:
    """Validate agent-card.schema.json structure and Pydantic compliance."""

    @pytest.fixture
    def schema(self) -> dict:
        schema_path = _CONTRACTS_DIR / "agent-card.schema.json"
        with open(schema_path) as f:
            return json.load(f)

    def test_schema_has_required_fields(self, schema: dict) -> None:
        """Schema must define required top-level fields."""
        assert "required" in schema
        required = schema["required"]
        expected = [
            "protocolVersion", "id", "name", "version",
            "description", "supportedInterfaces", "skills",
        ]
        for field in expected:
            assert field in required, f"Missing required field: {field}"

    def test_schema_has_properties(self, schema: dict) -> None:
        """Schema must define core properties."""
        props = schema.get("properties", {})
        expected_props = [
            "protocolVersion", "id", "name", "version",
            "description", "supportedInterfaces", "skills",
            "capabilities", "securitySchemes", "security",
        ]
        for prop in expected_props:
            assert prop in props, f"Missing property: {prop}"

    def test_pydantic_model_matches_schema(self, schema: dict) -> None:
        """AgentCard Pydantic model must validate against schema structure."""
        from registry.models.agent_card import AgentCard

        # Verify required fields exist as Pydantic model fields
        model_fields = set(AgentCard.model_fields.keys())
        schema_required = set(schema.get("required", []))

        # Map schema camelCase to Pydantic snake_case
        field_mapping = {
            "protocolVersion": "protocol_version",
            "supportedInterfaces": "supported_interfaces",
            "securitySchemes": "security_schemes",
        }

        for schema_field in schema_required:
            pydantic_field = field_mapping.get(schema_field, schema_field)
            assert pydantic_field in model_fields or schema_field in model_fields, (
                f"Schema required field '{schema_field}' not found in AgentCard model"
            )


class TestMessageEnvelopeSchema:
    """Validate message-envelope.schema.json structure."""

    @pytest.fixture
    def schema(self) -> dict:
        schema_path = _CONTRACTS_DIR / "message-envelope.schema.json"
        with open(schema_path) as f:
            return json.load(f)

    def test_schema_has_required_fields(self, schema: dict) -> None:
        """Schema must define required fields per spec."""
        required = schema.get("required", [])
        expected = [
            "protocolVersion", "messageId", "correlationId",
            "sourceAgentId", "targetTopic", "schemaVersion",
            "timestamp", "payload",
        ]
        for field in expected:
            assert field in required, f"Missing required field: {field}"

    def test_schema_supports_claim_check(self, schema: dict) -> None:
        """Schema must support claimCheckUri for large payloads."""
        props = schema.get("properties", {})
        assert "claimCheckUri" in props, "Missing claimCheckUri property"

    def test_pydantic_model_matches_schema(self, schema: dict) -> None:
        """MessageEnvelope model must validate against schema."""
        from registry.models.message_envelope import MessageEnvelope

        # Verify required fields exist
        model_fields = set(MessageEnvelope.model_fields.keys())
        expected_pydantic = {
            "protocol_version", "message_id", "correlation_id",
            "source_agent_id", "target_topic", "schema_version",
            "timestamp", "payload",
        }
        for field in expected_pydantic:
            assert field in model_fields, (
                f"Expected field '{field}' not in MessageEnvelope"
            )

    def test_valid_envelope_creation(self) -> None:
        """A valid envelope should be created without errors."""
        from registry.models.message_envelope import MessageEnvelope

        envelope = MessageEnvelope(
            protocolVersion="1.0",
            messageId=uuid4(),
            correlationId=uuid4(),
            sourceAgentId="test-agent",
            targetTopic="test-topic",
            schemaVersion="1.0.0",
            timestamp=datetime.now(timezone.utc),
            payload={"test": "data"},
        )
        assert envelope.source_agent_id == "test-agent"
        assert envelope.target_topic == "test-topic"


class TestRegistryApiYaml:
    """Validate registry-api.yaml OpenAPI spec structure."""

    @pytest.fixture
    def spec(self) -> dict:
        import yaml
        spec_path = _CONTRACTS_DIR / "registry-api.yaml"
        with open(spec_path) as f:
            return yaml.safe_load(f)

    def test_openapi_version(self, spec: dict) -> None:
        """Spec must be OpenAPI 3.1."""
        assert spec.get("openapi", "").startswith("3.1"), (
            "Expected OpenAPI 3.1.x"
        )

    def test_info_section(self, spec: dict) -> None:
        """Spec must have valid info section."""
        info = spec.get("info", {})
        assert "title" in info
        assert "version" in info

    def test_required_paths(self, spec: dict) -> None:
        """Spec must define all required API paths."""
        paths = spec.get("paths", {})
        expected_paths = [
            "/v1/registry/agents",
            "/.well-known/agent-card.json",
            "/health",
        ]
        for path in expected_paths:
            assert path in paths, f"Missing API path: {path}"

    def test_agent_registration_endpoint(self, spec: dict) -> None:
        """POST /v1/registry/agents must be defined."""
        paths = spec.get("paths", {})
        agents_path = paths.get("/v1/registry/agents", {})
        assert "post" in agents_path, "POST /v1/registry/agents not defined"
        assert "get" in agents_path, "GET /v1/registry/agents not defined"

    def test_components_schemas(self, spec: dict) -> None:
        """Spec must define required component schemas."""
        schemas = spec.get("components", {}).get("schemas", {})
        expected_schemas = [
            "AgentCard",
            "RegisterAgentRequest",
            "ProblemDetails",
        ]
        for schema_name in expected_schemas:
            assert schema_name in schemas, f"Missing schema: {schema_name}"
