"""Pydantic models for dashboard API responses.

All models are read-only views — the dashboard does not write
business data, only reads from Cosmos DB and App Insights.
The sole write operation is updating alert review status.
"""

from typing import Literal
from pydantic import BaseModel, Field


# ── System Health ──────────────────────────────────────────────────


class ServiceHealth(BaseModel):
    """Health status for a single container app service."""

    name: str = ""
    total_requests: int = 0
    failed_requests: int = 0
    error_rate: float = 0.0
    avg_duration_ms: float = 0.0
    p95_duration_ms: float = 0.0


class SystemHealthSummary(BaseModel):
    """Aggregated system health across all container apps."""

    total_requests: int = 0
    failed_requests: int = 0
    error_rate: float = 0.0
    services: list[ServiceHealth] = []
    timespan_hours: int = 1


# ── Agent Registry ─────────────────────────────────────────────────


class AgentSummary(BaseModel):
    """Summary of a registered agent from the Agent Registry."""

    agent_id: str = Field(default="", alias="agentId")
    name: str = ""
    status: str = ""
    capabilities: list[str] = []
    last_heartbeat: str | None = Field(default=None, alias="lastHeartbeat")
    endpoint: str = ""

    model_config = {"populate_by_name": True}


# ── Climate Alerts ─────────────────────────────────────────────────


class AlertRecord(BaseModel):
    """Climate alert record for dashboard display."""

    id: str = ""
    region_id: str = Field(default="", alias="regionId")
    severity: str = ""
    risk_type: str = Field(default="", alias="riskType")
    summary: str = ""
    remediation: str = ""
    farmer_id: str = Field(default="", alias="farmerId")
    review_required: bool = Field(default=False, alias="reviewRequired")
    review_status: str = Field(default="pending", alias="reviewStatus")
    review_notes: str = Field(default="", alias="reviewNotes")
    created_at: str = Field(default="", alias="createdAt")

    model_config = {"populate_by_name": True}


class AlertReviewUpdate(BaseModel):
    """Request body for updating alert review status."""

    review_status: Literal["reviewed", "dismissed", "escalated"] = Field(
        description="New review status — must be one of: reviewed, dismissed, escalated"
    )
    review_notes: str = Field(
        default="",
        max_length=1000,
        description="Optional reviewer notes",
    )


class AlertsSummary(BaseModel):
    """Aggregated alert statistics."""

    total: int = 0
    by_severity: dict[str, int] = {}
    pending_review: int = 0


# ── Conversations ──────────────────────────────────────────────────


class ConversationMetadata(BaseModel):
    """Conversation metadata — NO content displayed for privacy."""

    id: str = ""
    farmer_id: str = Field(default="", alias="farmerId")
    session_id: str = Field(default="", alias="sessionId")
    started_at: str = Field(default="", alias="startedAt")
    turn_count: int = Field(default=0, alias="turnCount")
    agents_invoked: list[str] = Field(default=[], alias="agentsInvoked")
    status: str = ""
    duration_seconds: float = Field(default=0.0, alias="durationSeconds")

    model_config = {"populate_by_name": True}


# ── Matching ───────────────────────────────────────────────────────


class MatchingSummary(BaseModel):
    """Anonymized matching activity summary."""

    total_matches: int = 0
    pending_consent: int = 0
    consent_granted: int = 0
    consent_denied: int = 0
    consent_rate: float = 0.0
    avg_match_score: float = 0.0


# ── Orchestration Flows ───────────────────────────────────────────


class OrchestrationStep(BaseModel):
    """Single step in an orchestration flow trace."""

    timestamp: str = ""
    item_type: str = ""
    name: str = ""
    duration_ms: float = 0.0
    result_code: str = ""
    service: str = ""
    operation_id: str = ""
    parent_id: str = ""


class OrchestrationFlow(BaseModel):
    """Complete orchestration flow for a conversation."""

    operation_id: str = ""
    steps: list[OrchestrationStep] = []


# ── Dashboard Overview ─────────────────────────────────────────────


class DashboardMetrics(BaseModel):
    """High-level AVIS platform metrics for the dashboard landing page."""

    total_conversations: int = 0
    avg_conversation_duration: float = 0.0
    avg_turns: float = 0.0
    total_alerts: int = 0
    alerts_pending_review: int = 0
    active_agents: int = 0
    total_matches: int = 0
    consent_rate: float = 0.0