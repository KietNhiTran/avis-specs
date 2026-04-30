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
from a2a.types import AgentSkill
from fastapi import FastAPI, HTTPException
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from avis_shared.a2a_helpers import build_agent_card, mount_a2a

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

# Ensure orchestrator logs are visible when running under uvicorn
logging.basicConfig(level=logging.INFO)
logging.getLogger("orchestrator_agent").setLevel(logging.DEBUG)
logging.getLogger("agent_framework").setLevel(logging.DEBUG)
logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("azure.core").setLevel(logging.WARNING)

# Module-level singletons (initialised in lifespan)
_agent = None
_cosmos_client = None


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

    # 5. Mount A2A sub-application (shared helper)
    agent_card = build_agent_card(
        name=settings.agent_name,
        description="Central orchestrator — classifies farmer intents and routes to specialist agents.",
        version=settings.service_version,
        agent_endpoint=settings.agent_endpoint,
        default_port=8002,
        skills=[
            AgentSkill(
                id="orchestrate",
                name="Orchestrate Farmer Query",
                description="Route farmer questions to the appropriate specialist agent",
                tags=["orchestration", "intent-routing"],
            ),
        ],
    )
    mount_a2a(app, _agent, agent_card, service_tag="ORCHESTRATOR")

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
# Farmer profile lookup
# ---------------------------------------------------------------------------

def _lookup_farmer_profile(farmer_id: str) -> dict | None:
    """Fetch a farmer profile from Cosmos DB farmer-profiles container."""
    if not _cosmos_client:
        return None
    settings = get_settings()
    try:
        db = _cosmos_client.get_database_client(settings.cosmos_database)
        container = db.get_container_client("farmer-profiles")
        return container.read_item(item=farmer_id, partition_key=farmer_id)
    except Exception:
        logger.debug("Farmer profile not found: %s", farmer_id)
        return None


def _build_farmer_context(profile: dict) -> tuple[str, str]:
    """Build farmer context: returns (a2a_header, llm_context_block).

    Returns (context_dict, farmer_name, crops_str).
    context_dict: structured dict for A2A metadata injection
    """
    name = profile.get("name", "Unknown")
    region_id = profile.get("regionId", "unknown")
    farmer_id = profile.get("farmerId", profile.get("id", "unknown"))

    # Extract active crops from farms → fields → currentSeasonalField
    crops = []
    for farm in profile.get("farms", []):
        for field in farm.get("fields", []):
            sf = field.get("currentSeasonalField") or {}
            variety = sf.get("variety")
            if not variety:
                continue
            phase = sf.get("statusPhase", "unknown")
            area = sf.get("areaHectares", "?")
            harvest = sf.get("expectedHarvestDate", "")
            harvest_str = harvest[:10] if harvest else "TBD"
            crops.append(f"{variety} ({phase}, {area} ha, harvest {harvest_str})")

    crops_str = " | ".join(crops) if crops else "No active crops"

    # Structured context dict for A2A metadata (replaces text header)
    context_dict = {
        "farmer_id": farmer_id,
        "region_id": region_id,
        "farmer_name": name,
        "crops": crops_str,
    }

    return context_dict, name, crops_str


# ---------------------------------------------------------------------------
# POST /api/v1/conversation
# ---------------------------------------------------------------------------

@app.post("/api/v1/conversation", response_model=ConversationResponse)
async def conversation(request: ConversationRequest):
    """Main entry point — classify intent and route to specialist agents."""
    start = time.perf_counter()

    if _agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialised")

    # Generate correlation_id for this turn (flows through A2A metadata → logs)
    correlation_id = str(uuid.uuid4())

    # Build session — service_session_id is managed by FoundryChatClient
    # (it stores the resp_ ID from the Responses API automatically)
    session_id = request.session_id or str(uuid.uuid4())
    session = AgentSession(
        session_id=session_id,
    )

    # Enrich message with farmer context from Cosmos DB
    enriched_message = request.message
    farmer_profile = _lookup_farmer_profile(request.farmer_id)
    if farmer_profile:
        context_dict, farmer_name, crops_str = _build_farmer_context(farmer_profile)
        context_dict["correlation_id"] = correlation_id
        context_dict["session_id"] = session_id  # stable A2A context_id for specialist history
        # Include farmer info inline for the orchestrator LLM
        enriched_message = (
            f"Farmer {farmer_name} ({request.farmer_id}), "
            f"crops: {crops_str}. "
            f"Message: {request.message}"
        )
        # Set ContextVar so MetadataA2AAgent injects structured context
        # as A2A message metadata (not text) for specialist agents
        from orchestrator_agent.agent import farmer_context_var
        farmer_context_var.set(context_dict)
        logger.info(
            "[ORCHESTRATOR] Farmer context set: %s",
            {k: v[:50] if isinstance(v, str) else v for k, v in context_dict.items()},
        )
    else:
        logger.info("No farmer profile found for %s — sending raw message", request.farmer_id)
        # Still propagate correlation_id and session_id even without farmer profile
        from orchestrator_agent.agent import farmer_context_var
        farmer_context_var.set({
            "correlation_id": correlation_id,
            "session_id": session_id,
        })

    logger.info(
        "[ORCHESTRATOR] ← REQUEST  farmer=%s session=%s corr=%s message=%.200s",
        request.farmer_id, session_id, correlation_id,
        enriched_message.replace('\n', ' | '),
    )

    try:
        result = await _agent.run(enriched_message, session=session)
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

    logger.info(
        "[ORCHESTRATOR] → RESPONSE farmer=%s session=%s elapsed=%dms response=%.300s",
        request.farmer_id, session_id, elapsed_ms, response_text.replace('\n', ' '),
    )

    return ConversationResponse(
        correlationId=correlation_id,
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
