"""FastAPI application for the AVIS Orchestrator Agent.

Endpoints:
  POST /api/v1/conversation              — main farmer conversation entry point
  GET  /api/v1/conversation/{sessionId}  — conversation history
  GET  /api/v1/agents                    — registered agent listing
  GET  /healthz                          — liveness probe
  GET  /readyz                           — readiness probe

A2A endpoint:
  POST /a2a     — A2A JSON-RPC (mounted as sub-application)
  GET  /a2a/.well-known/agent-card.json  — A2A agent card discovery
"""
from __future__ import annotations

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from agent_framework import AgentSession
from agent_framework_a2a import A2AExecutor
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill
from fastapi import FastAPI, HTTPException
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from orchestrator_agent.agent import build_agent
from orchestrator_agent.config import get_settings
from orchestrator_agent.models import (
    AgentListResponse,
    AgentRegistryEntry,
    ConversationHistoryResponse,
    ConversationMetadata,
    ConversationRequest,
    ConversationResponse,
)
from orchestrator_agent.telemetry import setup_telemetry

logger = logging.getLogger(__name__)

# Module-level singletons (initialised in lifespan)
_agent = None
_cosmos_client = None


def _build_agent_card(settings) -> AgentCard:
    """Build the A2A agent card for discovery."""
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        base_url = f"https://{hostname}"
    elif settings.agent_endpoint:
        base_url = settings.agent_endpoint.rstrip("/")
    else:
        base_url = "http://localhost:8002"

    return AgentCard(
        name=settings.agent_name,
        description=(
            "Central orchestrator for AVIS — classifies farmer intents and "
            "routes to specialist climate, market, and agronomic agents."
        ),
        url=f"{base_url}/a2a",
        version=settings.service_version,
        skills=[
            AgentSkill(
                id="orchestrate",
                name="Orchestrate Farmer Query",
                description="Route farmer questions to the appropriate specialist agent",
            ),
        ],
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle for the Orchestrator Agent."""
    global _agent, _cosmos_client  # noqa: PLW0603

    settings = get_settings()

    # 1. Telemetry
    setup_telemetry()

    # 2. Build agent (wires A2A tools, RAG, history)
    _agent = build_agent()

    # 3. Cosmos DB client for agent registry reads
    if settings.cosmos_endpoint:
        try:
            from azure.cosmos import CosmosClient
            from azure.identity import DefaultAzureCredential

            _cosmos_client = CosmosClient(
                url=settings.cosmos_endpoint,
                credential=DefaultAzureCredential(),
            )
        except Exception:
            logger.warning("Cosmos client init failed — agent registry unavailable", exc_info=True)

    # 4. Self-register in agent-registry
    _register_agent(settings)

    # 5. Mount A2A sub-application
    agent_card = _build_agent_card(settings)
    executor = A2AExecutor(agent=_agent, stream=False)
    request_handler = DefaultRequestHandler(
        agent_executor=executor,
        task_store=InMemoryTaskStore(),
    )
    a2a_app = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )
    app.mount("/a2a", a2a_app.build())

    logger.info("Orchestrator Agent started — %s", settings.agent_name)
    yield
    logger.info("Orchestrator Agent shutting down")


def _resolve_endpoint(settings) -> str:
    """Derive the agent endpoint from Azure Container Apps runtime or config."""
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        return f"https://{hostname}/api/v1/conversation"
    if settings.agent_endpoint:
        base = settings.agent_endpoint.rstrip("/")
        return f"{base}/api/v1/conversation"
    return ""


def _register_agent(settings) -> None:
    """Upsert the agent card into Cosmos DB agent-registry."""
    if not _cosmos_client:
        logger.info("Skipping agent registration — no Cosmos client")
        return

    now = datetime.now(timezone.utc).isoformat()
    endpoint = _resolve_endpoint(settings)
    entry = AgentRegistryEntry(
        id=settings.agent_id,
        agentId=settings.agent_id,
        name=settings.agent_name,
        description=(
            "Central orchestrator — classifies farmer intents via LLM tool selection "
            "and routes to specialist agents via A2A protocol."
        ),
        version=settings.service_version,
        status="active",
        capabilities=[
            "intent-classification",
            "agent-routing",
            "conversation-management",
            "agronomic-fallback",
        ],
        endpoint=endpoint,
        protocol="a2a",
        registeredAt=now,
        lastHeartbeat=now,
    )
    try:
        db = _cosmos_client.get_database_client(settings.cosmos_database)
        container = db.get_container_client("agent-registry")
        container.upsert_item(entry.to_cosmos_dict())
        logger.info("Agent registered: %s", settings.agent_id)
    except Exception:
        logger.warning("Agent self-registration failed — continuing", exc_info=True)


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AVIS Orchestrator Agent",
    version="0.1.0",
    lifespan=lifespan,
)

FastAPIInstrumentor.instrument_app(app)


# ---------------------------------------------------------------------------
# POST /api/v1/conversation
# ---------------------------------------------------------------------------

@app.post("/api/v1/conversation", response_model=ConversationResponse)
async def conversation(request: ConversationRequest):
    """Main entry point — classify intent and route to specialist agents."""
    start = time.perf_counter()

    if _agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialised")

    # Build session with BOTH IDs for A2A session propagation
    session_id = request.session_id or str(uuid.uuid4())
    session = AgentSession(
        session_id=session_id,
        service_session_id=session_id,
    )

    try:
        result = await _agent.run(request.message, session=session)
    except Exception:
        logger.exception("Agent run failed for farmer %s", request.farmer_id)
        raise HTTPException(status_code=500, detail="Agent run failed")

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    # Extract text from agent response
    response_text = ""
    if hasattr(result, "text"):
        response_text = result.text or ""
    elif hasattr(result, "content"):
        response_text = str(result.content)
    else:
        response_text = str(result)

    return ConversationResponse(
        sessionId=session_id,
        farmerId=request.farmer_id,
        message=response_text,
        metadata=ConversationMetadata(processingTimeMs=elapsed_ms),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


# ---------------------------------------------------------------------------
# GET /api/v1/conversation/{sessionId}
# ---------------------------------------------------------------------------

@app.get("/api/v1/conversation/{session_id}", response_model=ConversationHistoryResponse)
async def get_conversation(session_id: str):
    """Retrieve conversation history for a session."""
    if not _cosmos_client:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    settings = get_settings()
    try:
        db = _cosmos_client.get_database_client(settings.cosmos_database)
        container = db.get_container_client(settings.cosmos_history_container)
        # CosmosHistoryProvider stores by session_id as partition key
        items = list(container.query_items(
            query="SELECT * FROM c WHERE c.sessionId = @sid ORDER BY c._ts",
            parameters=[{"name": "@sid", "value": session_id}],
            enable_cross_partition_query=True,
        ))
        return ConversationHistoryResponse(
            sessionId=session_id,
            messages=items,
        )
    except Exception:
        logger.exception("Failed to retrieve conversation %s", session_id)
        raise HTTPException(status_code=500, detail="Failed to retrieve conversation")


# ---------------------------------------------------------------------------
# GET /api/v1/agents
# ---------------------------------------------------------------------------

@app.get("/api/v1/agents", response_model=AgentListResponse)
async def list_agents():
    """List registered agents from the agent-registry."""
    if not _cosmos_client:
        raise HTTPException(status_code=503, detail="Cosmos DB not available")

    settings = get_settings()
    try:
        db = _cosmos_client.get_database_client(settings.cosmos_database)
        container = db.get_container_client("agent-registry")
        items = list(container.query_items(
            query="SELECT * FROM c WHERE c.status = 'active'",
            enable_cross_partition_query=True,
        ))
        return AgentListResponse(agents=items)
    except Exception:
        logger.exception("Failed to list agents")
        raise HTTPException(status_code=500, detail="Failed to list agents")


# ---------------------------------------------------------------------------
# Health probes
# ---------------------------------------------------------------------------

@app.get("/healthz")
async def healthz():
    """Liveness probe — always returns 200 if the process is running."""
    return {"status": "alive"}


@app.get("/readyz")
async def readyz():
    """Readiness probe — checks Cosmos DB and LLM connectivity."""
    checks: dict[str, str] = {}
    settings = get_settings()

    # Check agent initialised
    if _agent is None:
        checks["agent"] = "not initialised"
        raise HTTPException(status_code=503, detail=checks)
    checks["agent"] = "ok"

    # Check Cosmos DB
    if _cosmos_client:
        try:
            db = _cosmos_client.get_database_client(settings.cosmos_database)
            db.read()
            checks["cosmos"] = "ok"
        except Exception:
            checks["cosmos"] = "unreachable"
    else:
        checks["cosmos"] = "not configured"

    if any(v == "unreachable" for v in checks.values()):
        raise HTTPException(status_code=503, detail=checks)

    return {"status": "ready", "checks": checks}
