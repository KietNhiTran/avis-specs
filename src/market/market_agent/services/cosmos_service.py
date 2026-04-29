"""Cosmos DB data access layer for the Market Agent.

Handles reads/writes to buyer-profiles, matching-records, market-prices,
farmer-profiles, and agent-registry containers.
Uses DefaultAzureCredential (MI + RBAC).
"""
from __future__ import annotations

import logging
from typing import Any

from azure.cosmos import ContainerProxy, CosmosClient, exceptions
from azure.identity import DefaultAzureCredential

from avis_shared.models.agent_registry import AgentRegistryEntry
from avis_shared.models.matching_record import MatchingRecord
from market_agent.config import get_settings

logger = logging.getLogger(__name__)

# Cosmos DB container names
BUYER_PROFILES_CONTAINER = "buyer-profiles"
MATCHING_RECORDS_CONTAINER = "matching-records"
MARKET_PRICES_CONTAINER = "market-prices"
FARMER_PROFILES_CONTAINER = "farmer-profiles"
REGISTRY_CONTAINER = "agent-registry"


class CosmosService:
    """Thin data-access layer over Cosmos DB for the Market Agent."""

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

    # -- Buyer Profiles -----------------------------------------------------

    def get_buyer_profile(self, buyer_id: str) -> dict | None:
        """Read a single buyer profile by buyerId."""
        try:
            return self._container(BUYER_PROFILES_CONTAINER).read_item(
                item=buyer_id, partition_key=buyer_id
            )
        except exceptions.CosmosResourceNotFoundError:
            logger.warning("Buyer profile not found: %s", buyer_id)
            return None

    def get_buyers_by_region(self, region_id: str) -> list[dict]:
        """Return all buyers whose operating regions include *region_id*."""
        query = (
            "SELECT * FROM c WHERE ARRAY_CONTAINS(c.operatingRegions, @regionId)"
        )
        params: list[dict[str, Any]] = [
            {"name": "@regionId", "value": region_id},
        ]
        items = list(
            self._container(BUYER_PROFILES_CONTAINER).query_items(
                query=query,
                parameters=params,
                enable_cross_partition_query=True,
            )
        )
        logger.info("Found %d buyers for region %s", len(items), region_id)
        return items

    def get_all_buyers(self) -> list[dict]:
        """Return all buyer profiles (cross-partition)."""
        query = "SELECT * FROM c"
        return list(
            self._container(BUYER_PROFILES_CONTAINER).query_items(
                query=query,
                enable_cross_partition_query=True,
            )
        )

    # -- Matching Records ---------------------------------------------------

    def create_matching_record(self, record: MatchingRecord) -> dict:
        """Create a matching record in Cosmos DB."""
        doc = record.to_cosmos_dict()
        result = self._container(MATCHING_RECORDS_CONTAINER).create_item(body=doc)
        logger.info("Created matching record %s", record.match_id)
        return result

    def update_matching_record(self, record: MatchingRecord) -> dict:
        """Upsert a matching record in Cosmos DB."""
        doc = record.to_cosmos_dict()
        result = self._container(MATCHING_RECORDS_CONTAINER).upsert_item(body=doc)
        logger.info("Updated matching record %s", record.match_id)
        return result

    def get_matching_record(self, match_id: str) -> dict | None:
        """Read a single matching record by matchId."""
        try:
            return self._container(MATCHING_RECORDS_CONTAINER).read_item(
                item=match_id, partition_key=match_id
            )
        except exceptions.CosmosResourceNotFoundError:
            logger.warning("Matching record not found: %s", match_id)
            return None

    def get_matching_records_by_farmer(self, farmer_id: str) -> list[dict]:
        """Return matching records for a farmer (cross-partition)."""
        query = (
            "SELECT * FROM c WHERE c.farmerId = @farmerId "
            "ORDER BY c.createdAt DESC"
        )
        params: list[dict[str, Any]] = [
            {"name": "@farmerId", "value": farmer_id},
        ]
        return list(
            self._container(MATCHING_RECORDS_CONTAINER).query_items(
                query=query,
                parameters=params,
                enable_cross_partition_query=True,
            )
        )

    def get_latest_matching_record_by_farmer(self, farmer_id: str) -> dict | None:
        """Return the most recent matching record for a farmer, or None."""
        records = self.get_matching_records_by_farmer(farmer_id)
        return records[0] if records else None

    def get_recent_activity(self, *, limit: int = 50) -> dict:
        """Return a summary of recent matching activity."""
        # Active sessions
        active_query = (
            "SELECT VALUE COUNT(1) FROM c WHERE c.consentStatus "
            "IN ('criteria-gathering', 'matching')"
        )
        active_count = list(
            self._container(MATCHING_RECORDS_CONTAINER).query_items(
                query=active_query,
                enable_cross_partition_query=True,
            )
        )

        # Consent pending
        pending_query = (
            "SELECT VALUE COUNT(1) FROM c WHERE c.consentStatus = 'consent-requested'"
        )
        pending_count = list(
            self._container(MATCHING_RECORDS_CONTAINER).query_items(
                query=pending_query,
                enable_cross_partition_query=True,
            )
        )

        # Completed (disclosed)
        completed_query = (
            "SELECT VALUE COUNT(1) FROM c WHERE c.consentStatus = 'disclosed'"
        )
        completed_count = list(
            self._container(MATCHING_RECORDS_CONTAINER).query_items(
                query=completed_query,
                enable_cross_partition_query=True,
            )
        )

        return {
            "activeSessions": active_count[0] if active_count else 0,
            "consentPending": pending_count[0] if pending_count else 0,
            "completedMatches": completed_count[0] if completed_count else 0,
        }

    # -- Market Prices ------------------------------------------------------

    def get_market_prices(
        self, region_id: str, *, days: int = 30
    ) -> list[dict]:
        """Read recent market prices for a region, sorted by date desc."""
        query = (
            "SELECT * FROM c WHERE c.regionId = @regionId "
            "ORDER BY c.date DESC OFFSET 0 LIMIT @limit"
        )
        params: list[dict[str, Any]] = [
            {"name": "@regionId", "value": region_id},
            {"name": "@limit", "value": days},
        ]
        return list(
            self._container(MARKET_PRICES_CONTAINER).query_items(
                query=query,
                parameters=params,
                partition_key=region_id,
            )
        )

    # -- Farmer Profiles ----------------------------------------------------

    def get_farmer_profile(self, farmer_id: str) -> dict | None:
        """Read a single farmer profile by farmerId."""
        try:
            return self._container(FARMER_PROFILES_CONTAINER).read_item(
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
