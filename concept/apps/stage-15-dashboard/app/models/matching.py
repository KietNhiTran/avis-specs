"""Buyer-seller matching activity models."""

from pydantic import BaseModel
from typing import Optional


class MatchRecord(BaseModel):
    """Matching record metadata — buyer details anonymized."""
    id: str
    farmerId: str
    cropType: Optional[str] = None
    quantity: Optional[float] = None
    matchScore: Optional[float] = None
    consentStatus: Optional[str] = None  # pending, granted, denied, expired
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None


class MatchingSummary(BaseModel):
    """Aggregated matching statistics."""
    total: int
    active: int = 0
    consent_granted: int = 0
    consent_pending: int = 0
    consent_denied: int = 0
    avg_match_score: float = 0.0
    matches: list[MatchRecord] = []