"""Custom metrics models."""

from pydantic import BaseModel
from typing import Optional


class MetricPoint(BaseModel):
    """A single metric data point."""
    name: str
    value: float
    unit: Optional[str] = None
    timestamp: Optional[str] = None


class DashboardMetrics(BaseModel):
    """Aggregated dashboard metrics."""
    total_conversations: int = 0
    total_alerts: int = 0
    total_matches: int = 0
    active_agents: int = 0
    avg_response_time_ms: Optional[float] = None
    voice_success_rate: Optional[float] = None
    custom_metrics: list[MetricPoint] = []