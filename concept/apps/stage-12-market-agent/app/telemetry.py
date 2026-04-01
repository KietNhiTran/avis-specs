"""OpenTelemetry configuration for distributed tracing and metrics."""

import structlog
from azure.monitor.opentelemetry import configure_azure_monitor
from app.config import get_settings

logger = structlog.get_logger()


def configure_telemetry() -> None:
    """Initialize OpenTelemetry with Azure Monitor exporter."""
    settings = get_settings()
    connection_string = settings.applicationinsights_connection_string

    if not connection_string:
        logger.warning("Application Insights connection string not set; telemetry disabled")
        return

    configure_azure_monitor(
        connection_string=connection_string,
        enable_live_metrics=True,
    )
    logger.info("OpenTelemetry configured with Azure Monitor")