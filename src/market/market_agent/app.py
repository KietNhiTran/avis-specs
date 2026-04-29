"""FastAPI application for the AVIS Market Intelligence Agent.

A2A-only architecture — the orchestrator communicates via A2A protocol.
Single stateless agent navigates the criteria→matching→consent flow using
conversation history (CosmosHistoryProvider) + external state machine
(matching records in Cosmos DB).

Endpoints:
  POST /a2a                            — A2A JSON-RPC (mounted sub-app)
  GET  /a2a/.well-known/agent-card.json — A2A agent card discovery
  GET  /healthz                        — liveness probe
  GET  /readyz                         — readiness probe (checks Cosmos DB)
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from a2a.types import AgentSkill
from fastapi import FastAPI, HTTPException
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from avis_shared.a2a_helpers import build_agent_card, mount_a2a
from market_agent.agent import build_agent
from market_agent.config import get_settings
from market_agent.models import AgentRegistryEntry
from market_agent.services.cosmos_service import CosmosService
from market_agent.telemetry import setup_telemetry
from market_agent.tools import init_tools

logger = logging.getLogger(__name__)

# Ensure agent logs are visible when running under uvicorn
logging.basicConfig(level=logging.INFO)
logging.getLogger("market_agent").setLevel(logging.DEBUG)
logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("azure.core").setLevel(logging.WARNING)

# Module-level singletons (initialised in lifespan)
_cosmos: CosmosService | None = None
_agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle for the Market Agent."""
    global _cosmos, _agent  # noqa: PLW0603

    settings = get_settings()

    # 1. Telemetry
    setup_telemetry()

    # 2. Cosmos DB service
    _cosmos = CosmosService()

    # 3. Wire tools
    init_tools(_cosmos)

    # 4. Build single stateless agent
    #    Conversation history via CosmosHistoryProvider provides multi-turn
    #    continuity. Matching records in Cosmos provide phase state.
    _agent = build_agent()

    # 5. Self-register in agent-registry
    _register_agent(settings, _cosmos)

    # 6. Mount A2A sub-application (shared helper)
    agent_card = build_agent_card(
        name=settings.agent_name,
        description="Market intelligence and buyer-seller matching with privacy-by-design consent flow.",
        version=settings.service_version,
        agent_endpoint=settings.agent_endpoint,
        default_port=8001,
        skills=[
            AgentSkill(
                id="market-matching",
                name="Market Intelligence & Matching",
                description="Analyze market prices and match farmers with buyers",
                tags=["market", "buyer-matching", "prices"],
            ),
        ],
    )
    mount_a2a(app, _agent, agent_card, service_tag="MARKET")

    logger.info("Market Agent started — %s", settings.agent_name)
    yield
    logger.info("Market Agent shutting down")


def _register_agent(settings, cosmos: CosmosService) -> None:
    """Upsert the agent card into Cosmos DB agent-registry."""
    now = datetime.now(timezone.utc).isoformat()
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        endpoint = f"https://{hostname}/a2a"
    elif settings.agent_endpoint:
        endpoint = settings.agent_endpoint.rstrip("/") + "/a2a"
    else:
        endpoint = ""

    entry = AgentRegistryEntry(
        id=settings.agent_id,
        agentId=settings.agent_id,
        name=settings.agent_name,
        description=(
            "Market intelligence agent with phase-aware buyer-matching. "
            "Collects farmer priorities via 5-criteria walkthrough, runs "
            "weighted buyer scoring, and manages bi-directional consent "
            "flow with privacy-by-design disclosure. A2A-only interface."
        ),
        version=settings.service_version,
        status="active",
        capabilities=[
            "price-analysis",
            "market-trends",
            "buyer-seller-matching",
            "consent-management",
        ],
        endpoint=endpoint,
        protocol="a2a",
        registeredAt=now,
        lastHeartbeat=now,
    )
    try:
        cosmos.register_agent(entry)
        logger.info("Agent registered: %s", settings.agent_id)
    except Exception:
        logger.warning("Agent self-registration failed — continuing", exc_info=True)


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AVIS Market Intelligence Agent",
    version="0.2.0",
    lifespan=lifespan,
)

FastAPIInstrumentor.instrument_app(app)


# ---------------------------------------------------------------------------
# Health probes
# ---------------------------------------------------------------------------

@app.get("/healthz")
async def healthz():
    """Liveness probe — always 200 if the process is running."""
    return {"status": "healthy"}


@app.get("/readyz")
async def readyz():
    """Readiness probe — checks Cosmos DB connectivity."""
    if _cosmos is None or not _cosmos.check_health():
        raise HTTPException(status_code=503, detail="Cosmos DB not ready")
    return {"status": "ready"}
