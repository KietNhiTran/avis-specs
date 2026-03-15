"""Azure Table Storage client for agent CRUD operations.

Task: T022 (Phase 3 — US1)

Provides async CRUD operations for Agent and AgentCard entities stored
in Azure Table Storage.  Handles serialisation of complex fields (lists,
dicts) as JSON strings and supports pagination via continuation tokens.

Storage layout:
    Table: agents
    Agent row:     PartitionKey=<agentId>, RowKey="AGENT"
    AgentCard row: PartitionKey=<agentId>, RowKey="CARD"
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from azure.data.tables.aio import TableServiceClient
from azure.identity.aio import DefaultAzureCredential

from registry.models.agent import Agent, AgentStatus
from registry.models.agent_card import AgentCard

logger = logging.getLogger(__name__)

_AGENTS_TABLE = "agents"
_ROW_KEY_AGENT = "AGENT"
_ROW_KEY_CARD = "CARD"

# Fields stored as JSON strings in Table Storage
_JSON_FIELDS = {"publishedTopics", "subscribedTopics", "tags"}


class TableStorageClient:
    """Async client for agent and agent-card CRUD in Azure Table Storage."""

    def __init__(
        self,
        endpoint: str,
        credential: Optional[Any] = None,
    ) -> None:
        self._endpoint = endpoint
        self._credential = credential or DefaultAzureCredential()
        self._service: Optional[TableServiceClient] = None

    async def _get_service(self) -> TableServiceClient:
        if self._service is None:
            self._service = TableServiceClient(
                endpoint=self._endpoint,
                credential=self._credential,
            )
        return self._service

    async def close(self) -> None:
        """Close underlying connections."""
        if self._service is not None:
            await self._service.close()
            self._service = None

    # ── Helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _agent_to_entity(agent: Agent) -> dict[str, Any]:
        """Convert an Agent model to a Table Storage entity dict."""
        data = agent.model_dump(by_alias=True)
        entity: dict[str, Any] = {
            "PartitionKey": str(data["agentId"]),
            "RowKey": _ROW_KEY_AGENT,
        }
        for key, value in data.items():
            if key in _JSON_FIELDS:
                entity[key] = json.dumps(value) if value is not None else None
            elif isinstance(value, datetime):
                entity[key] = value.isoformat()
            elif isinstance(value, UUID):
                entity[key] = str(value)
            else:
                entity[key] = value
        return entity

    @staticmethod
    def _entity_to_agent(entity: dict[str, Any]) -> Agent:
        """Convert a Table Storage entity dict to an Agent model."""
        data: dict[str, Any] = {}
        for key, value in entity.items():
            if key in ("PartitionKey", "RowKey", "odata.etag", "Timestamp"):
                continue
            if key in _JSON_FIELDS and isinstance(value, str):
                data[key] = json.loads(value)
            else:
                data[key] = value
        return Agent.model_validate(data)

    @staticmethod
    def _card_to_entity(agent_id: str, card: AgentCard) -> dict[str, Any]:
        """Convert an AgentCard to a Table Storage entity."""
        return {
            "PartitionKey": agent_id,
            "RowKey": _ROW_KEY_CARD,
            "cardJson": card.model_dump_json(by_alias=True),
            "cachedAt": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _entity_to_card(entity: dict[str, Any]) -> AgentCard:
        """Convert a Table Storage entity to an AgentCard."""
        return AgentCard.model_validate_json(entity["cardJson"])

    # ── Agent CRUD ─────────────────────────────────────────────────────────

    async def create_agent(self, agent: Agent) -> None:
        """Create a new agent entity.

        Raises ``ResourceExistsError`` if agent already exists.
        """
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)
        entity = self._agent_to_entity(agent)
        await table.create_entity(entity)
        logger.info("Created agent %s in Table Storage", agent.agent_id)

    async def get_agent(self, agent_id: str | UUID) -> Optional[Agent]:
        """Retrieve an agent by ID.  Returns ``None`` if not found."""
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)
        try:
            entity = await table.get_entity(
                partition_key=str(agent_id),
                row_key=_ROW_KEY_AGENT,
            )
            return self._entity_to_agent(entity)
        except Exception:
            logger.debug("Agent %s not found in Table Storage", agent_id)
            return None

    async def update_agent(self, agent: Agent) -> None:
        """Update an existing agent entity (merge mode)."""
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)
        entity = self._agent_to_entity(agent)
        await table.upsert_entity(entity, mode="merge")
        logger.info("Updated agent %s in Table Storage", agent.agent_id)

    async def delete_agent(self, agent_id: str | UUID) -> None:
        """Delete an agent entity.  Idempotent — no error if missing."""
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)
        try:
            await table.delete_entity(
                partition_key=str(agent_id),
                row_key=_ROW_KEY_AGENT,
            )
            logger.info("Deleted agent %s from Table Storage", agent_id)
        except Exception:
            logger.debug("Agent %s not found for deletion", agent_id)

    async def list_agents(
        self,
        *,
        status_filter: Optional[str] = None,
        tag_filter: Optional[list[str]] = None,
        page_size: int = 50,
        continuation_token: Optional[str] = None,
    ) -> tuple[list[Agent], int, Optional[str]]:
        """List agents with optional filters and pagination.

        Parameters
        ----------
        status_filter:
            Filter by agent status value (e.g. ``"active"``).
        tag_filter:
            Filter by tag keys (AND logic — agent must have all listed tags).
        page_size:
            Maximum number of results per page.
        continuation_token:
            Opaque token for fetching the next page.

        Returns
        -------
        tuple
            ``(agents, total_count, next_continuation_token)``
        """
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)

        odata_filter = f"RowKey eq '{_ROW_KEY_AGENT}'"
        if status_filter:
            odata_filter += f" and status eq '{status_filter}'"

        agents: list[Agent] = []
        next_token: Optional[str] = None

        query = table.query_entities(
            query_filter=odata_filter,
            results_per_page=page_size,
        )

        page_iter = query.by_page(continuation_token=continuation_token)
        async for page in page_iter:
            async for entity in page:
                agent = self._entity_to_agent(entity)
                # Apply tag filter in-memory (Table Storage lacks JSON querying)
                if tag_filter and agent.tags:
                    if not all(t in agent.tags for t in tag_filter):
                        continue
                elif tag_filter:
                    continue  # agent has no tags but filter requires them
                agents.append(agent)
            # Capture continuation token for next page
            next_token = page_iter.continuation_token  # type: ignore[attr-defined]
            break  # only process one page

        total_count = len(agents)
        return agents, total_count, next_token

    # ── AgentCard Cache ────────────────────────────────────────────────────

    async def store_agent_card(
        self,
        agent_id: str | UUID,
        card: AgentCard,
    ) -> None:
        """Store (or update) a cached Agent Card for an agent."""
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)
        entity = self._card_to_entity(str(agent_id), card)
        await table.upsert_entity(entity, mode="replace")
        logger.info("Stored Agent Card for %s", agent_id)

    async def get_agent_card(
        self,
        agent_id: str | UUID,
    ) -> Optional[AgentCard]:
        """Retrieve a cached Agent Card.  Returns ``None`` if not found."""
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)
        try:
            entity = await table.get_entity(
                partition_key=str(agent_id),
                row_key=_ROW_KEY_CARD,
            )
            return self._entity_to_card(entity)
        except Exception:
            logger.debug("Agent Card for %s not found", agent_id)
            return None

    async def delete_agent_card(self, agent_id: str | UUID) -> None:
        """Delete a cached Agent Card.  Idempotent."""
        service = await self._get_service()
        table = service.get_table_client(_AGENTS_TABLE)
        try:
            await table.delete_entity(
                partition_key=str(agent_id),
                row_key=_ROW_KEY_CARD,
            )
        except Exception:
            logger.debug("Agent Card for %s not found for deletion", agent_id)
