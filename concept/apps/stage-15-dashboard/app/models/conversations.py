"""Conversation metadata models (no PII content exposed)."""

from pydantic import BaseModel
from typing import Optional


class ConversationMetadata(BaseModel):
    """Conversation metadata — no actual content is exposed."""
    id: str
    farmerId: str
    sessionId: Optional[str] = None
    startedAt: Optional[str] = None
    lastActivityAt: Optional[str] = None
    turnCount: int = 0
    agentsInvoked: list[str] = []
    status: Optional[str] = None  # active, completed, abandoned


class ConversationsSummary(BaseModel):
    """Aggregated conversation statistics."""
    total: int
    active: int = 0
    completed: int = 0
    avg_turn_count: float = 0.0
    agent_distribution: dict[str, int] = {}
    conversations: list[ConversationMetadata] = []