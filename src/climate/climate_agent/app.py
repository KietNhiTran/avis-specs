"""FastAPI application for the Climate Risk Alert Agent.

Endpoints:
  POST /api/v1/assess   — single-region risk assessment
  GET  /api/v1/alerts/{regionId} — recent alerts for a region
  POST /api/v1/scan     — multi-region scan
  GET  /healthz          — liveness probe
  GET  /readyz           — readiness probe (checks Cosmos DB)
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

from climate_agent.agent import build_agent
from climate_agent.config import get_settings
from climate_agent.models import (
    AgentRegistryEntry,
    AssessRequest,
    RiskAssessmentResponse,
    ScanRequest,
    ScanResponse,
    AssessmentMetadata,
)
from climate_agent.services.cosmos_service import CosmosService
from climate_agent.telemetry import setup_telemetry
from climate_agent.tools import init_tools
from avis_shared.a2a_helpers import build_agent_card, mount_a2a

logger = logging.getLogger(__name__)

# Ensure agent logs are visible when running under uvicorn
logging.basicConfig(level=logging.INFO)
logging.getLogger("climate_agent").setLevel(logging.DEBUG)
logging.getLogger("azure").setLevel(logging.WARNING)
logging.getLogger("azure.core").setLevel(logging.WARNING)

# Module-level singletons (initialised in lifespan)
_cosmos = None
_agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle for the Climate Agent."""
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

    # 5. Self-register in agent-registry
    _register_agent(settings, _cosmos)

    # 6. Mount A2A sub-application (shared helper)
    agent_card = build_agent_card(
        name=settings.agent_name,
        description="Climate risk assessment with severity-classified alerts and agronomic remediation.",
        version=settings.service_version,
        agent_endpoint=settings.agent_endpoint,
        default_port=8000,
        skills=[
            AgentSkill(
                id="climate-risk",
                name="Climate Risk Assessment",
                description="Assess climate risks for a farmer's region",
                tags=["climate", "weather", "risk-assessment"],
            ),
        ],
    )
    mount_a2a(app, _agent, agent_card, service_tag="CLIMATE")

    logger.info("Climate Agent started — %s", settings.agent_name)
    yield
    logger.info("Climate Agent shutting down")


def _resolve_endpoint(settings) -> str:
    """Derive the agent endpoint from Azure Container Apps runtime or config.

    Azure injects CONTAINER_APP_HOSTNAME into every container at runtime.
    Falls back to settings.agent_endpoint for local development.
    """
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        return f"https://{hostname}/api/v1/assess"
    if settings.agent_endpoint:
        base = settings.agent_endpoint.rstrip("/")
        return f"{base}/api/v1/assess"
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
            "Monitors weather data across regions and generates severity-classified "
            "alerts with agronomic remediation advice using RAG knowledge base."
        ),
        version=settings.service_version,
        status="active",
        capabilities=[
            "weather-monitoring",
            "climate-risk-assessment",
            "alert-generation",
            "agronomic-remediation",
        ],
        endpoint=endpoint,
        protocol="a2a",
        inputSchema={
            "type": "object",
            "properties": {
                "regionId": {"type": "string"},
                "farmerId": {"type": "string"},
            },
            "required": ["regionId"],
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
    title="AVIS Climate Risk Alert Agent",
    version="0.1.0",
    lifespan=lifespan,
)

FastAPIInstrumentor.instrument_app(app)


# ---------------------------------------------------------------------------
# POST /api/v1/assess
# ---------------------------------------------------------------------------

