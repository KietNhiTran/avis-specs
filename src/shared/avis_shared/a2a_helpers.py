"""Shared A2A wiring helpers for AVIS agent services.

Provides reusable A2A executor, agent card builder, and mount helper
so each service doesn't duplicate the same ~50 lines of boilerplate.
"""
from __future__ import annotations

import logging
import os
from typing import Any

from agent_framework_a2a import A2AExecutor
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill

logger = logging.getLogger(__name__)


class LoggingA2AExecutor(A2AExecutor):
    """A2A executor that parses AVIS context headers, clears stale workflow
    state, and logs incoming A2A calls.

    Args:
        agent: The agent (or workflow-as-agent) to execute.
        stream: Whether to use streaming mode.
        service_tag: Short tag for log lines (e.g. "MARKET", "CLIMATE").
    """

    def __init__(self, agent: Any, stream: bool = False, service_tag: str = "A2A", **kwargs: Any) -> None:
        super().__init__(agent=agent, stream=stream, **kwargs)
        self._tag = service_tag

    async def execute(self, context: Any, event_queue: Any) -> None:
        # Clear stale pending_requests from previous turn.
        # WorkflowAgent stores these as instance state (not session), so
        # a singleton agent reused across A2A calls accumulates stale requests.
        if hasattr(self._agent, "pending_requests"):
            self._agent.pending_requests.clear()

        query = context.get_user_input() if context.message else ""

        # Extract farmer context from A2A message metadata (structured, not text)
        from avis_shared.context_header import FarmerContext, agent_farmer_context

        a2a_msg = context.message if context.message else None
        metadata = getattr(a2a_msg, "metadata", None) or {}
        farmer_ctx = metadata.get("avis_farmer_context")

        if farmer_ctx and isinstance(farmer_ctx, dict):
            # Set ContextVar from structured metadata — no text parsing needed
            ctx = FarmerContext(
                farmer_id=farmer_ctx.get("farmer_id", ""),
                region_id=farmer_ctx.get("region_id", ""),
                farmer_name=farmer_ctx.get("farmer_name", ""),
                crops=farmer_ctx.get("crops", ""),
            )
            ctx.extra["correlation_id"] = farmer_ctx.get("correlation_id", "")
            agent_farmer_context.set(ctx)

            # custom_dimensions flows to App Insights for KQL queries
            dims = {
                "farmer_id": ctx.farmer_id,
                "region_id": ctx.region_id,
                "correlation_id": farmer_ctx.get("correlation_id", ""),
                "service": self._tag,
            }
            logger.info(
                "[%s-A2A] ← RECEIVE  farmer=%s region=%s corr=%s (via metadata) message=%.150s",
                self._tag, ctx.farmer_id, ctx.region_id,
                farmer_ctx.get("correlation_id", "?"),
                str(query)[:150].replace('\n', ' '),
                extra={"custom_dimensions": dims},
            )
        elif query:
            # Fallback: try text-based context header (backward compatibility)
            from avis_shared.context_header import parse_context_header
            ctx, _ = parse_context_header(str(query))
            if ctx.farmer_id:
                agent_farmer_context.set(ctx)
                logger.info(
                    "[%s-A2A] ← RECEIVE  farmer=%s region=%s (via text header) message=%.150s",
                    self._tag, ctx.farmer_id, ctx.region_id,
                    str(query)[:150].replace('\n', ' '),
                )
            else:
                logger.info(
                    "[%s-A2A] ← RECEIVE  message=%.200s",
                    self._tag, str(query)[:200].replace('\n', ' '),
                )
        await super().execute(context, event_queue)


def build_agent_card(
    *,
    name: str,
    description: str,
    version: str,
    skills: list[AgentSkill],
    agent_endpoint: str = "",
    default_port: int = 8000,
) -> AgentCard:
    """Build an A2A AgentCard with standard AVIS URL resolution.

    Resolves the base URL from (in priority order):
    1. CONTAINER_APP_HOSTNAME env var (Azure Container Apps runtime)
    2. agent_endpoint setting (local dev override)
    3. http://localhost:{default_port} fallback
    """
    hostname = os.environ.get("CONTAINER_APP_HOSTNAME", "")
    if hostname:
        base_url = f"https://{hostname}"
    elif agent_endpoint:
        from urllib.parse import urlparse
        parsed = urlparse(agent_endpoint)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
    else:
        base_url = f"http://localhost:{default_port}"

    return AgentCard(
        name=name,
        description=description,
        url=f"{base_url}/a2a",
        version=version,
        capabilities=AgentCapabilities(),
        defaultInputModes=["text"],
        defaultOutputModes=["text"],
        skills=skills,
    )


def mount_a2a(
    app: Any,
    agent: Any,
    agent_card: AgentCard,
    *,
    service_tag: str = "A2A",
    stream: bool = False,
) -> None:
    """Mount an A2A sub-application onto a FastAPI app.

    Wires up LoggingA2AExecutor → DefaultRequestHandler → A2AStarletteApplication
    and mounts at /a2a.
    """
    executor = LoggingA2AExecutor(
        agent=agent, stream=stream, service_tag=service_tag,
    )
    request_handler = DefaultRequestHandler(
        agent_executor=executor,
        task_store=InMemoryTaskStore(),
    )
    a2a_app = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
    )
    app.mount("/a2a", a2a_app.build())
