"""Cosmos DB repository for agent card persistence."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from azure.cosmos import ContainerProxy, exceptions as cosmos_exceptions

from app.models import AgentCard, AgentCardCreate, AgentStatus

logger = logging.getLogger(__name__)


class AgentRegistryRepository:
    """Data access layer for agent cards in Cosmos DB."""

    def __init__(self, container: ContainerProxy) -> None:
        self._container = container

    async def list_agents(self, status_filter: AgentStatus | None = None) -> list[AgentCard]:
        """List all agents, optionally filtered by status."""
        if status_filter:
            query = "SELECT * FROM c WHERE c.status = @status"
            parameters: list[dict[str, Any]] = [{"name": "@status", "value": status_filter.value}]
        else:
            query = "SELECT * FROM c"
            parameters = []

        items: list[AgentCard] = []
        try:
            result_iterable = self._container.query_items(
                query=query,
                parameters=parameters,
                enable_cross_partition_query=True,
            )
            for item in result_iterable:
                items.append(self._document_to_agent_card(item))
        except cosmos_exceptions.CosmosHttpResponseError as exc:
            logger.error("Failed to list agents: %s (status=%s)", exc.message, exc.status_code)
            raise

        return items

    async def get_agent(self, agent_id: str) -> AgentCard | None:
        """Retrieve a single agent card by ID."""
        try:
            item = self._container.read_item(item=agent_id, partition_key=agent_id)
            return self._document_to_agent_card(item)
        except cosmos_exceptions.CosmosResourceNotFoundError:
            return None
        except cosmos_exceptions.CosmosHttpResponseError as exc:
            logger.error("Failed to get agent '%s': %s (status=%s)", agent_id, exc.message, exc.status_code)
            raise

    async def create_agent(self, agent_create: AgentCardCreate) -> AgentCard:
        """Create a new agent card."""
        now = datetime.now(timezone.utc).isoformat()
        document = agent_create.model_dump(by_alias=True)
        document["id"] = agent_create.agent_id
        document["createdAt"] = now
        document["updatedAt"] = now
        document["lastHeartbeat"] = None

        try:
            created = self._container.create_item(body=document)
            logger.info("Created agent card: %s", agent_create.agent_id)
            return self._document_to_agent_card(created)
        except cosmos_exceptions.CosmosResourceExistsError:
            logger.warning("Agent '%s' already exists — use PUT to update", agent_create.agent_id)
            raise
        except cosmos_exceptions.CosmosHttpResponseError as exc:
            logger.error(
                "Failed to create agent '%s': %s (status=%s)",
                agent_create.agent_id, exc.message, exc.status_code,
            )
            raise

    async def update_agent(self, agent_id: str, agent_update: AgentCardCreate) -> AgentCard | None:
        """Update an existing agent card (full replacement of mutable fields)."""
        existing = await self.get_agent(agent_id)
        if existing is None:
            return None

        now = datetime.now(timezone.utc).isoformat()
        document = agent_update.model_dump(by_alias=True)
        document["id"] = agent_id
        document["createdAt"] = existing.created_at
        document["updatedAt"] = now
        document["lastHeartbeat"] = existing.last_heartbeat

        try:
            replaced = self._container.replace_item(item=agent_id, body=document)
            logger.info("Updated agent card: %s", agent_id)
            return self._document_to_agent_card(replaced)
        except cosmos_exceptions.CosmosHttpResponseError as exc:
            logger.error(
                "Failed to update agent '%s': %s (status=%s)",
                agent_id, exc.message, exc.status_code,
            )
            raise

    async def record_heartbeat(self, agent_id: str) -> str | None:
        """Record a liveness heartbeat for an agent. Returns the timestamp or None if not found."""
        existing = await self.get_agent(agent_id)
        if existing is None:
            return None

        now = datetime.now(timezone.utc).isoformat()
        document = existing.model_dump(by_alias=True)
        document["id"] = agent_id
        document["lastHeartbeat"] = now
        document["updatedAt"] = now

        try:
            self._container.replace_item(item=agent_id, body=document)
            logger.info("Recorded heartbeat for agent '%s' at %s", agent_id, now)
            return now
        except cosmos_exceptions.CosmosHttpResponseError as exc:
            logger.error(
                "Failed to record heartbeat for '%s': %s (status=%s)",
                agent_id, exc.message, exc.status_code,
            )
            raise

    async def discover_agents(
        self,
        capabilities: list[str],
        status_filter: AgentStatus | None = AgentStatus.ACTIVE,
    ) -> list[AgentCard]:
        """Find agents matching ALL requested capabilities."""
        all_agents = await self.list_agents(status_filter=status_filter)
        matched: list[AgentCard] = []
        required = set(capabilities)

        for agent in all_agents:
            agent_caps = set(agent.capabilities)
            if required.issubset(agent_caps):
                matched.append(agent)

        return matched

    async def check_connectivity(self) -> bool:
        """Verify Cosmos DB connectivity by running a lightweight query."""
        try:
            list(self._container.query_items(
                query="SELECT VALUE 1",
                enable_cross_partition_query=True,
                max_item_count=1,
            ))
            return True
        except Exception as exc:
            logger.error("Cosmos DB connectivity check failed: %s", str(exc))
            return False

    @staticmethod
    def _document_to_agent_card(doc: dict[str, Any]) -> AgentCard:
        """Convert a Cosmos DB document dict to an AgentCard model."""
        return AgentCard(
            agentId=doc.get("agentId", doc.get("id", "")),
            name=doc.get("name", ""),
            description=doc.get("description", ""),
            status=doc.get("status", "active"),
            version=doc.get("version", "1.0.0"),
            endpoint=doc.get("endpoint", ""),
            capabilities=doc.get("capabilities", []),
            inputSchema=doc.get("inputSchema", {}),
            outputSchema=doc.get("outputSchema", {}),
            metadata=doc.get("metadata", {}),
            createdAt=doc.get("createdAt", ""),
            updatedAt=doc.get("updatedAt", ""),
            lastHeartbeat=doc.get("lastHeartbeat"),
        )