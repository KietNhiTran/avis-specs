"""OpenTelemetry configuration for distributed tracing and metrics."""

from __future__ import annotations

import logging

from app.config import get_settings

logger = logging.getLogger(__name__)


def configure_telemetry(service_name: str) -> None:
    """Set up OpenTelemetry with Azure Monitor exporter.

    No-ops gracefully if the connection string is not set or packages are missing.
    """
    settings = get_settings()
    connection_string = settings.applicationinsights_connection_string

    if not connection_string:
        logger.info("APPLICATIONINSIGHTS_CONNECTION_STRING not set — telemetry disabled")
        return

    try:
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.sdk.resources import Resource, SERVICE_NAME
        from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter

        resource = Resource.create({SERVICE_NAME: service_name})
        tracer_provider = TracerProvider(resource=resource)

        exporter = AzureMonitorTraceExporter(connection_string=connection_string)
        tracer_provider.add_span_processor(BatchSpanProcessor(exporter))

        trace.set_tracer_provider(tracer_provider)
        logger.info("OpenTelemetry configured with Azure Monitor exporter for '%s'", service_name)

    except ImportError:
        logger.warning("OpenTelemetry packages not fully installed — telemetry disabled")
    except Exception as exc:
        logger.warning("Failed to configure telemetry: %s", str(exc))