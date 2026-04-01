"""Shared data models for the Climate Risk Agent."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ── Enums ──


class AlertSeverity(str, Enum):
    """Climate alert severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RiskType(str, Enum):
    """Types of climate risk."""
    FLOOD = "flood"
    DROUGHT = "drought"
    EXTREME_HEAT = "extreme_heat"
    EXTREME_COLD = "extreme_cold"
    STORM = "storm"
    PEST_OUTBREAK = "pest_outbreak"
    SEASONAL_DEVIATION = "seasonal_deviation"
    NORMAL = "normal"


class ReviewStatus(str, Enum):
    """Alert review status for ops team."""
    PENDING = "pending"
    REVIEWED = "reviewed"
    DISMISSED = "dismissed"


# ── Request Models ──


class ClimateAnalysisRequest(BaseModel):
    """Request to analyze climate risk for a farmer."""
    farmer_id: str = Field(..., description="Farmer identifier")
    region_id: str | None = Field(None, description="Region identifier (resolved from farmer profile if not provided)")
    crop_type: str = Field(default="rice", description="Crop type to analyze")
    timeframe_days: int = Field(default=7, description="Forecast timeframe in days")
    session_id: str | None = Field(None, description="Conversation session ID for tracing")


class AlertReviewRequest(BaseModel):
    """Request to update alert review status."""
    status: ReviewStatus
    reviewer_notes: str = ""


# ── Response Models ──


class WeatherObservation(BaseModel):
    """A single weather observation data point."""
    timestamp: datetime
    temperature_celsius: float
    humidity_percent: float
    rainfall_mm: float
    wind_speed_kmh: float
    region_id: str


class WeatherForecast(BaseModel):
    """Weather forecast for a region."""
    region_id: str
    forecast_date: str
    temperature_high: float
    temperature_low: float
    rainfall_probability: float
    expected_rainfall_mm: float
    wind_speed_max_kmh: float
    condition: str


class RiskAssessment(BaseModel):
    """Structured risk assessment result."""
    risk_type: RiskType
    severity: AlertSeverity
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    remediation: str
    affected_area: str
    data_points: list[dict[str, Any]] = Field(default_factory=list)


class ClimateAlert(BaseModel):
    """A persisted climate alert record."""
    id: str
    alert_id: str
    region_id: str
    farmer_id: str
    severity: AlertSeverity
    risk_type: RiskType
    summary: str
    remediation: str
    review_required: bool = False
    review_status: ReviewStatus = ReviewStatus.PENDING
    reviewer_notes: str = ""
    created_at: str
    updated_at: str
    notification_sent: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class ClimateAnalysisResponse(BaseModel):
    """Response from climate risk analysis."""
    farmer_id: str
    region_id: str
    analysis_timestamp: str
    risk_assessments: list[RiskAssessment]
    alerts_generated: list[str]  # alert IDs
    advisory_text: str
    knowledge_sources: list[str] = Field(default_factory=list)


class AlertListResponse(BaseModel):
    """Paginated list of alerts."""
    alerts: list[ClimateAlert]
    total_count: int
    region_id: str | None = None


# ── Health Models ──


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    service: str
    version: str
    timestamp: str


class ReadyResponse(BaseModel):
    """Readiness check response."""
    status: str
    checks: dict[str, str]
    timestamp: str