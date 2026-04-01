"""OpenTelemetry configuration for distributed tracing.

Exports traces and metrics to Application Insights via the
Azure Monitor OpenTelemetry exporter.
"""

import logging

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from src.app.config import get_settings

logger = logging.getLogger(__name__)

_tracer: trace.Tracer | None = None


def configure_telemetry() -> None:
    """Set up OpenTelemetry with Azure Monitor exporter."""
    settings = get_settings()
    connection_string = settings.applicationinsights_connection_string

    resource = Resource.create(
        {
            "service.name": "voice-gateway",
            "service.namespace": "avis-prototype",
            "deployment.environment": "dev",
        }
    )

    provider = TracerProvider(resource=resource)

    if connection_string:
        try:
            from azure.monitor.opentelemetry.exporter import (
                AzureMonitorTraceExporter,
            )

            exporter = AzureMonitorTraceExporter(
                connection_string=connection_string
            )
            provider.add_span_processor(BatchSpanProcessor(exporter))
            logger.info("Azure Monitor trace exporter configured")
        except Exception as e:
            logger.warning("Failed to configure Azure Monitor exporter: %s", e)
    else:
        logger.info("No App Insights connection string; traces local only")

    trace.set_tracer_provider(provider)


def get_tracer() -> trace.Tracer:
    """Return the application tracer instance."""
    global _tracer
    if _tracer is None:
        _tracer = trace.get_tracer("voice-gateway", "1.0.0")
    return _tracer