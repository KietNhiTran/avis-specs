"""Shared fixtures for stage-10-agent-registry tests."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from tests.helpers import SAMPLE_AGENT


# ── Mock repository ───────────────────────────────────────────────────────


@pytest.fixture()
def mock_repo() -> MagicMock:
    """Return a MagicMock that behaves like AgentRegistryRepository."""
    repo = MagicMock()
    repo.list_agents = AsyncMock(return_value=[SAMPLE_AGENT])
    repo.get_agent = AsyncMock(return_value=SAMPLE_AGENT)
    repo.create_agent = AsyncMock(return_value=SAMPLE_AGENT)
    repo.update_agent = AsyncMock(return_value=SAMPLE_AGENT)
    repo.record_heartbeat = AsyncMock(
        return_value=datetime.now(timezone.utc).isoformat()
    )
    repo.discover_agents = AsyncMock(return_value=[SAMPLE_AGENT])
    repo.check_connectivity = AsyncMock(return_value=True)
    return repo


# ── FastAPI test app ──────────────────────────────────────────────────────


@pytest.fixture()
def app(mock_repo: MagicMock) -> FastAPI:
    """Create a FastAPI app with dependency overrides pointing to mock_repo."""
    from app.routes import a2a as a2a_routes
    from app.routes import agents as agents_routes
    from app.routes import health as health_routes

    test_app = FastAPI()
    test_app.include_router(agents_routes.router)
    test_app.include_router(health_routes.router)
    test_app.include_router(a2a_routes.router)

    test_app.dependency_overrides[agents_routes.get_repository] = lambda: mock_repo
    test_app.dependency_overrides[health_routes.get_repository] = lambda: mock_repo
    test_app.dependency_overrides[a2a_routes.get_repository] = lambda: mock_repo

    return test_app


@pytest_asyncio.fixture()
async def client(app: FastAPI) -> AsyncClient:
    """Async HTTP client wired to the test app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
