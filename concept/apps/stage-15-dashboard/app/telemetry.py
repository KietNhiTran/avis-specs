"""OpenTelemetry configuration for Azure Monitor.

Single responsibility: configure distributed tracing and metrics export.
"""

import logging

from fastapi import FastAPI
from app.config import get_settings

logger = logging.getLogger(__name__)


def configure_telemetry(app: FastAPI) -> None:
    """Set up OpenTelemetry with Azure Monitor exporter."""
    settings = get_settings()
    if not settings.applicationinsights_connection_string:
        logger.warning("App Insights connection string not set; telemetry disabled.")
        return

    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry import trace

        exporter = AzureMonitorTraceExporter(
            connection_string=settings.applicationinsights_connection_string
        )
        provider = TracerProvider()
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
        FastAPIInstrumentor.instrument_app(app)
        logger.info("OpenTelemetry configured with Azure Monitor exporter.")
    except ImportError:
        logger.warning("OpenTelemetry packages not available; telemetry disabled.")
    except Exception as e:
        logger.error("Failed to configure telemetry: %s", str(e))