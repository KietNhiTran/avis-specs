"""Application Insights query client for the Operations Dashboard.

Uses the Azure Monitor Query SDK with DefaultAzureCredential
(Monitoring Reader role) to run KQL queries against App Insights.
"""
from __future__ import annotations

import logging
import re
from datetime import timedelta
from typing import Any

from azure.core.exceptions import HttpResponseError
from azure.identity import DefaultAzureCredential
from azure.monitor.query import LogsQueryClient, LogsQueryStatus

from dashboard_app.config import get_settings

logger = logging.getLogger(__name__)

# Extract workspace ID from connection string
_IKEY_PATTERN = re.compile(r"InstrumentationKey=([^;]+)")


class AppInsightsReader:
    """Query Application Insights for dashboard panels."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = LogsQueryClient(credential=DefaultAzureCredential())
        # Extract the workspace ID from the connection string
        # Format: InstrumentationKey=...;IngestionEndpoint=...
        self._conn_str = settings.applicationinsights_connection_string
        self._workspace_id = ""  # Set via configure()

    def configure(self, workspace_id: str) -> None:
        """Set the Log Analytics workspace ID for queries."""
        self._workspace_id = workspace_id

    def check_health(self) -> bool:
        """Quick connectivity check — run a trivial query."""
        if not self._workspace_id:
            return False
        try:
            self._query("print 'ok'", timedelta(minutes=5))
            return True
        except Exception:
            return False

    def _query(
        self,
        kql: str,
        timespan: timedelta,
    ) -> list[dict[str, Any]]:
        """Execute a KQL query and return rows as dicts."""
        if not self._workspace_id:
            raise RuntimeError("App Insights workspace ID not configured")

        try:
            response = self._client.query_workspace(
                workspace_id=self._workspace_id,
                query=kql,
                timespan=timespan,
            )
        except HttpResponseError as e:
            # Handle missing tables (SEM0100) — occurs when App Insights
            # hasn't ingested data yet or workspace isn't linked.
            if "SemanticError" in str(e) or "SEM0100" in str(e):
                logger.warning(
                    "KQL table not found (no telemetry ingested yet): %s",
                    e.message,
                )
                return []
            raise

        if response.status == LogsQueryStatus.SUCCESS:
            rows: list[dict[str, Any]] = []
            for table in response.tables:
                columns = [col.name for col in table.columns]
                for row in table.rows:
                    rows.append(dict(zip(columns, row)))
            return rows
        logger.warning("KQL query partial/failed: %s", response.status)
        return []

    # --- System Health (#64) ---

    def get_service_health(self, minutes: int = 5) -> list[dict[str, Any]]:
        """Get per-service health metrics from requests table."""
        kql = f"""
        requests
        | where timestamp > ago({minutes}m)
        | summarize
            requestCount = count(),
            successCount = countif(success == true),
            p50 = percentile(duration, 50),
            p95 = percentile(duration, 95),
            p99 = percentile(duration, 99),
            errorRate = round(100.0 * countif(resultCode startswith "5") / count(), 2)
          by cloud_RoleName
        | project
            cloud_RoleName,
            requestCount,
            successCount,
            p50 = round(p50, 1),
            p95 = round(p95, 1),
            p99 = round(p99, 1),
            errorRate,
            requestsPerMinute = round(todouble(requestCount) / {minutes}, 1)
        """
        return self._query(kql, timedelta(minutes=minutes))

    def get_dependency_health(self, minutes: int = 5) -> list[dict[str, Any]]:
        """Get dependency health from dependencies table."""
        kql = f"""
        dependencies
        | where timestamp > ago({minutes}m)
        | summarize
            totalCalls = count(),
            successCalls = countif(success == true),
            avgDuration = round(avg(duration), 1)
          by type, target
        | extend successRate = round(100.0 * successCalls / totalCalls, 2)
        | project type, target, totalCalls, successRate, avgDuration
        """
        return self._query(kql, timedelta(minutes=minutes))

    # --- Orchestration Flow (#68) ---

    def get_recent_orchestration_sessions(
        self, minutes: int = 30, limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Get recent orchestration sessions from requests table."""
        kql = f"""
        requests
        | where timestamp > ago({minutes}m)
        | where name == "POST /api/v1/conversation"
        | where cloud_RoleName == "avis-orchestrator"
        | project
            operation_Id,
            timestamp,
            duration,
            success,
            resultCode,
            cloud_RoleName
        | order by timestamp desc
        | take {limit}
        """
        return self._query(kql, timedelta(minutes=minutes))

    def get_orchestration_trace(self, operation_id: str) -> list[dict[str, Any]]:
        """Get full distributed trace for a single orchestration session."""
        # Parameterize safely — operation_id is a GUID, validate format
        if not re.match(r"^[a-fA-F0-9]{32}$", operation_id.replace("-", "")):
            raise ValueError("Invalid operation_id format")

        kql = f"""
        union requests, dependencies
        | where operation_Id == "{operation_id}"
        | project
            timestamp,
            itemType,
            name,
            cloud_RoleName,
            duration,
            success,
            resultCode
        | order by timestamp asc
        """
        return self._query(kql, timedelta(hours=1))

    def get_orchestration_sessions_by_range(
        self, start_minutes_ago: int = 60, end_minutes_ago: int = 0, limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Get orchestration sessions within a custom time range."""
        kql = f"""
        requests
        | where timestamp between(ago({start_minutes_ago}m) .. ago({end_minutes_ago}m))
        | where name == "POST /api/v1/conversation"
        | where cloud_RoleName == "avis-orchestrator"
        | join kind=inner (
            union requests, dependencies
            | where timestamp between(ago({start_minutes_ago}m) .. ago({end_minutes_ago}m))
            | summarize agentsInvolved = make_set(cloud_RoleName) by operation_Id
        ) on operation_Id
        | project
            operation_Id,
            timestamp,
            duration,
            success,
            resultCode,
            agentsInvolved
        | order by timestamp desc
        | take {limit}
        """
        return self._query(kql, timedelta(minutes=start_minutes_ago))
