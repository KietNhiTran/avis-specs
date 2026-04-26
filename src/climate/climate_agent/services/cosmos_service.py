"""Cosmos DB data access layer for the Climate Agent.

Handles reads/writes to weather-observations, alert-records, agent-registry,
and farmer-profiles containers.  Uses DefaultAzureCredential (MI + RBAC).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from azure.cosmos import ContainerProxy, CosmosClient, exceptions
from azure.identity import DefaultAzureCredential

from climate_agent.config import get_settings
from climate_agent.models import AlertRecord, AgentRegistryEntry

logger = logging.getLogger(__name__)

# Cosmos DB container names
WEATHER_CONTAINER = "weather-observations"
ALERTS_CONTAINER = "alert-records"
REGISTRY_CONTAINER = "agent-registry"
FARMERS_CONTAINER = "farmer-profiles"


class CosmosService:
    """Thin data-access layer over Cosmos DB for the Climate Agent."""

    def __init__(
        self,
        endpoint: str | None = None,
        database_name: str | None = None,
        credential: Any | None = None,
    ) -> None:
        settings = get_settings()
        self._endpoint = endpoint or settings.cosmos_endpoint
        self._database_name = database_name or settings.cosmos_database
        self._credential = credential or DefaultAzureCredential()
        self._client = CosmosClient(self._endpoint, credential=self._credential)
        self._db = self._client.get_database_client(self._database_name)

    # -- Container helpers --------------------------------------------------

    def _container(self, name: str) -> ContainerProxy:
        return self._db.get_container_client(name)

    # -- Weather Observations -----------------------------------------------

    def get_weather_observations(
        self, region_id: str, *, days: int = 14
    ) -> list[dict]:
        """Read recent weather observations for a region, sorted by date desc."""
        query = (
            "SELECT * FROM c WHERE c.regionId = @regionId "
            "ORDER BY c.date DESC OFFSET 0 LIMIT @limit"
        )
        params: list[dict[str, Any]] = [
            {"name": "@regionId", "value": region_id},
            {"name": "@limit", "value": days},
        ]
        items = list(
            self._container(WEATHER_CONTAINER).query_items(
                query=query,
                parameters=params,
                partition_key=region_id,
            )
        )
        logger.info(
            "Fetched %d weather observations for region %s", len(items), region_id
        )
        return items

    def get_all_region_ids(self) -> list[str]:
        """Return distinct regionIds from weather-observations."""
        query = "SELECT DISTINCT VALUE c.regionId FROM c"
        items = list(
            self._container(WEATHER_CONTAINER).query_items(
                query=query,
                enable_cross_partition_query=True,
            )
        )
        return items

    # -- Alert Records ------------------------------------------------------

    def create_alert(self, alert: AlertRecord) -> dict:
        """Create an alert record in Cosmos DB."""
        doc = alert.to_cosmos_dict()
        result = self._container(ALERTS_CONTAINER).create_item(body=doc)
        logger.info("Created alert %s in region %s", alert.id, alert.region_id)
        return result

    def get_alerts_by_region(
        self, region_id: str, *, limit: int = 20
    ) -> list[dict]:
        """Return recent alerts for a region, sorted by createdAt desc."""
        query = (
            "SELECT * FROM c WHERE c.regionId = @regionId "
            "ORDER BY c.createdAt DESC OFFSET 0 LIMIT @limit"
        )
        params: list[dict[str, Any]] = [
            {"name": "@regionId", "value": region_id},
            {"name": "@limit", "value": limit},
        ]
        return list(
            self._container(ALERTS_CONTAINER).query_items(
                query=query,
                parameters=params,
                partition_key=region_id,
            )
        )

    # -- Farmer Profiles ----------------------------------------------------

    def get_farmer_profile(self, farmer_id: str) -> dict | None:
        """Read a single farmer profile by farmerId."""
        try:
            return self._container(FARMERS_CONTAINER).read_item(
                item=farmer_id, partition_key=farmer_id
            )
        except exceptions.CosmosResourceNotFoundError:
            logger.warning("Farmer profile not found: %s", farmer_id)
            return None

    # -- Agent Registry -----------------------------------------------------

    def register_agent(self, entry: AgentRegistryEntry) -> dict:
        """Upsert agent card into agent-registry container."""
        doc = entry.to_cosmos_dict()
        result = self._container(REGISTRY_CONTAINER).upsert_item(body=doc)
        logger.info("Registered agent %s", entry.agent_id)
        return result

    # -- Health checks ------------------------------------------------------

    def check_health(self) -> bool:
        """Verify Cosmos DB connectivity by reading database properties."""
        try:
            self._db.read()
            return True
        except Exception:
            logger.exception("Cosmos DB health check failed")
            return False
