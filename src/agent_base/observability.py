"""OpenTelemetry and Application Insights observability bootstrap.

Tasks: T020 (Phase 2), T042 (Phase 5 — US3)

Provides:
- Telemetry configuration delegating to Agent Framework ``configure_otel``
- Structured logging with JSON format for Azure Monitor log ingestion
- Health event emission with custom metrics (T042)
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Optional

logger = logging.getLogger(__name__)


def configure_logging(
    *,
    level: str = "INFO",
    json_format: bool = True,
    service_name: Optional[str] = None,
) -> None:
    """Configure structured logging for AVIS agents.

    Uses JSON format by default for Azure Monitor log ingestion.
    Falls back to standard text format when ``json_format=False``.

    This is separate from OpenTelemetry tracing — it configures the
    Python ``logging`` module for structured output that can be
    ingested by Azure Monitor alongside framework-managed traces.
    """
    log_level = getattr(logging, level.upper(), None)
    if log_level is None:
        logger.warning("Unknown log level '%s', defaulting to INFO", level)
        log_level = logging.INFO

    if json_format:
        fmt = (
            '{"timestamp":"%(asctime)s",'
            '"level":"%(levelname)s",'
            '"logger":"%(name)s",'
            '"message":"%(message)s",'
            '"service":"' + (service_name or "avis-agent") + '"}'
        )
    else:
        fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

    logging.basicConfig(
        level=log_level,
        format=fmt,
        datefmt="%Y-%m-%dT%H:%M:%S%z",
        stream=sys.stdout,
        force=True,
    )
    logger.info("Logging configured: level=%s json=%s", level, json_format)


def configure_telemetry(
    *,
    connection_string: Optional[str] = None,
    service_name: Optional[str] = None,
    service_version: Optional[str] = None,
    use_console_exporter: bool = False,
) -> None:
    """Bootstrap OpenTelemetry using Microsoft Agent Framework.

    Delegates to ``agent_framework.observability.configure_otel`` for
    consistent distributed tracing setup.  The framework automatically
    traces agent invocations, LLM calls, and tool executions.

    When an Application Insights connection string is provided (or set
    via the ``APPLICATIONINSIGHTS_CONNECTION_STRING`` environment
    variable), traces are exported to Azure Monitor.  For local
    development, pass ``use_console_exporter=True`` to print spans to
    stdout.

    Parameters
    ----------
    connection_string:
        Application Insights connection string.  Falls back to the
        ``APPLICATIONINSIGHTS_CONNECTION_STRING`` environment variable.
    service_name:
        Logical service name attached to all emitted spans.
    service_version:
        Service version recorded as a resource attribute.
    use_console_exporter:
        If ``True``, spans are printed to stdout for local debugging
        even when no connection string is available.
    """
    conn_str = connection_string or os.environ.get(
        "APPLICATIONINSIGHTS_CONNECTION_STRING"
    )

    if not conn_str and not use_console_exporter:
        logger.warning(
            "No Application Insights connection string found and console "
            "exporter is disabled.  Telemetry export is disabled.  Set "
            "APPLICATIONINSIGHTS_CONNECTION_STRING or pass "
            "use_console_exporter=True to enable."
        )
        return

    try:
        from agent_framework.observability import configure_otel

        # Build kwargs — only include connection_string when available
        # to avoid passing None to the framework function.
        otel_kwargs: dict[str, object] = {
            "service_name": service_name or "avis-agent",
            "use_console_exporter": use_console_exporter,
        }
        if conn_str:
            otel_kwargs["connection_string"] = conn_str

        configure_otel(**otel_kwargs)  # type: ignore[arg-type]

        logger.info(
            "OpenTelemetry configured via Agent Framework configure_otel: "
            "service=%s version=%s console=%s",
            service_name or "avis-agent",
            service_version or "unknown",
            use_console_exporter,
        )

    except ImportError:
        logger.warning(
            "agent-framework-a2a package not installed — cannot import "
            "agent_framework.observability.configure_otel.  Install "
            "'agent-framework-a2a' to enable OpenTelemetry tracing."
        )


# ── Health Event Metrics (T042) ──────────────────────────────────────────────


class HealthMetricsEmitter:
    """Emit health event custom metrics via OpenTelemetry.

    Custom metrics emitted every heartbeat interval:
    - ``avis.agent.status`` gauge (1=active, 0=inactive/error)
    - ``avis.agent.cpu_pct`` gauge (CPU usage percentage)
    - ``avis.agent.memory_mb`` gauge (memory usage in MB)
    """

    def __init__(self, agent_id: str, agent_name: str) -> None:
        self._agent_id = agent_id
        self._agent_name = agent_name
        self._meter = None
        self._status_gauge = None
        self._cpu_gauge = None
        self._memory_gauge = None
        self._initialise_metrics()

    def _initialise_metrics(self) -> None:
        """Initialise OpenTelemetry metrics instruments."""
        try:
            from opentelemetry import metrics

            self._meter = metrics.get_meter(
                "avis.agent.health",
                version="0.1.0",
            )

            self._status_gauge = self._meter.create_up_down_counter(
                name="avis.agent.status",
                description="Agent status (1=active, 0=inactive/error)",
                unit="1",
            )
            self._cpu_gauge = self._meter.create_histogram(
                name="avis.agent.cpu_pct",
                description="Agent CPU usage percentage",
                unit="%",
            )
            self._memory_gauge = self._meter.create_histogram(
                name="avis.agent.memory_mb",
                description="Agent memory usage in MB",
                unit="MB",
            )
            logger.info(
                "Health metrics initialised for agent %s", self._agent_id
            )
        except ImportError:
            logger.warning(
                "opentelemetry package not installed — health metrics disabled"
            )

    def emit_heartbeat_metrics(
        self,
        *,
        is_active: bool,
        cpu_pct: Optional[float] = None,
        memory_mb: Optional[int] = None,
    ) -> None:
        """Emit health metrics for a heartbeat event.

        Parameters
        ----------
        is_active:
            Whether the agent is currently active.
        cpu_pct:
            CPU usage percentage (0–100).
        memory_mb:
            Memory usage in MB.
        """
        attributes = {
            "agent.id": self._agent_id,
            "agent.name": self._agent_name,
        }

        if self._status_gauge:
            self._status_gauge.add(
                1 if is_active else -1, attributes=attributes
            )

        if cpu_pct is not None and self._cpu_gauge:
            self._cpu_gauge.record(cpu_pct, attributes=attributes)

        if memory_mb is not None and self._memory_gauge:
            self._memory_gauge.record(memory_mb, attributes=attributes)

        logger.debug(
            "Health metrics emitted: agent=%s active=%s cpu=%.1f mem=%s",
            self._agent_id,
            is_active,
            cpu_pct or 0.0,
            memory_mb,
        )
