"""FastAPI application for the AVIS Market Intelligence Agent.

A2A-only architecture — the orchestrator communicates via A2A protocol.
No direct REST endpoints for matching; the handoff workflow handles the
full conversation internally.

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

from agent_framework_a2a import A2AExecutor
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from fastapi import FastAPI, HTTPException
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from market_agent.config import get_settings
from market_agent.models import AgentRegistryEntry
from market_agent.services.cosmos_service import CosmosService
from market_agent.telemetry import setup_telemetry
from market_agent.tools import init_tools
from market_agent.workflow import build_market_workflow

logger = logging.getLogger(__name__)

# Ensure agent logs are visible when running under uvicorn
logging.basicConfig(level=logging.INFO)
logging.getLogger("market_agent").setLevel(logging.DEBUG)
logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("azure.core").setLevel(logging.WARNING)

# Module-level singletons (initialised in lifespan)
_cosmos: CosmosService | None = None
_agent = None


class _LoggingA2AExecutor(A2AExecutor):
    """A2A executor that parses context headers and logs A2A calls."""

    async def execute(self, context, event_queue) -> None:
        query = context.get_user_input() if context.message else ""
        if query:
            from avis_shared.context_header import agent_farmer_context, parse_context_header
            ctx, _ = parse_context_header(str(query))
            if ctx.farmer_id:
                agent_farmer_context.set(ctx)
                logger.info(
                    "[MARKET-A2A] ← RECEIVE  farmer=%s region=%s message=%.150s",
                    ctx.farmer_id, ctx.region_id, str(query)[:150].replace('\n', ' '),
                )
            else:
                logger.info("[MARKET-A2A] ← RECEIVE  message=%.200s", str(query)[:200].replace('\n', ' '))
        await super().execute(context, event_queue)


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

    # 4. Build handoff workflow and expose as agent
    workflow = build_market_workflow()
    _agent = workflow.as_agent(
        name=settings.agent_name,
        description="Market intelligence and buyer-seller matching workflow",
    )

    # 5. Self-register in agent-registry
    _register_agent(settings, _cosmos)

    # 6. Mount A2A sub-application
    agent_card = _build_agent_card(settings)
    executor = _LoggingA2AExecutor(agent=_agent, stream=False)
    request_handler = DefaultRequestHandler(
        agent_executor=executor,
        task_store=InMemoryTaskStore(),
    )
    a2a_app = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )
    app.mount("/a2a", a2a_app.build())

    logger.info("Market Agent started — %s", settings.agent_name)
    yield
    logger.info("Market Agent shutting down")


def _build_agent_card(settings) -> AgentCard:
    """Build the A2A agent card for discovery."""
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        base_url = f"https://{hostname}"
    elif settings.agent_endpoint:
        from urllib.parse import urlparse
        parsed = urlparse(settings.agent_endpoint)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
    else:
        base_url = "http://localhost:8001"

    return AgentCard(
        name=settings.agent_name,
        description=(
            "Market intelligence and buyer-seller matching with "
            "privacy-by-design consent flow."
        ),
        url=f"{base_url}/a2a",
        version=settings.service_version,
        capabilities=AgentCapabilities(),
        defaultInputModes=["text"],
        defaultOutputModes=["text"],
        skills=[
            AgentSkill(
                id="market-matching",
                name="Market Intelligence & Matching",
                description="Analyze market prices and match farmers with buyers",
                tags=["market", "buyer-matching", "prices"],
            ),
        ],
    )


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
            "Market intelligence agent using a 3-agent HandoffBuilder workflow "
            "(CriteriaAgent, MatchingAgent, ConsentAgent). Collects farmer "
            "priorities, runs weighted buyer scoring, and manages bi-directional "
            "consent flow with privacy-by-design disclosure. A2A-only interface."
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
