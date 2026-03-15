"""A2A Card Resolver — fetch and validate Agent Cards from agent endpoints.

Task: T023 (Phase 3 — US1)

Fetches Agent Cards from ``/.well-known/agent-card.json`` endpoints,
validates them against ``agent-card.schema.json``, and caches resolved
cards in Table Storage via ``TableStorageClient``.
"""

from __future__ import annotations

import logging
from typing import Any, Optional
from uuid import UUID

import httpx

from registry.models.agent_card import AgentCard
from registry.services.table_storage import TableStorageClient

logger = logging.getLogger(__name__)

_WELL_KNOWN_PATH = "/.well-known/agent-card.json"
_DEFAULT_TIMEOUT = 10.0


class CardResolverError(Exception):
    """Raised when an Agent Card cannot be resolved or validated."""


class A2ACardResolver:
    """Resolve and validate A2A Agent Cards from agent endpoints.

    Fetches the card JSON from the agent's well-known endpoint, validates
    it against the ``AgentCard`` Pydantic model (which implements the
    ``agent-card.schema.json`` contract), and optionally caches the result
    in Table Storage.
    """

    def __init__(
        self,
        table_storage: Optional[TableStorageClient] = None,
        *,
        timeout: float = _DEFAULT_TIMEOUT,
    ) -> None:
        self._table_storage = table_storage
        self._timeout = timeout

    async def resolve(
        self,
        agent_card_url: str,
        *,
        agent_id: Optional[str | UUID] = None,
        cache: bool = True,
    ) -> AgentCard:
        """Fetch, validate, and optionally cache an Agent Card.

        Parameters
        ----------
        agent_card_url:
            HTTPS URL to the agent's ``/.well-known/agent-card.json``.
        agent_id:
            Agent ID for caching the card in Table Storage.
        cache:
            Whether to store the resolved card in Table Storage cache.

        Returns
        -------
        AgentCard
            Validated Agent Card.

        Raises
        ------
        CardResolverError
            If the card cannot be fetched or fails validation.
        """
        url = agent_card_url.rstrip("/")
        if not url.endswith(_WELL_KNOWN_PATH):
            url = url + _WELL_KNOWN_PATH

        logger.info("Resolving Agent Card from %s", url)

        try:
            card_data = await self._fetch_card(url)
        except Exception as exc:
            msg = f"Failed to fetch Agent Card from {url}: {exc}"
            logger.error(msg)
            raise CardResolverError(msg) from exc

        try:
            card = self._validate_card(card_data)
        except Exception as exc:
            msg = f"Agent Card validation failed for {url}: {exc}"
            logger.error(msg)
            raise CardResolverError(msg) from exc

        if cache and agent_id and self._table_storage:
            try:
                await self._table_storage.store_agent_card(agent_id, card)
                logger.info("Cached Agent Card for agent %s", agent_id)
            except Exception:
                logger.warning(
                    "Failed to cache Agent Card for agent %s", agent_id
                )

        return card

    async def _fetch_card(self, url: str) -> dict[str, Any]:
        """Fetch Agent Card JSON from the given URL."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _validate_card(data: dict[str, Any]) -> AgentCard:
        """Validate card data against the AgentCard Pydantic model."""
        return AgentCard.model_validate(data)

    async def get_cached_card(
        self,
        agent_id: str | UUID,
    ) -> Optional[AgentCard]:
        """Retrieve a cached Agent Card from Table Storage."""
        if not self._table_storage:
            return None
        return await self._table_storage.get_agent_card(agent_id)
