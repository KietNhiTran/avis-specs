"""OpenTelemetry + Azure Monitor telemetry bootstrap for the Dashboard."""
from __future__ import annotations

import logging
import os

from opentelemetry.sdk.resources import Resource

from dashboard_app.config import get_settings

logger = logging.getLogger(__name__)


def setup_telemetry() -> None:
    """Configure OpenTelemetry with Azure Monitor exporter."""
    settings = get_settings()

    os.environ.setdefault("OTEL_SERVICE_NAME", settings.service_name)

    conn_str = settings.applicationinsights_connection_string
    if conn_str:
        try:
            from azure.monitor.opentelemetry import configure_azure_monitor

            resource = Resource.create({
                "service.name": settings.service_name,
                "service.version": settings.service_version,
                "service.instance.id": os.environ.get("CONTAINER_APP_REVISION", "local"),
            })
            configure_azure_monitor(
                connection_string=conn_str,
                logger_name="dashboard_app",
                resource=resource,
            )
            logging.getLogger("dashboard_app").setLevel(logging.INFO)
            logger.info("Azure Monitor telemetry configured — cloud_RoleName=%s", settings.service_name)
        except Exception:
            logger.warning("Failed to configure Azure Monitor — continuing without", exc_info=True)
    else:
        logger.info("No App Insights connection string — Azure Monitor telemetry disabled")