@app.post("/api/v1/assess", response_model=RiskAssessmentResponse)
async def assess(request: AssessRequest):
    """Run a climate risk assessment for a single farmer + region."""
    start = time.perf_counter()

    if _agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialised")

    prompt = (
        f"Assess climate risk for farmer '{request.farmer_id}' in region "
        f"'{request.region_id}'. Query weather data, classify severity, and if "
        f"hazards are found create an alert with RAG-grounded remediation. "
        f"For severity 3+ send a simulated SMS."
    )

    # Build a session so the HistoryProvider persists the conversation
    session_id = request.session_id or str(uuid.uuid4())
    session = AgentSession(session_id=session_id)

    logger.info(
        "[CLIMATE] ← REQUEST  farmer=%s region=%s session=%s prompt=%.200s",
        request.farmer_id, request.region_id, session_id, prompt,
    )

    try:
        result = await _agent.run(prompt, session=session)
    except Exception:
        logger.exception("Agent run failed for %s / %s", request.farmer_id, request.region_id)
        raise HTTPException(status_code=500, detail="Agent run failed")

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    # Parse agent output into structured response
    import json
    raw_content = result.content if hasattr(result, "content") else str(result)
    logger.info(
        "[CLIMATE] → RESPONSE farmer=%s region=%s elapsed=%dms raw=%.300s",
        request.farmer_id, request.region_id, elapsed_ms, str(raw_content).replace('\n', ' '),
    )
    try:
        data = json.loads(raw_content)
    except (json.JSONDecodeError, TypeError):
        data = {}

    # Normalise fields that may arrive as dicts/lists from the LLM
    remediation_raw = data.get("remediation", "")
    if not isinstance(remediation_raw, str):
        remediation_raw = json.dumps(remediation_raw, ensure_ascii=False)
    description_raw = data.get("description", "")
    if not isinstance(description_raw, str):
        description_raw = json.dumps(description_raw, ensure_ascii=False)

    response = RiskAssessmentResponse(
        alertId=data.get("alertId", ""),
        sessionId=session_id,
        regionId=data.get("regionId", request.region_id),
        farmerId=data.get("farmerId", request.farmer_id),
        severity=data.get("severity", 0),
        severityLabel=data.get("severityLabel", "None"),
        hazardType=data.get("hazardType", "none"),
        title=data.get("title", ""),
        description=description_raw,
        remediation=remediation_raw,
        sourceReferences=data.get("sourceReferences", []),
        smsPayload=data.get("smsPayload"),
        humanReviewRequired=data.get("humanReviewRequired", False),
        opsReviewFlag=data.get("opsReviewFlag", False),
        metadata=AssessmentMetadata(
            confidenceScore=data.get("confidenceScore", 0.0),
            llmTokensUsed=data.get("llmTokensUsed", 0),
            processingTimeMs=elapsed_ms,
        ),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    return response


# ---------------------------------------------------------------------------
# GET /api/v1/alerts/{regionId}
# ---------------------------------------------------------------------------

@app.get("/api/v1/alerts/{region_id}")
async def get_alerts(region_id: str, limit: int = 20):
    """Return recent alerts for a region."""
    if _cosmos is None:
        raise HTTPException(status_code=503, detail="Service not initialised")
    alerts = _cosmos.get_alerts_by_region(region_id, limit=limit)
    return {"regionId": region_id, "count": len(alerts), "alerts": alerts}


# ---------------------------------------------------------------------------
# POST /api/v1/scan
# ---------------------------------------------------------------------------

@app.post("/api/v1/scan", response_model=ScanResponse)
async def scan(request: ScanRequest):
    """Scan multiple regions for climate risks."""
    if _agent is None or _cosmos is None:
        raise HTTPException(status_code=503, detail="Agent not initialised")

    # Determine regions to scan
    region_ids = request.region_ids or _cosmos.get_all_region_ids()

    all_alerts: list[RiskAssessmentResponse] = []
    for region_id in region_ids:
        try:
            assess_req = AssessRequest(farmerId="system-scan", regionId=region_id)
            result = await assess(assess_req)
            if result.severity > 0:
                all_alerts.append(result)
        except Exception:
            logger.warning("Scan failed for region %s", region_id, exc_info=True)

    return ScanResponse(
        alertsCreated=len(all_alerts),
        regionsScanned=len(region_ids),
        alerts=all_alerts,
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
