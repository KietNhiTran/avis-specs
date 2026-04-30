"""Read-only Cosmos DB client for the Operations Dashboard.

Uses DefaultAzureCredential (managed identity) with Cosmos DB
Built-in Data Reader role. The only write operation is alert
review (scoped Data Contributor on alert-records container).
"""
from __future__ import annotations

import logging
from typing import Any

from azure.cosmos import CosmosClient, ContainerProxy
from azure.identity import DefaultAzureCredential

from dashboard_app.config import get_settings

logger = logging.getLogger(__name__)


class CosmosReader:
    """Read-only Cosmos DB access for dashboard panels."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = CosmosClient(
            url=settings.cosmos_endpoint,
            credential=DefaultAzureCredential(),
        )
        self._db = self._client.get_database_client(settings.cosmos_database)

    def _container(self, name: str) -> ContainerProxy:
        return self._db.get_container_client(name)

    def check_health(self) -> bool:
        """Quick connectivity check."""
        try:
            self._db.read()
            return True
        except Exception:
            return False

    # --- Agent Registry (#65) ---

    def get_all_agents(self) -> list[dict[str, Any]]:
        """Read all agents from agent-registry container."""
        container = self._container("agent-registry")
        results = list(container.query_items(
            query="SELECT * FROM c",
            enable_cross_partition_query=True,
        ))
        results.sort(key=lambda a: a.get("name", ""))
        return results

    # --- Climate Alerts (#66) ---

    def get_alerts(
        self,
        region_id: str | None = None,
        severity: int | None = None,
    ) -> list[dict[str, Any]]:
        """Read alerts from alert-records container with optional filters."""
        conditions = []
        params: list[dict[str, Any]] = []

        if region_id:
            conditions.append("c.regionId = @regionId")
            params.append({"name": "@regionId", "value": region_id})
        if severity is not None:
            conditions.append("c.severity = @severity")
            params.append({"name": "@severity", "value": severity})

        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"SELECT * FROM c{where}"

        container = self._container("alert-records")
        results = list(container.query_items(
            query=query,
            parameters=params or None,
            enable_cross_partition_query=True,
        ))
        # Sort in Python — multi-field ORDER BY requires composite index in Cosmos
        results.sort(key=lambda a: (-a.get("severity", 0), a.get("triggeredAt", "")), reverse=False)
        return results

    def review_alert(
        self,
        alert_id: str,
        region_id: str,
        reviewed_by: str,
        review_action: str,
        review_timestamp: str,
    ) -> dict[str, Any]:
        """Write review decision to an alert record.

        Requires scoped Data Contributor role on alert-records container.
        """
        container = self._container("alert-records")
        item = container.read_item(item=alert_id, partition_key=region_id)
        item["reviewedBy"] = reviewed_by
        item["reviewAction"] = review_action
        item["reviewTimestamp"] = review_timestamp
        return container.replace_item(item=alert_id, body=item)

    # --- Conversations (#67) ---

    def get_recent_conversations(self, limit: int = 50) -> list[dict[str, Any]]:
        """Read recent conversations ordered by last message time."""
        container = self._container("conversations")
        results = list(container.query_items(
            query="SELECT * FROM c",
            enable_cross_partition_query=True,
        ))
        results.sort(key=lambda c: c.get("lastMessageAt", ""), reverse=True)
        return results[:limit]

    # --- Matching Records (#67) ---

    def get_recent_matching_activity(self, limit: int = 50) -> list[dict[str, Any]]:
        """Read recent matching records ordered by last update."""
        container = self._container("matching-records")
        results = list(container.query_items(
            query="SELECT * FROM c",
            enable_cross_partition_query=True,
        ))
        results.sort(key=lambda m: m.get("lastUpdated", ""), reverse=True)
        return results[:limit]

    # --- Farmer History (#67) ---

    def get_farmer_conversations(self, farmer_id: str) -> list[dict[str, Any]]:
        """Read all conversations for a specific farmer."""
        container = self._container("conversations")
        results = list(container.query_items(
            query="SELECT * FROM c WHERE c.farmerId = @fid",
            parameters=[{"name": "@fid", "value": farmer_id}],
            partition_key=farmer_id,
        ))
        results.sort(key=lambda c: c.get("lastMessageAt", ""), reverse=True)
        return results

    def get_farmer_matches(self, farmer_id: str) -> list[dict[str, Any]]:
        """Read all matching records for a specific farmer."""
        container = self._container("matching-records")
        results = list(container.query_items(
            query="SELECT * FROM c WHERE c.farmerId = @fid",
            parameters=[{"name": "@fid", "value": farmer_id}],
            partition_key=farmer_id,
        ))
        results.sort(key=lambda m: m.get("lastUpdated", ""), reverse=True)
        return results
