"""Application Insights client for querying distributed traces and metrics."""

import re
import logging
from functools import lru_cache
from datetime import timedelta

from azure.monitor.query import LogsQueryClient, LogsQueryStatus, MetricsQueryClient
from azure.core.exceptions import HttpResponseError, ClientAuthenticationError

from app.identity import get_credential
from app.config import get_settings
from app.models.flows import TraceSpan, OrchestrationFlow

logger = logging.getLogger(__name__)

# Strict regex: only hex chars and hyphens, 32-36 chars (standard trace ID / GUID)
_OPERATION_ID_PATTERN = re.compile(r"^[a-fA-F0-9\-]{32,36}$")


def _validate_operation_id(operation_id: str) -> str:
    """Validate operation ID to prevent KQL injection."""
    if not _OPERATION_ID_PATTERN.match(operation_id):
        raise ValueError(
            f"Invalid operation_id format: must be 32-36 hex characters/hyphens. "
            f"Got: '{operation_id[:20]}...'"
        )
    return operation_id


@lru_cache()
def get_logs_client() -> LogsQueryClient:
    """Create and cache a Log Analytics query client."""
    credential = get_credential()
    logger.info("Initializing LogsQueryClient")
    return LogsQueryClient(credential=credential)


def query_orchestration_flow(operation_id: str) -> OrchestrationFlow:
    """
    Query distributed traces for a specific orchestration flow.

    Args:
        operation_id: The operation ID (trace ID) to query.

    Returns:
        OrchestrationFlow with all spans for that operation.
    """
    settings = get_settings()
    safe_op_id = _validate_operation_id(operation_id)

    if not settings.log_analytics_workspace_id:
        logger.warning("LOG_ANALYTICS_WORKSPACE_ID not configured; returning empty flow")
        return OrchestrationFlow(operation_id=operation_id)

    client = get_logs_client()

    # KQL query to get all spans for an operation
    # Using validated hex-only operation_id — safe for string interpolation in KQL
    query = (
        "dependencies "
        "| union requests "
        f"| where operation_Id == '{safe_op_id}' "
        "| project "
        "    operation_Id, id, operation_ParentId, name, "
        "    duration, success, cloud_RoleName, timestamp, customDimensions "
        "| order by timestamp asc "
        "| take 200"
    )

    try:
        response = client.query_workspace(
            workspace_id=settings.log_analytics_workspace_id,
            query=query,
            timespan=timedelta(hours=24),
        )

        if response.status != LogsQueryStatus.SUCCESS:
            logger.warning("Log query returned status: %s", response.status)
            return OrchestrationFlow(operation_id=operation_id)

        spans: list[TraceSpan] = []
        total_duration = 0.0
        error_count = 0

        for table in response.tables:
            for row in table.rows:
                row_dict = dict(zip([col.name for col in table.columns], row))

                duration_ms = float(row_dict.get("duration", 0))
                is_success = row_dict.get("success", "True")
                status = "ok" if str(is_success).lower() == "true" else "error"

                if status == "error":
                    error_count += 1

                total_duration = max(total_duration, duration_ms)

                span = TraceSpan(
                    operation_id=str(row_dict.get("operation_Id", "")),
                    span_id=str(row_dict.get("id", "")),
                    parent_id=str(row_dict.get("operation_ParentId", "")) or None,
                    name=str(row_dict.get("name", "")),
                    duration_ms=duration_ms,
                    status=status,
                    service_name=str(row_dict.get("cloud_RoleName", "")) or None,
                    timestamp=str(row_dict.get("timestamp", "")) if row_dict.get("timestamp") else None,
                )
                spans.append(span)

        return OrchestrationFlow(
            operation_id=operation_id,
            total_duration_ms=total_duration,
            span_count=len(spans),
            spans=spans,
            error_count=error_count,
        )

    except ClientAuthenticationError:
        logger.error(
            "Authentication failed for Log Analytics. "
            "Verify managed identity has 'Monitoring Reader' role."
        )
        raise
    except HttpResponseError as e:
        logger.error("Log Analytics query error: %s", str(e))
        raise


def query_custom_metrics(metric_names: list[str] | None = None) -> list[dict]:
    """
    Query custom metrics from App Insights via Log Analytics.

    Returns recent custom metric values.
    """
    settings = get_settings()

    if not settings.log_analytics_workspace_id:
        logger.warning("LOG_ANALYTICS_WORKSPACE_ID not configured; returning empty metrics")
        return []

    client = get_logs_client()

    query = (
        "customMetrics "
        "| where timestamp > ago(1h) "
        "| summarize avg(value) by name "
        "| project name, avg_value "
        "| take 50"
    )

    try:
        response = client.query_workspace(
            workspace_id=settings.log_analytics_workspace_id,
            query=query,
            timespan=timedelta(hours=1),
        )

        if response.status != LogsQueryStatus.SUCCESS:
            return []

        results = []
        for table in response.tables:
            for row in table.rows:
                row_dict = dict(zip([col.name for col in table.columns], row))
                results.append({
                    "name": row_dict.get("name", ""),
                    "value": float(row_dict.get("avg_value", 0)),
                })

        return results

    except (ClientAuthenticationError, HttpResponseError) as e:
        logger.error("Metrics query error: %s", str(e))
        return []