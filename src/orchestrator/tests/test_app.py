"""Unit tests for the orchestrator FastAPI application."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def mock_agent_response():
    """Create a mock AgentResponse."""
    response = MagicMock()
    response.text = "Giá gạo Jasmine hôm nay là 10,500 VND/kg."
    response.content = "Giá gạo Jasmine hôm nay là 10,500 VND/kg."
    return response


@pytest.fixture
def patched_app(mock_agent_response):
    """Return the FastAPI app with mocked dependencies."""
    import orchestrator_agent.app as app_module

    # Patch module-level singletons
    app_module._agent = AsyncMock()
    app_module._agent.run = AsyncMock(return_value=mock_agent_response)

    # Mock Cosmos client — farmer profile lookup returns a test profile
    mock_cosmos = MagicMock()
    mock_container = MagicMock()
    mock_container.read_item.return_value = {
        "id": "farmer-001",
        "farmerId": "farmer-001",
        "name": "Test Farmer",
        "regionId": "VN-CT-codo",
        "location": {"description": "Cờ Đỏ, Cần Thơ"},
        "farms": [{
            "fields": [{
                "currentSeasonalField": {
                    "variety": "IR 50404",
                    "statusPhase": "dough",
                    "areaHectares": 0.6,
                    "expectedHarvestDate": "2026-05-08T00:00:00Z",
                }
            }]
        }],
    }
    mock_cosmos.get_database_client.return_value.get_container_client.return_value = mock_container
    app_module._cosmos_client = mock_cosmos

    return app_module.app


class TestHealthProbes:
    """Test health and readiness endpoints."""

    async def test_healthz(self, patched_app):
        """Liveness probe returns 200."""
        transport = ASGITransport(app=patched_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json()["status"] == "alive"

    async def test_readyz_no_agent(self):
        """Readiness probe returns 503 when agent not initialised."""
        import orchestrator_agent.app as app_module

        app_module._agent = None
        app_module._cosmos_client = None

        transport = ASGITransport(app=app_module.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/readyz")
        assert resp.status_code == 503


class TestConversationEndpoint:
    """Test POST /api/v1/conversation."""

    async def test_conversation_success(self, patched_app, mock_agent_response):
        """Successful conversation returns 200 with response."""
        transport = ASGITransport(app=patched_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/conversation",
                json={
                    "farmerId": "farmer-001",
                    "message": "Giá gạo hôm nay bao nhiêu?",
                },
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["farmerId"] == "farmer-001"
        assert body["message"] == mock_agent_response.text
        assert "sessionId" in body
        assert "correlationId" in body
        assert body["metadata"]["processingTimeMs"] >= 0

    async def test_conversation_with_session(self, patched_app):
        """Conversation with existing session ID preserves it."""
        transport = ASGITransport(app=patched_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/conversation",
                json={
                    "farmerId": "farmer-001",
                    "message": "test",
                    "sessionId": "my-session-123",
                },
            )
        assert resp.status_code == 200
        assert resp.json()["sessionId"] == "my-session-123"

    async def test_conversation_agent_not_ready(self):
        """Returns 503 when agent not initialised."""
        import orchestrator_agent.app as app_module

        app_module._agent = None

        transport = ASGITransport(app=app_module.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/conversation",
                json={
                    "farmerId": "farmer-001",
                    "message": "test",
                },
            )
        assert resp.status_code == 503

    async def test_conversation_agent_failure(self, patched_app):
        """Returns 500 when agent.run() raises an exception."""
        import orchestrator_agent.app as app_module

        app_module._agent.run = AsyncMock(side_effect=RuntimeError("LLM error"))

        transport = ASGITransport(app=patched_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/conversation",
                json={
                    "farmerId": "farmer-001",
                    "message": "test",
                },
            )
        assert resp.status_code == 500

    async def test_session_has_correct_id(self, patched_app):
        """Verify AgentSession is created with session_id (service_session_id managed by client)."""
        import orchestrator_agent.app as app_module

        captured_sessions = []
        original_run = app_module._agent.run

        async def capture_session(message, session=None):
            if session:
                captured_sessions.append(session)
            return await original_run(message, session=session)

        app_module._agent.run = capture_session

        transport = ASGITransport(app=patched_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/conversation",
                json={
                    "farmerId": "farmer-001",
                    "message": "test",
                    "sessionId": "test-session-xyz",
                },
            )
        assert resp.status_code == 200
        assert len(captured_sessions) == 1
        session = captured_sessions[0]
        assert session.session_id == "test-session-xyz"
        # service_session_id is managed by FoundryChatClient, not set manually
        assert session.service_session_id is None

    async def test_farmer_context_injected(self, patched_app):
        """Verify farmer profile context is prepended to the message sent to agent."""
        import orchestrator_agent.app as app_module

        captured_messages = []
        original_run = app_module._agent.run

        async def capture_message(message, session=None):
            captured_messages.append(message)
            return await original_run(message, session=session)

        app_module._agent.run = capture_message

        transport = ASGITransport(app=patched_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post(
                "/api/v1/conversation",
                json={
                    "farmerId": "farmer-001",
                    "message": "Giá lúa bao nhiêu?",
                },
            )
        assert len(captured_messages) == 1
        msg = captured_messages[0]
        assert "[Farmer Context]" in msg
        assert "farmer-001" in msg
        assert "VN-CT-codo" in msg
        assert "IR 50404" in msg
        assert "dough" in msg
        assert "[Farmer Message]" in msg
        assert "Giá lúa bao nhiêu?" in msg

    async def test_no_profile_sends_raw_message(self):
        """When farmer profile not found, send raw message without context."""
        import orchestrator_agent.app as app_module

        mock_response = MagicMock()
        mock_response.text = "Hello"
        app_module._agent = AsyncMock()
        app_module._agent.run = AsyncMock(return_value=mock_response)

        # Cosmos client raises exception for unknown farmer
        mock_cosmos = MagicMock()
        mock_cosmos.get_database_client.return_value \
            .get_container_client.return_value \
            .read_item.side_effect = Exception("Not found")
        app_module._cosmos_client = mock_cosmos

        captured_messages = []
        original_run = app_module._agent.run

        async def capture_message(message, session=None):
            captured_messages.append(message)
            return await original_run(message, session=session)

        app_module._agent.run = capture_message

        transport = ASGITransport(app=app_module.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/conversation",
                json={
                    "farmerId": "unknown-farmer",
                    "message": "hello",
                },
            )
        assert resp.status_code == 200
        assert len(captured_messages) == 1
        # Raw message without context prefix
        assert captured_messages[0] == "hello"


class TestAgentsEndpoint:
    """Test GET /api/v1/agents."""

    async def test_agents_no_cosmos(self):
        """Returns 503 when Cosmos client not available."""
        import orchestrator_agent.app as app_module

        app_module._agent = AsyncMock()
        app_module._cosmos_client = None

        transport = ASGITransport(app=app_module.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/v1/agents")
        assert resp.status_code == 503
