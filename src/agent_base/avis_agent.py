"""AVIS Base Agent class extending Microsoft Agent Framework.

Tasks: T019, T021a, T021b (Phase 2)

Provides:
- Base agent class with constructor accepting platform configuration
- Health probe endpoint (readiness/liveness) polled by ACA
- Circuit breaker for agent-to-agent synchronous A2A calls
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ── Circuit Breaker ───────────────────────────────────────────────────────────


class CircuitState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half-open"


class CircuitBreaker:
    """Circuit breaker for agent-to-agent synchronous A2A calls (FR-026).

    Opens after ``failure_threshold`` consecutive failures, waits for
    ``cool_down_seconds`` then allows a single probe request (half-open).
    If the probe succeeds the circuit closes; if it fails it reopens.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        cool_down_seconds: float = 60.0,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.cool_down_seconds = cool_down_seconds
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: Optional[float] = None

    @property
    def state(self) -> CircuitState:
        if self._state == CircuitState.OPEN and self._last_failure_time is not None:
            elapsed = time.monotonic() - self._last_failure_time
            if elapsed >= self.cool_down_seconds:
                self._state = CircuitState.HALF_OPEN
        return self._state

    def record_success(self) -> None:
        """Record a successful call — close the circuit."""
        self._failure_count = 0
        self._state = CircuitState.CLOSED
        self._last_failure_time = None

    def record_failure(self) -> None:
        """Record a failed call — potentially open the circuit."""
        self._failure_count += 1
        self._last_failure_time = time.monotonic()
        if self._failure_count >= self.failure_threshold:
            self._state = CircuitState.OPEN
            logger.warning(
                "Circuit breaker opened after %d consecutive failures",
                self._failure_count,
            )

    def allow_request(self) -> bool:
        """Check whether a request is allowed through the circuit."""
        current = self.state
        if current == CircuitState.CLOSED:
            return True
        if current == CircuitState.HALF_OPEN:
            return True  # single probe request allowed
        return False

    def reset(self) -> None:
        """Force-reset the circuit breaker to closed state."""
        self._failure_count = 0
        self._state = CircuitState.CLOSED
        self._last_failure_time = None


# ── Health Probe ──────────────────────────────────────────────────────────────


class ProbeStatus(str, Enum):
    """Health probe status values."""

    PASSING = "passing"
    FAILING = "failing"
    UNKNOWN = "unknown"


class HealthProbeResponse(BaseModel):
    """Response model for health probe endpoints."""

    agent_id: str = Field(..., alias="agentId")
    agent_name: str = Field(..., alias="agentName")
    readiness: ProbeStatus
    liveness: ProbeStatus
    timestamp: str
    uptime_seconds: float = Field(..., alias="uptimeSeconds")


# ── Base Agent Class ──────────────────────────────────────────────────────────


class AvisAgent:
    """AVIS base agent class.

    All AVIS domain agents extend this class to gain:
    - Platform connectivity (registry, Service Bus, App Config)
    - Health probe endpoint (readiness + liveness)
    - Circuit breaker for synchronous A2A calls
    - Structured logging via OpenTelemetry

    Constructor accepts platform configuration so the agent can register
    and communicate with the AVIS infrastructure.
    """

    def __init__(
        self,
        agent_id: str,
        agent_name: str,
        *,
        registry_url: str,
        service_bus_namespace: str,
        app_config_endpoint: str,
        credential: Any = None,
        heartbeat_interval_seconds: int = 30,
        circuit_breaker_failures: int = 5,
        circuit_breaker_cool_down: float = 60.0,
    ) -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.registry_url = registry_url
        self.service_bus_namespace = service_bus_namespace
        self.app_config_endpoint = app_config_endpoint
        self.credential = credential
        self.heartbeat_interval_seconds = heartbeat_interval_seconds

        # Internal state
        self._start_time = time.monotonic()
        self._is_ready = False
        self._is_alive = True
        self._heartbeat_task: Optional[asyncio.Task[None]] = None

        # Circuit breaker (FR-026)
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=circuit_breaker_failures,
            cool_down_seconds=circuit_breaker_cool_down,
        )

        logger.info(
            "AvisAgent initialised: id=%s name=%s registry=%s",
            self.agent_id,
            self.agent_name,
            self.registry_url,
        )

    # ── Lifecycle ─────────────────────────────────────────────────────────

    async def start(self) -> None:
        """Start the agent — perform initialisation and begin heartbeat loop."""
        logger.info("Starting agent %s (%s)", self.agent_name, self.agent_id)
        await self.on_start()
        self._is_ready = True
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        logger.info("Agent %s is ready", self.agent_name)

    async def stop(self) -> None:
        """Stop the agent gracefully."""
        logger.info("Stopping agent %s (%s)", self.agent_name, self.agent_id)
        self._is_ready = False
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        await self.on_stop()
        logger.info("Agent %s stopped", self.agent_name)

    async def on_start(self) -> None:
        """Hook for subclasses to perform initialisation."""

    async def on_stop(self) -> None:
        """Hook for subclasses to perform cleanup."""

    # ── Health Probes (T021a) ─────────────────────────────────────────────

    def get_health(self) -> HealthProbeResponse:
        """Return current health probe status.

        Readiness: agent has completed initialisation and can serve requests.
        Liveness: agent process is alive (not deadlocked).

        Polled by ACA at configurable interval (default 30s per FR-024).
        """
        uptime = time.monotonic() - self._start_time
        return HealthProbeResponse(
            agentId=self.agent_id,
            agentName=self.agent_name,
            readiness=ProbeStatus.PASSING if self._is_ready else ProbeStatus.FAILING,
            liveness=ProbeStatus.PASSING if self._is_alive else ProbeStatus.FAILING,
            timestamp=datetime.now(timezone.utc).isoformat(),
            uptimeSeconds=round(uptime, 2),
        )

    # ── Heartbeat Loop ────────────────────────────────────────────────────

    async def _heartbeat_loop(self) -> None:
        """Emit heartbeat at configured interval (default 30s)."""
        while True:
            try:
                await asyncio.sleep(self.heartbeat_interval_seconds)
                await self._send_heartbeat()
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Heartbeat failed for agent %s", self.agent_id)

    async def _send_heartbeat(self) -> None:
        """Send heartbeat to the registry API.

        Subclasses may override to include resource metrics.
        """
        logger.debug("Heartbeat: agent=%s", self.agent_id)

    # ── A2A Call with Circuit Breaker (T021b) ─────────────────────────────

    async def call_agent(
        self,
        target_agent_url: str,
        payload: dict[str, Any],
        *,
        correlation_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Make a synchronous A2A call to another agent with circuit breaker.

        Raises ``CircuitOpenError`` if the circuit is open and no requests
        are allowed through.
        """
        if not self.circuit_breaker.allow_request():
            msg = (
                f"Circuit breaker is open for calls from {self.agent_id}. "
                f"Retry after cool-down period."
            )
            raise CircuitOpenError(msg)

        try:
            result = await self._execute_a2a_call(target_agent_url, payload, correlation_id)
            self.circuit_breaker.record_success()
            return result
        except Exception as exc:
            self.circuit_breaker.record_failure()
            raise

    async def _execute_a2a_call(
        self,
        target_url: str,
        payload: dict[str, Any],
        correlation_id: Optional[str],
    ) -> dict[str, Any]:
        """Execute the actual A2A HTTP call.

        Subclasses should override this with real HTTP client logic.
        """
        raise NotImplementedError(
            "Subclasses must implement _execute_a2a_call for A2A communication."
        )


class CircuitOpenError(Exception):
    """Raised when a call is attempted while the circuit breaker is open."""
