"""Climate alert models."""

from pydantic import BaseModel
from typing import Optional


class AlertRecord(BaseModel):
    """Climate alert from Cosmos DB."""
    id: str
    regionId: str
    farmerId: Optional[str] = None
    severity: str  # critical, high, medium, low
    riskType: str
    summary: str
    remediation: Optional[str] = None
    reviewRequired: bool = False
    reviewStatus: Optional[str] = None  # pending, reviewed, dismissed
    reviewNotes: Optional[str] = None
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None


class AlertReviewRequest(BaseModel):
    """Request to update alert review status."""
    reviewStatus: str  # reviewed, dismissed
    reviewNotes: Optional[str] = None


class AlertsSummary(BaseModel):
    """Aggregated alert statistics."""
    total: int
    by_severity: dict[str, int] = {}
    pending_reviews: int = 0
    alerts: list[AlertRecord] = []