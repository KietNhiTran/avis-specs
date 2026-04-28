"""FastAPI application for the Market Intelligence Agent.

Endpoints:
  POST /api/v1/match                  — start or continue a matching session
  POST /api/v1/match/{matchId}/consent — process consent grant/denial
  GET  /api/v1/match/activity          — matching activity summary
  GET  /healthz                        — liveness probe
  GET  /readyz                         — readiness probe (checks Cosmos DB)
"""
from __future__ import annotations

import json
import logging
import os
import time
import traceback
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from agent_framework import AgentSession
from agent_framework_a2a import A2AExecutor
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from fastapi import FastAPI, HTTPException
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from market_agent.agent import build_agent
from market_agent.config import get_settings
from market_agent.models import (
    ActivityResponse,
    AgentRegistryEntry,
    ConsentRequest,
    ConsentResponse,
    ConsentStatus,
    MatchMetadata,
    MatchRequest,
    MatchResponse,
    MatchingRecord,
)
from market_agent.services.consent_machine import (
    InvalidTransitionError,
    advance_to_next_buyer,
    is_expired,
    transition,
)
from market_agent.services.cosmos_service import CosmosService
from market_agent.services.privacy_gate import gate_buyer_response
from market_agent.telemetry import setup_telemetry
from market_agent.tools import init_tools

logger = logging.getLogger(__name__)

# Ensure agent logs are visible when running under uvicorn
logging.basicConfig(level=logging.INFO)
logging.getLogger("market_agent").setLevel(logging.DEBUG)
logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("azure.core").setLevel(logging.WARNING)

# Module-level singletons (initialised in lifespan)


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

    # 4. Build agent
    _agent = build_agent()

    # 4a. Wrap agent.run for A2A logging
    _original_run = _agent.run

    async def _logged_run(message, **kwargs):
        # Parse and strip machine-parseable context header (injected by orchestrator)
        from avis_shared.context_header import agent_farmer_context, parse_context_header
        ctx, clean_message = parse_context_header(str(message))
        if ctx.farmer_id:
            agent_farmer_context.set(ctx)
            logger.info(
                "[MARKET-A2A] ← RECEIVE  farmer=%s region=%s message=%.150s",
                ctx.farmer_id, ctx.region_id, clean_message.replace('\n', ' '),
            )
        else:
            logger.info("[MARKET-A2A] ← RECEIVE  message=%.200s", str(message).replace('\n', ' '))
        result = await _original_run(message, **kwargs)
        out = result.text if hasattr(result, 'text') else str(result)
        logger.info("[MARKET-A2A] → REPLY    response=%.300s", out.replace('\n', ' '))
        return result

    _agent.run = _logged_run

    # 5. Self-register in agent-registry
    _register_agent(settings, _cosmos)

    # 6. Mount A2A sub-application for orchestrator communication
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

    logger.info("Market Agent started — %s", settings.agent_name)
    yield
    logger.info("Market Agent shutting down")


def _build_agent_card(settings) -> AgentCard:
    """Build the A2A agent card for discovery."""
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        base_url = f"https://{hostname}"
    elif settings.agent_endpoint:
        # Extract scheme://host:port — strip any API path suffix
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


def _resolve_endpoint(settings) -> str:
    """Derive the agent endpoint from Azure Container Apps runtime or config."""
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        return f"https://{hostname}/api/v1/match"
    if settings.agent_endpoint:
        base = settings.agent_endpoint.rstrip("/")
        return f"{base}/api/v1/match"
    return ""


