"""Pydantic models for the Operations Dashboard API."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Common
# ---------------------------------------------------------------------------

class HealthStatus(str, Enum):
    healthy = "healthy"
    degraded = "degraded"
    unavailable = "unavailable"


class AgentStatus(str, Enum):
    active = "active"
    degraded = "degraded"
    unavailable = "unavailable"
    planned = "planned"


class AlertSeverity(int, Enum):
    low = 1
    moderate = 2
    high = 3
    critical = 4


class ReviewAction(str, Enum):
    acknowledge = "acknowledge"
    escalate = "escalate"
    dismiss = "dismiss"


class ConsentStatus(str, Enum):
    criteria_gathering = "criteria-gathering"
    consent_requested = "consent-requested"
    consent_granted = "consent-granted"
    consent_denied = "consent-denied"
    expired = "expired"
    disclosed = "disclosed"


# ---------------------------------------------------------------------------
# Agent Registry (#65)
# ---------------------------------------------------------------------------

class AgentRegistryItem(BaseModel):
    id: str
    agent_id: str = Field(alias="agentId")
    name: str
    description: str = ""
    version: str = ""
    status: AgentStatus
    capabilities: list[str] = []
    endpoint: str | None = ""
    protocol: str = ""
    registered_at: str | None = Field(default="", alias="registeredAt")
    last_heartbeat: str | None = Field(default="", alias="lastHeartbeat")

    model_config = {"populate_by_name": True}


class AgentRegistryResponse(BaseModel):
    agents: list[AgentRegistryItem]
    count: int


# ---------------------------------------------------------------------------
# Climate Alerts (#66)
# ---------------------------------------------------------------------------

class AlertItem(BaseModel):
    id: str
    region_id: str = Field(alias="regionId")
    alert_type: str = Field(default="climate", alias="alertType")
    severity: int
    severity_label: str = Field(default="", alias="severityLabel")
    title: str = ""
    title_en: str = Field(default="", alias="titleEn")
    description: str = ""
    description_en: str = Field(default="", alias="descriptionEn")
    remediation: str = ""
    remediation_en: str = Field(default="", alias="remediationEn")
    source_references: list[str] = Field(default_factory=list, alias="sourceReferences")
    affected_farmer_ids: list[str] = Field(default_factory=list, alias="affectedFarmerIds")
    triggered_at: str = Field(default="", alias="triggeredAt")
    expires_at: str = Field(default="", alias="expiresAt")
    status: str = ""
    created_at: str = Field(default="", alias="createdAt")
    # Review fields
    reviewed_by: str | None = Field(default=None, alias="reviewedBy")
    review_action: str | None = Field(default=None, alias="reviewAction")
    review_timestamp: str | None = Field(default=None, alias="reviewTimestamp")

    model_config = {"populate_by_name": True}


class AlertsResponse(BaseModel):
    alerts: list[AlertItem]
    count: int
    unreviewed_critical_count: int = Field(alias="unreviewedCriticalCount")

    model_config = {"populate_by_name": True}


class AlertReviewRequest(BaseModel):
    action: ReviewAction


# ---------------------------------------------------------------------------
# Conversations & Matching (#67)
# ---------------------------------------------------------------------------

class ConversationSummary(BaseModel):
    id: str
    farmer_id: str = Field(alias="farmerId")
    region_id: str = Field(default="", alias="regionId")
    started_at: str = Field(default="", alias="startedAt")
    last_message_at: str = Field(default="", alias="lastMessageAt")
    status: str = ""
    turn_count: int = Field(default=0, alias="turnCount")

    model_config = {"populate_by_name": True}


class ConversationsResponse(BaseModel):
    conversations: list[ConversationSummary]
    count: int


class MatchingItem(BaseModel):
    id: str
    match_id: str = Field(alias="matchId")
    farmer_id: str = Field(alias="farmerId")
    buyer_id: str = Field(default="", alias="buyerId")
    region_id: str = Field(default="", alias="regionId")
    variety_name: str = Field(default="", alias="varietyName")
    match_score: float = Field(default=0.0, alias="matchScore")
    consent_status: str = Field(default="", alias="consentStatus")
    status: str = ""
    created_at: str = Field(default="", alias="createdAt")
    last_updated: str = Field(default="", alias="lastUpdated")

    model_config = {"populate_by_name": True}


class MatchingResponse(BaseModel):
    matches: list[MatchingItem]
    count: int


class FarmerHistoryResponse(BaseModel):
    farmer_id: str = Field(alias="farmerId")
    conversations: list[ConversationSummary]
    matches: list[MatchingItem]

    model_config = {"populate_by_name": True}


# ---------------------------------------------------------------------------
# System Health (#64)
# ---------------------------------------------------------------------------

class ServiceHealth(BaseModel):
    name: str
    status: HealthStatus
    latency_p50_ms: float | None = Field(default=None, alias="latencyP50Ms")
    latency_p95_ms: float | None = Field(default=None, alias="latencyP95Ms")
    latency_p99_ms: float | None = Field(default=None, alias="latencyP99Ms")
    error_rate: float | None = Field(default=None, alias="errorRate")
    requests_per_minute: float | None = Field(default=None, alias="requestsPerMinute")
    last_checked: str = Field(default="", alias="lastChecked")

    model_config = {"populate_by_name": True}


class DependencyHealth(BaseModel):
    name: str
    type: str
    status: HealthStatus
    success_rate: float | None = Field(default=None, alias="successRate")
    avg_duration_ms: float | None = Field(default=None, alias="avgDurationMs")

    model_config = {"populate_by_name": True}


class HealthOverviewResponse(BaseModel):
    services: list[ServiceHealth]
    dependencies: list[DependencyHealth]
    last_refreshed: str = Field(alias="lastRefreshed")

    model_config = {"populate_by_name": True}


# ---------------------------------------------------------------------------
# Orchestration Flow (#68)
# ---------------------------------------------------------------------------

class OrchestrationSession(BaseModel):
    operation_id: str = Field(alias="operationId")
    farmer_id: str = Field(default="", alias="farmerId")
    timestamp: str = ""
    duration_ms: float = Field(default=0, alias="durationMs")
    success: bool = True
    agents_involved: list[str] = Field(default_factory=list, alias="agentsInvolved")

    model_config = {"populate_by_name": True}


class TraceSpan(BaseModel):
    timestamp: str = ""
    item_type: str = Field(default="", alias="itemType")
    name: str = ""
    cloud_role_name: str = Field(default="", alias="cloudRoleName")
    duration_ms: float = Field(default=0, alias="durationMs")
    success: bool = True
    result_code: str = Field(default="", alias="resultCode")

    model_config = {"populate_by_name": True}


class OrchestrationTraceResponse(BaseModel):
    operation_id: str = Field(alias="operationId")
    spans: list[TraceSpan]

    model_config = {"populate_by_name": True}


class RecentSessionsResponse(BaseModel):
    sessions: list[OrchestrationSession]
    count: int
