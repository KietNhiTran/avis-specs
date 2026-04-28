"""Pydantic models for Market Agent.

Shared models are imported from avis_shared and re-exported for convenience.
The market agent uses A2A as its sole interface — no REST API models needed.
"""
from __future__ import annotations

# --- Re-export shared models so existing imports keep working ---------------
from avis_shared.models import (  # noqa: F401
    AgentRegistryEntry,
    BuyerProfile,
    ConsentAuditEntry,
    ConsentStatus,
    CONSENT_TRANSITIONS,
    CriteriaWeights,
    MarketPrice,
    MatchDimensions,
    MatchingRecord,
)
