"""Pydantic models for Orchestrator Agent requests, responses, and data.

Shared models are imported from avis_shared and re-exported for convenience.
Orchestrator-specific models (ConversationRequest, ConversationResponse, etc.)
are defined locally.
"""
from __future__ import annotations

from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

# --- Re-export shared models so imports keep working ----------------------
from avis_shared.models import AgentRegistryEntry  # noqa: F401


# ---------------------------------------------------------------------------
# Request / Response — API contracts
# ---------------------------------------------------------------------------

class ConversationRequest(BaseModel):
    """POST /api/v1/conversation body."""

    farmer_id: str = Field(..., alias="farmerId")
    message: str = Field(..., alias="message")
    session_id: Optional[str] = Field(default=None, alias="sessionId")

    model_config = {"populate_by_name": True}


class ConversationMetadata(BaseModel):
    """Metadata attached to every orchestrator response."""

    processing_time_ms: int = Field(default=0, alias="processingTimeMs")

    model_config = {"populate_by_name": True}


class ConversationResponse(BaseModel):
    """Structured response for POST /api/v1/conversation."""

    correlation_id: str = Field(
        default_factory=lambda: str(uuid4()), alias="correlationId"
    )
    session_id: str = Field(..., alias="sessionId")
    farmer_id: str = Field(..., alias="farmerId")
    message: str = Field(default="")
    metadata: ConversationMetadata = Field(default_factory=ConversationMetadata)
    timestamp: str = Field(default="")

    model_config = {"populate_by_name": True}


class ConversationHistoryResponse(BaseModel):
    """GET /api/v1/conversation/{conversationId} response."""

    session_id: str = Field(..., alias="sessionId")
    messages: list[dict[str, Any]] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class AgentListResponse(BaseModel):
    """GET /api/v1/agents response."""

    agents: list[dict[str, Any]] = Field(default_factory=list)
