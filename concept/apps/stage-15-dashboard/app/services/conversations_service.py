"""Service for conversation metadata queries — no content exposed."""

import logging

from app.clients.cosmos_client import query_items
from app.models.conversations import ConversationMetadata, ConversationsSummary

logger = logging.getLogger(__name__)

CONTAINER_NAME = "conversations"


def get_conversations_summary(max_items: int = 50) -> ConversationsSummary:
    """
    Query conversation metadata.

    Only metadata fields are projected — actual conversation content
    (turns, farmer text, agent responses) is never returned.
    """
    query = (
        "SELECT c.id, c.farmerId, c.sessionId, c.startedAt, "
        "c.lastActivityAt, c.turnCount, c.agentsInvoked, c.status "
        "FROM c ORDER BY c._ts DESC"
    )

    items = query_items(
        container_name=CONTAINER_NAME,
        query=query,
        max_items=max_items,
    )

    conversations = []
    active = 0
    completed = 0
    total_turns = 0
    agent_dist: dict[str, int] = {}

    for item in items:
        conv = ConversationMetadata(
            id=item.get("id", ""),
            farmerId=item.get("farmerId", ""),
            sessionId=item.get("sessionId"),
            startedAt=item.get("startedAt"),
            lastActivityAt=item.get("lastActivityAt"),
            turnCount=item.get("turnCount", 0),
            agentsInvoked=item.get("agentsInvoked", []),
            status=item.get("status"),
        )
        conversations.append(conv)

        if conv.status == "active":
            active += 1
        elif conv.status == "completed":
            completed += 1

        total_turns += conv.turnCount

        for agent in conv.agentsInvoked:
            agent_dist[agent] = agent_dist.get(agent, 0) + 1

    avg_turns = total_turns / len(conversations) if conversations else 0.0

    return ConversationsSummary(
        total=len(conversations),
        active=active,
        completed=completed,
        avg_turn_count=round(avg_turns, 1),
        agent_distribution=agent_dist,
        conversations=conversations,
    )