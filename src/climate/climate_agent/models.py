"""Pydantic models for Climate Agent requests, responses, and data.

Shared models (Severity, AlertRecord, WeatherObservation, AgentRegistryEntry)
are imported from avis_shared and re-exported here for convenience.
Climate-specific models (AssessRequest, HazardType, etc.) are defined locally.
"""
from __future__ import annotations

from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field

# --- Re-export shared models so existing imports keep working ---------------
from avis_shared.models import (  # noqa: F401
    AgentRegistryEntry,
    AlertRecord,
    SEVERITY_LABELS,
    Severity,
    WeatherObservation,
)


# ---------------------------------------------------------------------------
# Hazard types (climate-specific)
# ---------------------------------------------------------------------------

class HazardType:
    TEMPERATURE_HEAT = "temperature-heat"
    TEMPERATURE_COLD = "temperature-cold"
    DROUGHT = "drought"
    FLOOD = "flood"
    PEST_DISEASE = "pest-disease"


# ---------------------------------------------------------------------------
# Request / Response — API contracts
# ---------------------------------------------------------------------------

class AssessRequest(BaseModel):
    """POST /api/v1/assess body."""

    farmer_id: str = Field(..., alias="farmerId")
    region_id: str = Field(..., alias="regionId")
    session_id: Optional[str] = Field(default=None, alias="sessionId")

    model_config = {"populate_by_name": True}


class ScanRequest(BaseModel):
    """POST /api/v1/scan body (optional filtering)."""

    region_ids: Optional[list[str]] = Field(default=None, alias="regionIds")

    model_config = {"populate_by_name": True}


class AssessmentMetadata(BaseModel):
    """Inter-agent protocol metadata."""

    confidence_score: float = Field(..., alias="confidenceScore")
    llm_tokens_used: int = Field(..., alias="llmTokensUsed")
    processing_time_ms: int = Field(..., alias="processingTimeMs")

    model_config = {"populate_by_name": True}


class RiskAssessmentResponse(BaseModel):
    """Structured response for POST /api/v1/assess."""

    correlation_id: str = Field(default_factory=lambda: str(uuid4()), alias="correlationId")
    session_id: Optional[str] = Field(default=None, alias="sessionId")
    alert_id: str = Field(..., alias="alertId")
    region_id: str = Field(..., alias="regionId")
    farmer_id: str = Field(..., alias="farmerId")
    severity: int
    severity_label: str = Field(..., alias="severityLabel")
    hazard_type: str = Field(..., alias="hazardType")
    title: str
    description: str
    remediation: str
    source_references: list[str] = Field(default_factory=list, alias="sourceReferences")
    sms_payload: Optional[str] = Field(default=None, alias="smsPayload")
    human_review_required: bool = Field(default=False, alias="humanReviewRequired")
    ops_review_flag: bool = Field(default=False, alias="opsReviewFlag")
    metadata: AssessmentMetadata
    timestamp: str

    model_config = {"populate_by_name": True}


class ScanResponse(BaseModel):
    """Response for POST /api/v1/scan."""

    correlation_id: str = Field(default_factory=lambda: str(uuid4()), alias="correlationId")
    alerts_created: int = Field(..., alias="alertsCreated")
    regions_scanned: int = Field(..., alias="regionsScanned")
    alerts: list[RiskAssessmentResponse] = Field(default_factory=list)

    model_config = {"populate_by_name": True}