def _register_agent(settings, cosmos: CosmosService) -> None:
    """Upsert the agent card into Cosmos DB agent-registry."""
    now = datetime.now(timezone.utc).isoformat()
    endpoint = _resolve_endpoint(settings)
    entry = AgentRegistryEntry(
        id=settings.agent_id,
        agentId=settings.agent_id,
        name=settings.agent_name,
        description=(
            "Analyses agricultural market prices, identifies trends, and provides "
            "buyer-seller matching with privacy-by-design consent flow."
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
        inputSchema={
            "type": "object",
            "properties": {
                "farmerId": {"type": "string"},
                "regionId": {"type": "string"},
                "message": {"type": "string"},
            },
            "required": ["farmerId", "regionId"],
        },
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
    version="0.1.0",
    lifespan=lifespan,
)

FastAPIInstrumentor.instrument_app(app)


# ---------------------------------------------------------------------------
# POST /api/v1/match
# ---------------------------------------------------------------------------

@app.post("/api/v1/match", response_model=MatchResponse)
async def match(request: MatchRequest):
    """Start or continue a buyer-seller matching session."""
    start = time.perf_counter()

    if _agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialised")

    prompt = (
        f"Help farmer '{request.farmer_id}' in region '{request.region_id}' "
        f"find the best buyer match for their rice."
    )
    if request.message:
        prompt = (
            f"Farmer '{request.farmer_id}' in region '{request.region_id}' says: "
            f"{request.message}"
        )

    session_id = request.session_id or str(uuid.uuid4())
    session = AgentSession(session_id=session_id)

    logger.info(
        "[MARKET] ← REQUEST  farmer=%s region=%s session=%s prompt=%.200s",
        request.farmer_id, request.region_id, session_id, prompt,
    )

    try:
        result = await _agent.run(prompt, session=session)
    except Exception as exc:
        traceback.print_exc()
        logger.exception(
            "Agent run failed for %s / %s",
            request.farmer_id,
            request.region_id,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Agent run failed: {type(exc).__name__}: {exc}",
        )

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    # Parse agent output into structured response
    raw_content = result.content if hasattr(result, "content") else str(result)
    logger.info(
        "[MARKET] → RESPONSE farmer=%s region=%s elapsed=%dms raw=%.300s",
        request.farmer_id, request.region_id, elapsed_ms, str(raw_content).replace('\n', ' '),
    )

    try:
        data = json.loads(raw_content)
    except (json.JSONDecodeError, TypeError) as parse_err:
        logger.warning("[MARKET] JSON parse failed: %s", parse_err)
        data = {}

    try:
        message_raw = data.get("message", "")
        if not isinstance(message_raw, str):
            message_raw = json.dumps(message_raw, ensure_ascii=False)

        # Normalise fields the LLM may return in unexpected shapes
        ranked = data.get("rankedBuyers") or []

        market_ctx = data.get("marketContext")
        if market_ctx and not isinstance(market_ctx, str):
            market_ctx = json.dumps(market_ctx, ensure_ascii=False)

        source_refs_raw = data.get("sourceReferences") or []
        source_refs = [
            r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
            for r in source_refs_raw
        ]

        response = MatchResponse(
            sessionId=session_id,
            matchId=data.get("matchId"),
            farmerId=data.get("farmerId", request.farmer_id),
            regionId=data.get("regionId", request.region_id),
            consentStatus=data.get("consentStatus"),
            message=message_raw,
            rankedBuyers=ranked,
            marketContext=market_ctx,
            sourceReferences=source_refs,
            metadata=MatchMetadata(
                confidenceScore=data.get("confidenceScore", 0.0),
                llmTokensUsed=data.get("llmTokensUsed", 0),
                processingTimeMs=elapsed_ms,
            ),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        return response
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Response build failed: {type(exc).__name__}: {exc}",
        )


# ---------------------------------------------------------------------------
# POST /api/v1/match/{matchId}/consent
# ---------------------------------------------------------------------------

@app.post("/api/v1/match/{match_id}/consent", response_model=ConsentResponse)
async def process_consent(match_id: str, request: ConsentRequest):
    """Process buyer's consent response for a matching record.

    In production, this endpoint is called by the buyer's mobile app or
    SMS gateway when the buyer responds to a consent request.
    For MVP demo, the demo app calls this after a simulated delay.
    """
    if _cosmos is None:
        raise HTTPException(status_code=503, detail="Service not initialised")

    record_dict = _cosmos.get_matching_record(match_id)
    if not record_dict:
        raise HTTPException(status_code=404, detail=f"Match {match_id} not found")

    record = MatchingRecord(**record_dict)

    # Check for expiry first
    settings = get_settings()
    if is_expired(record, expiry_hours=settings.consent_expiry_hours):
        record = transition(record, ConsentStatus.EXPIRED, reason="24-hour timeout")
        record = advance_to_next_buyer(record)
        _cosmos.update_matching_record(record)
        return ConsentResponse(
            matchId=match_id,
            consentStatus=record.consent_status,
            message="Previous consent request expired. Advanced to next buyer.",
        )

    try:
        if request.action == "grant":
            record = transition(
                record, ConsentStatus.CONSENT_GRANTED, reason="buyer granted consent"
            )
            record = transition(
                record, ConsentStatus.DISCLOSED, reason="auto-disclose after buyer consent"
            )
        elif request.action == "deny":
            record = transition(
                record, ConsentStatus.CONSENT_DENIED, reason="buyer denied consent"
            )
            record = advance_to_next_buyer(record)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid action: {request.action}. Use 'grant' or 'deny'.",
            )
    except InvalidTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    _cosmos.update_matching_record(record)

    # If disclosed, include full buyer details
    buyer_details = None
    if record.consent_status == ConsentStatus.DISCLOSED.value:
        buyer = _cosmos.get_buyer_profile(record.buyer_id)
        if buyer:
            buyer_details = gate_buyer_response(buyer, record.consent_status)

    return ConsentResponse(
        matchId=match_id,
        consentStatus=record.consent_status,
        message=(
            "Buyer contact information disclosed."
            if buyer_details
            else "Consent processed."
        ),
        buyerDetails=buyer_details,
    )


# ---------------------------------------------------------------------------
# GET /api/v1/match/activity
# ---------------------------------------------------------------------------

@app.get("/api/v1/match/activity", response_model=ActivityResponse)
async def match_activity():
    """Return a summary of recent matching activity."""
    if _cosmos is None:
        raise HTTPException(status_code=503, detail="Service not initialised")

    activity = _cosmos.get_recent_activity()
    return ActivityResponse(
        activeSessions=activity.get("activeSessions", 0),
        consentPending=activity.get("consentPending", 0),
        completedMatches=activity.get("completedMatches", 0),
    )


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
