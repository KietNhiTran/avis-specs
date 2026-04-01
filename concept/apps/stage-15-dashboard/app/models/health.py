"""Health check response models."""

from pydantic import BaseModel
from typing import Optional


class DependencyHealth(BaseModel):
    """Health status of a single dependency."""
    name: str
    status: str  # "healthy", "unhealthy", "degraded"
    message: Optional[str] = None
    latency_ms: Optional[float] = None


class HealthResponse(BaseModel):
    """Overall health check response."""
    status: str  # "healthy", "unhealthy", "degraded"
    version: str = "1.0.0"
    dependencies: list[DependencyHealth] = []