"""Orchestration flow trace models."""

from pydantic import BaseModel
from typing import Optional


class TraceSpan(BaseModel):
    """A single span in a distributed trace."""
    operation_id: str
    span_id: str
    parent_id: Optional[str] = None
    name: str
    duration_ms: float
    status: str  # "ok", "error"
    service_name: Optional[str] = None
    timestamp: Optional[str] = None
    attributes: dict = {}


class OrchestrationFlow(BaseModel):
    """Complete orchestration flow from distributed traces."""
    operation_id: str
    total_duration_ms: float = 0.0
    span_count: int = 0
    spans: list[TraceSpan] = []
    error_count: int = 0