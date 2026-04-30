"""Shared middleware for AVIS agent services.

Provides reusable AgentMiddleware implementations that can be attached
to any Agent via ``Agent(middleware=[...])``.
"""
from __future__ import annotations

import logging
import time
from typing import Any

from agent_framework._middleware import AgentContext, AgentMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(AgentMiddleware):
    """Logs agent invocations at the agent pipeline level.

    Captures input messages, output text, elapsed time, and agent name.
    Works with all agent types including handoff workflow participants.

    Args:
        service_tag: Short tag for log lines (e.g. "MARKET", "CLIMATE").
    """

    def __init__(self, service_tag: str = "AGENT") -> None:
        self._tag = service_tag

    async def process(self, context: AgentContext, call_next: Any) -> None:
        agent_name = getattr(context.agent, "name", "?")
        msg_preview = ""
        if context.messages:
            texts = [
                m.text for m in context.messages
                if hasattr(m, "text") and m.text
            ]
            msg_preview = " | ".join(texts)[:200]

        # Build custom_dimensions for App Insights correlation
        dims = self._build_custom_dimensions(agent_name)

        logger.info(
            "[%s] → %s  input=%.200s",
            self._tag, agent_name, msg_preview.replace("\n", " "),
            extra={"custom_dimensions": dims},
        )

        start = time.perf_counter()
        await call_next()
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        output_preview = ""
        if context.result:
            if hasattr(context.result, "text") and context.result.text:
                output_preview = context.result.text[:300]
            elif hasattr(context.result, "messages"):
                texts = [
                    m.text for m in context.result.messages
                    if hasattr(m, "text") and m.text
                ]
                output_preview = " | ".join(texts)[:300]

        logger.info(
            "[%s] ← %s  elapsed=%dms output=%.300s",
            self._tag, agent_name, elapsed_ms,
            output_preview.replace("\n", " "),
            extra={"custom_dimensions": {**dims, "elapsed_ms": elapsed_ms}},
        )

    def _build_custom_dimensions(self, agent_name: str) -> dict[str, Any]:
        """Build custom_dimensions dict from ContextVar for App Insights."""
        dims: dict[str, Any] = {"service": self._tag, "agent_name": agent_name}
        try:
            from avis_shared.context_header import agent_farmer_context
            ctx = agent_farmer_context.get()
            if ctx.farmer_id:
                dims["farmer_id"] = ctx.farmer_id
                dims["region_id"] = ctx.region_id
            corr = ctx.extra.get("correlation_id", "")
            if corr:
                dims["correlation_id"] = corr
        except (LookupError, AttributeError):
            pass
        return dims
