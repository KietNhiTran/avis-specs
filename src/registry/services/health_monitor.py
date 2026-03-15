"""Agent heartbeat monitoring service.

Task: T041 (Phase 5 — US3)

Background service that:
- Checks ``lastHeartbeat`` (updatedAt) timestamps periodically
- Transitions agents to ``error`` state if heartbeat timeout exceeded
- Default timeout: 90 seconds (configurable via App Configuration)
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from registry.models.agent import AgentStatus
from registry.services.registry_service import RegistryService

logger = logging.getLogger(__name__)

_DEFAULT_CHECK_INTERVAL = 30  # seconds
_DEFAULT_HEARTBEAT_TIMEOUT = 90  # seconds


class HeartbeatMonitor:
    """Monitor agent heartbeats and detect unresponsive agents.

    Runs as a background task that periodically queries active agents
    and transitions those with expired heartbeats to ``error`` state.
    """

    def __init__(
        self,
        registry_service: RegistryService,
        *,
        check_interval: int = _DEFAULT_CHECK_INTERVAL,
        heartbeat_timeout: int = _DEFAULT_HEARTBEAT_TIMEOUT,
    ) -> None:
        self._registry = registry_service
        self._check_interval = check_interval
        self._heartbeat_timeout = heartbeat_timeout
        self._task: Optional[asyncio.Task[None]] = None

    async def start(self) -> None:
        """Start the heartbeat monitoring loop."""
        logger.info(
            "Starting heartbeat monitor (interval=%ds, timeout=%ds)",
            self._check_interval,
            self._heartbeat_timeout,
        )
        self._task = asyncio.create_task(self._monitor_loop())

    async def stop(self) -> None:
        """Stop the heartbeat monitoring loop."""
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Heartbeat monitor stopped")

    async def _monitor_loop(self) -> None:
        """Periodically check for expired heartbeats."""
        while True:
            try:
                await self._check_heartbeats()
                await asyncio.sleep(self._check_interval)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Heartbeat check failed")
                await asyncio.sleep(self._check_interval)

    async def _check_heartbeats(self) -> None:
        """Check all active/starting agents for expired heartbeats."""
        cutoff = datetime.now(timezone.utc) - timedelta(
            seconds=self._heartbeat_timeout
        )

        for status_value in (AgentStatus.ACTIVE.value, AgentStatus.STARTING.value):
            agents, _, _ = await self._registry.list_agents(
                status_filter=status_value,
                page_size=100,
            )

            for agent in agents:
                if agent.updated_at < cutoff:
                    logger.warning(
                        "Agent %s (%s) heartbeat expired (last=%s, timeout=%ds)",
                        agent.name,
                        agent.agent_id,
                        agent.updated_at.isoformat(),
                        self._heartbeat_timeout,
                    )
                    try:
                        await self._registry.update_agent_status(
                            agent_id=agent.agent_id,
                            target_status=AgentStatus.ERROR,
                            error_message="Heartbeat timeout exceeded",
                        )
                    except Exception:
                        logger.exception(
                            "Failed to transition agent %s to error state",
                            agent.agent_id,
                        )
