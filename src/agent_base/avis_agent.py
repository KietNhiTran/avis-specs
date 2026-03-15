"""AVIS Base Agent class extending Microsoft Agent Framework BaseAgent.

Tasks: T019, T021a, T021b (Phase 2), T049a, T051 (Phase 7 — US5)

Provides:
- Base agent class extending Microsoft Agent Framework ``BaseAgent``
- A2A inter-agent calls via framework ``A2AAgent`` with circuit breaker
- Health probe endpoint (readiness/liveness) polled by ACA
- Circuit breaker for agent-to-agent synchronous A2A calls
- OAuth 2.0 client credentials for agent-to-agent auth (T049a)
- Managed Identity token acquisition for Azure services (T051)
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from enum import Enum
from typing import Any, AsyncIterable, Optional

from pydantic import BaseModel, Field, PrivateAttr

from agent_framework import (
    AgentResponse,
    AgentResponseUpdate,
    AgentThread,
    BaseAgent,
)
from agent_framework.a2a import A2AAgent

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

    model_config = {"populate_by_name": True}

    agent_id: str = Field(..., alias="agentId")
    agent_name: str = Field(..., alias="agentName")
    readiness: ProbeStatus
    liveness: ProbeStatus
    timestamp: str
    uptime_seconds: float = Field(..., alias="uptimeSeconds")


# ── Base Agent Class ──────────────────────────────────────────────────────────


class AvisAgent(BaseAgent):
    """AVIS base agent class extending Microsoft Agent Framework ``BaseAgent``.

    All AVIS domain agents extend this class to gain:

    - Microsoft Agent Framework ``BaseAgent`` semantics (``run`` / ``run_stream``)
    - A2A inter-agent calls via framework ``A2AAgent`` with circuit breaker
    - Platform connectivity (registry, Service Bus, App Config)
    - Health probe endpoint (readiness + liveness)
    - Heartbeat loop for ACA health monitoring

    ``name`` and ``description`` are forwarded to the framework ``BaseAgent``.
    AVIS-specific fields (``agent_id``, platform endpoints, circuit breaker
    tuning) are declared as Pydantic model fields alongside the framework
    fields.

    Subclasses **must** override ``run()`` to provide domain-specific logic
    (e.g. climate analysis, agronomic advisory generation).  Override
    ``run_stream()`` when streaming responses are required.
    """

    model_config = {"populate_by_name": True}

    # ── AVIS-specific Pydantic model fields ───────────────────────────────

    agent_id: str = Field(
        ...,
        alias="agentId",
        description="Unique identifier for this agent instance.",
    )
    registry_url: str = Field(
        ...,
        alias="registryUrl",
        description="URL of the AVIS agent registry API.",
    )
    service_bus_namespace: str = Field(
        ...,
        alias="serviceBusNamespace",
        description="Azure Service Bus namespace for pub/sub messaging.",
    )
    app_config_endpoint: str = Field(
        ...,
        alias="appConfigEndpoint",
        description="Azure App Configuration endpoint for feature flags.",
    )
    credential: Any = Field(
        default=None,
        exclude=True,
        description="Azure credential (excluded from serialisation).",
    )
    heartbeat_interval_seconds: int = Field(
        default=30,
        alias="heartbeatIntervalSeconds",
        description="Interval in seconds between heartbeat emissions.",
    )
    circuit_breaker_failures: int = Field(
        default=5,
        alias="circuitBreakerFailures",
        description="Consecutive failures before circuit opens.",
    )
    circuit_breaker_cool_down: float = Field(
        default=60.0,
        alias="circuitBreakerCoolDown",
        description="Seconds to wait before half-open probe.",
    )

    # ── Private runtime attributes (not serialised) ───────────────────────

    _start_time: float = PrivateAttr()
    _is_ready: bool = PrivateAttr(default=False)
    _is_alive: bool = PrivateAttr(default=True)
    _heartbeat_task: Optional[asyncio.Task[None]] = PrivateAttr(default=None)
    _circuit_breaker: CircuitBreaker = PrivateAttr()

    def model_post_init(self, __context: Any) -> None:
        """Initialise runtime state after Pydantic model construction."""
        super().model_post_init(__context)
        self._start_time = time.monotonic()
        self._circuit_breaker = CircuitBreaker(
            failure_threshold=self.circuit_breaker_failures,
            cool_down_seconds=self.circuit_breaker_cool_down,
        )
        logger.info(
            "AvisAgent initialised: id=%s name=%s registry=%s",
            self.agent_id,
            self.name,
            self.registry_url,
        )

    # ── Framework run() / run_stream() hooks ──────────────────────────────

    async def run(
        self,
        messages: str | list[Any],
        *,
        thread: Optional[AgentThread] = None,
        **kwargs: Any,
    ) -> AgentResponse:
        """Process messages and return a response.

        Subclasses **must** override this method to provide domain-specific
        agent logic (e.g. climate analysis, agronomic advisory generation).

        Parameters
        ----------
        messages:
            Input message string or list of ``ChatMessage`` objects.
        thread:
            Optional ``AgentThread`` for conversational context.
        **kwargs:
            Additional keyword arguments forwarded by the framework.

        Returns
        -------
        AgentResponse
            The agent's response containing generated content.
        """
        raise NotImplementedError(
            f"Agent '{self.name}' ({self.agent_id}) must implement run(). "
            f"Override this method to provide domain-specific logic."
        )

    async def run_stream(
        self,
        messages: str | list[Any],
        *,
        thread: Optional[AgentThread] = None,
        **kwargs: Any,
    ) -> AsyncIterable[AgentResponseUpdate]:
        """Process messages and yield streaming response updates.

        Subclasses **should** override this method when streaming responses
        are required.  The default implementation raises ``NotImplementedError``.

        Parameters
        ----------
        messages:
            Input message string or list of ``ChatMessage`` objects.
        thread:
            Optional ``AgentThread`` for conversational context.
        **kwargs:
            Additional keyword arguments forwarded by the framework.

        Yields
        ------
        AgentResponseUpdate
            Incremental response updates streamed to the caller.
        """
        raise NotImplementedError(
            f"Agent '{self.name}' ({self.agent_id}) does not support streaming. "
            f"Override run_stream() to enable streaming responses."
        )
        # Unreachable, but keeps the type checker happy for AsyncIterable.
        yield  # type: ignore[misc]  # pragma: no cover

    # ── Lifecycle ─────────────────────────────────────────────────────────

    async def start(self) -> None:
        """Start the agent — perform initialisation and begin heartbeat loop."""
        logger.info("Starting agent %s (%s)", self.name, self.agent_id)
        await self.on_start()
        self._is_ready = True
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        logger.info("Agent %s is ready", self.name)

    async def stop(self) -> None:
        """Stop the agent gracefully."""
        logger.info("Stopping agent %s (%s)", self.name, self.agent_id)
        self._is_ready = False
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        await self.on_stop()
        logger.info("Agent %s stopped", self.name)

    async def on_start(self) -> None:
        """Hook for subclasses to perform initialisation (e.g. load models)."""

    async def on_stop(self) -> None:
        """Hook for subclasses to perform cleanup (e.g. close connections)."""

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
            agentName=self.name,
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

    @property
    def circuit_breaker(self) -> CircuitBreaker:
        """Expose the circuit breaker for inspection and testing."""
        return self._circuit_breaker

    async def call_agent(
        self,
        target_agent_url: str,
        message: str,
        *,
        target_name: str = "remote-agent",
        target_description: str = "Remote AVIS agent",
        thread: Optional[AgentThread] = None,
        correlation_id: Optional[str] = None,
    ) -> AgentResponse:
        """Make a synchronous A2A call to another agent with circuit breaker.

        Uses the framework ``A2AAgent`` wrapper for standards-compliant A2A
        protocol communication.  The call is guarded by the AVIS circuit
        breaker (FR-026): if the circuit is open, ``CircuitOpenError`` is
        raised immediately without issuing a network request.

        Parameters
        ----------
        target_agent_url:
            Base URL of the target agent
            (e.g. ``https://climate-agent.internal``).
        message:
            The message payload to send to the target agent.
        target_name:
            Human-readable name for the ``A2AAgent`` wrapper.
        target_description:
            Description for the ``A2AAgent`` wrapper.
        thread:
            Optional ``AgentThread`` for conversational context.
        correlation_id:
            Optional correlation ID for distributed tracing (logged but
            propagated via OpenTelemetry context automatically).

        Returns
        -------
        AgentResponse
            The response from the remote agent.

        Raises
        ------
        CircuitOpenError
            If the circuit breaker is open and no requests are allowed.
        """
        if not self._circuit_breaker.allow_request():
            msg = (
                f"Circuit breaker is open for calls from {self.agent_id}. "
                f"Retry after cool-down period."
            )
            raise CircuitOpenError(msg)

        if correlation_id:
            logger.info(
                "A2A call: source=%s target=%s correlation_id=%s",
                self.agent_id,
                target_agent_url,
                correlation_id,
            )

        try:
            remote_agent = A2AAgent(
                name=target_name,
                description=target_description,
                url=target_agent_url,
            )
            result = await remote_agent.run(message, thread=thread)
            self._circuit_breaker.record_success()
            return result
        except Exception:
            self._circuit_breaker.record_failure()
            raise

    # ── OAuth 2.0 Client Credentials (T049a) ─────────────────────────────

    async def get_agent_token(
        self,
        target_audience: str,
    ) -> str:
        """Obtain an OAuth 2.0 access token for agent-to-agent auth.

        Each agent's Managed Identity obtains tokens scoped to the
        target agent's audience (FR-017a).

        Parameters
        ----------
        target_audience:
            The audience (scope) of the target agent's Entra ID app
            registration.

        Returns
        -------
        str
            Bearer token for authenticating to the target agent.
        """
        if self.credential is None:
            raise RuntimeError(
                "No Azure credential configured — cannot acquire token"
            )

        try:
            token = self.credential.get_token(
                f"{target_audience}/.default"
            )
            if asyncio.iscoroutine(token):
                token = await token
            logger.debug(
                "Acquired token for agent %s → audience %s",
                self.agent_id,
                target_audience,
            )
            return token.token
        except Exception as exc:
            logger.error(
                "Failed to acquire token for %s → %s: %s",
                self.agent_id,
                target_audience,
                exc,
            )
            raise

    # ── Managed Identity Token Acquisition (T051) ─────────────────────────

    async def get_service_token(
        self,
        resource: str,
    ) -> str:
        """Acquire a token for an Azure service via Managed Identity.

        Supports token acquisition for:
        - Service Bus (``https://servicebus.azure.net``)
        - App Configuration (``https://azconfig.io``)
        - Key Vault (``https://vault.azure.net``)
        - Fabric OneLake (``https://storage.azure.com``)

        Parameters
        ----------
        resource:
            The Azure resource URI to acquire a token for.

        Returns
        -------
        str
            Access token for the specified Azure service.
        """
        if self.credential is None:
            raise RuntimeError(
                "No Azure credential configured — cannot acquire "
                "Managed Identity token"
            )

        try:
            token = self.credential.get_token(f"{resource}/.default")
            if asyncio.iscoroutine(token):
                token = await token
            logger.debug(
                "Acquired Managed Identity token for %s → %s",
                self.agent_id,
                resource,
            )
            return token.token
        except Exception as exc:
            logger.error(
                "Managed Identity token acquisition failed for %s → %s: %s",
                self.agent_id,
                resource,
                exc,
            )
            raise


class CircuitOpenError(Exception):
    """Raised when a call is attempted while the circuit breaker is open."""
