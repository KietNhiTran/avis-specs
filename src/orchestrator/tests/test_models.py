"""Unit tests for orchestrator models."""
from __future__ import annotations


from orchestrator_agent.models import (
    ConversationMetadata,
    ConversationRequest,
    ConversationResponse,
    ConversationHistoryResponse,
    AgentListResponse,
)


class TestConversationRequest:
    """Test ConversationRequest model."""

    def test_create_with_alias(self):
        """Create request using camelCase aliases."""
        req = ConversationRequest(
            farmerId="farmer-001",
            message="Giá gạo hôm nay bao nhiêu?",
        )
        assert req.farmer_id == "farmer-001"
        assert req.message == "Giá gạo hôm nay bao nhiêu?"
        assert req.session_id is None

    def test_create_with_session(self):
        """Create request with existing session."""
        req = ConversationRequest(
            farmerId="farmer-001",
            message="test",
            sessionId="session-abc",
        )
        assert req.session_id == "session-abc"

    def test_serialize_by_alias(self):
        """Model serializes to camelCase."""
        req = ConversationRequest(
            farmerId="farmer-001",
            message="test",
        )
        data = req.model_dump(by_alias=True)
        assert "farmerId" in data
        assert "sessionId" in data


class TestConversationResponse:
    """Test ConversationResponse model."""

    def test_create_with_defaults(self):
        """Response creates with sensible defaults."""
        resp = ConversationResponse(
            sessionId="sess-001",
            farmerId="farmer-001",
            message="Hello!",
        )
        assert resp.session_id == "sess-001"
        assert resp.correlation_id  # auto-generated UUID
        assert resp.metadata.processing_time_ms == 0

    def test_metadata(self):
        """Metadata stores processing time."""
        meta = ConversationMetadata(processingTimeMs=150)
        assert meta.processing_time_ms == 150


class TestConversationHistoryResponse:
    """Test ConversationHistoryResponse model."""

    def test_empty_messages(self):
        """History response with no messages."""
        resp = ConversationHistoryResponse(sessionId="sess-001")
        assert resp.session_id == "sess-001"
        assert resp.messages == []


class TestAgentListResponse:
    """Test AgentListResponse model."""

    def test_empty_agents(self):
        """Agent list with no agents."""
        resp = AgentListResponse()
        assert resp.agents == []
