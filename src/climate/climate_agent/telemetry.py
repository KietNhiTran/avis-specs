"""OpenTelemetry + Azure Monitor telemetry bootstrap for the Climate Agent."""
from __future__ import annotations

import logging
import os

from agent_framework.observability import configure_otel_providers
from opentelemetry.sdk.resources import Resource

from climate_agent.config import get_settings

logger = logging.getLogger(__name__)


def setup_telemetry() -> None:
    """Configure OpenTelemetry with Azure Monitor exporter.

    Calls the Agent Framework's built-in ``configure_otel_providers()`` and
    layers on Azure Monitor if a connection string is available.
    """
    settings = get_settings()

    # Set OTEL_SERVICE_NAME so cloud_RoleName appears correctly in App Insights
    os.environ.setdefault("OTEL_SERVICE_NAME", settings.service_name)

    # Agent Framework OTel setup (traces + metrics providers)
    configure_otel_providers()

    # Reduce OTel batch processor export timeouts (default 30s → 10s)
    # so exports fail fast instead of blocking threads for 5 minutes.
    os.environ.setdefault("OTEL_BSP_EXPORT_TIMEOUT", "10000")
    os.environ.setdefault("OTEL_BLRP_EXPORT_TIMEOUT", "10000")
    # Reduce Azure SDK HTTP transport timeouts (default 300s → 10s)
    os.environ.setdefault("AZURE_MONITOR_OPENTELEMETRY_CONNECTION_TIMEOUT", "10")
    os.environ.setdefault("AZURE_MONITOR_OPENTELEMETRY_READ_TIMEOUT", "10")

    conn_str = settings.applicationinsights_connection_string
    if conn_str:
        try:
            from azure.monitor.opentelemetry import configure_azure_monitor

            # Explicit resource ensures cloud_RoleName is never null
            resource = Resource.create({
                "service.name": settings.service_name,
                "service.version": settings.service_version,
                "service.instance.id": os.environ.get("CONTAINER_APP_REVISION", "local"),
            })
            configure_azure_monitor(
                connection_string=conn_str,
                logger_name="climate_agent",
                resource=resource,
            )
            # Ensure INFO+ logs flow to the App Insights traces table
            logging.getLogger("climate_agent").setLevel(logging.INFO)
            logger.info("Azure Monitor telemetry configured — cloud_RoleName=%s", settings.service_name)
        except Exception:
            logger.warning("Failed to configure Azure Monitor — continuing without", exc_info=True)
    else:
        logger.info("No App Insights connection string — Azure Monitor telemetry disabled")
