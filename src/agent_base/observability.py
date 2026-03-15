"""OpenTelemetry and Application Insights observability bootstrap.

Task: T020 (Phase 2)

Provides:
- AzureMonitorTraceExporter configuration
- Correlation ID propagation (W3C traceparent)
- Structured logging with JSON format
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
) -> None:
    """Bootstrap OpenTelemetry with Azure Monitor exporter.

    Configures:
    - TracerProvider with AzureMonitorTraceExporter
    - W3C traceparent propagation for correlation ID mapping
    - Resource attributes (service name and version)

    The Application Insights connection string is read from the
    ``APPLICATIONINSIGHTS_CONNECTION_STRING`` environment variable if not
    provided explicitly.

    NOTE: This function requires the ``azure-monitor-opentelemetry-exporter``
    and ``opentelemetry-sdk`` packages. If they are not installed, telemetry
    is skipped with a warning (allowing local development without Azure).
    """
    conn_str = connection_string or os.environ.get(
        "APPLICATIONINSIGHTS_CONNECTION_STRING"
    )

    if not conn_str:
        logger.warning(
            "No Application Insights connection string found. "
            "Telemetry export is disabled. Set APPLICATIONINSIGHTS_CONNECTION_STRING "
            "to enable."
        )
        return

    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter

        resource = Resource.create(
            {
                "service.name": service_name or "avis-agent",
                "service.version": service_version or "0.1.0",
            }
        )

        tracer_provider = TracerProvider(resource=resource)
        exporter = AzureMonitorTraceExporter(connection_string=conn_str)
        tracer_provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(tracer_provider)

        logger.info(
            "OpenTelemetry configured with Azure Monitor exporter: service=%s",
            service_name or "avis-agent",
        )

    except ImportError:
        logger.warning(
            "OpenTelemetry or Azure Monitor exporter packages not installed. "
            "Install 'opentelemetry-sdk' and 'azure-monitor-opentelemetry-exporter' "
            "to enable telemetry."
        )
