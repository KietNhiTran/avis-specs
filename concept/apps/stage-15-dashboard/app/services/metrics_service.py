"""Aggregated metrics service.

Single responsibility: compose dashboard-level metrics from
multiple data sources into a unified view.
"""

import logging
from app.services.alerts_service import get_alert_summary
from app.services.conversations_service import get_conversation_summary
from app.services.matching_service import get_matching_summary
from app.clients.registry_client import list_agents
from app.models.dashboard import DashboardMetrics

logger = logging.getLogger(__name__)


async def get_dashboard_metrics() -> DashboardMetrics:
    """Compose metrics from all data sources into a single overview."""
    try:
        alert_summary = get_alert_summary()
    except Exception as e:
        logger.error("Failed to get alert summary: %s", str(e))
        alert_summary = {"total": 0, "pending_review": 0}

    try:
        conv_summary = get_conversation_summary()
    except Exception as e:
        logger.error("Failed to get conversation summary: %s", str(e))
        conv_summary = {"total_conversations": 0, "avg_duration_seconds": 0, "avg_turns": 0}

    try:
        match_summary = get_matching_summary()
    except Exception as e:
        logger.error("Failed to get matching summary: %s", str(e))
        match_summary = {"total_matches": 0, "consent_rate": 0}

    try:
        agents = await list_agents(status_filter="active")
        active_agents = len(agents)
    except Exception as e:
        logger.error("Failed to get agent count: %s", str(e))
        active_agents = 0

    return DashboardMetrics(
        total_conversations=conv_summary.get("total_conversations", 0),
        avg_conversation_duration=conv_summary.get("avg_duration_seconds", 0.0),
        avg_turns=conv_summary.get("avg_turns", 0.0),
        total_alerts=alert_summary.get("total", 0),
        alerts_pending_review=alert_summary.get("pending_review", 0),
        active_agents=active_agents,
        total_matches=match_summary.get("total_matches", 0),
        consent_rate=match_summary.get("consent_rate", 0.0),
    )