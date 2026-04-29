"""Shared test fixtures for the Dashboard test suite."""
from __future__ import annotations

from contextlib import asynccontextmanager
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def mock_cosmos():
    """Return a mock CosmosReader."""
    return MagicMock()


@pytest.fixture
def mock_appinsights():
    """Return a mock AppInsightsReader."""
    return MagicMock()


@pytest.fixture
def client(mock_cosmos, mock_appinsights):
    """Create a test client with mocked dependencies."""
    import dashboard_app.app as app_module

    @asynccontextmanager
    async def noop_lifespan(app):
        yield

    app_module.app.router.lifespan_context = noop_lifespan
    app_module._cosmos = mock_cosmos
    app_module._appinsights = mock_appinsights

    with TestClient(app_module.app) as tc:
        yield tc

    # Cleanup
    app_module._cosmos = None
    app_module._appinsights = None
