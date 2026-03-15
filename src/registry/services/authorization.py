"""Topic-level authorisation validation.

Task: T050 (Phase 7 — US5)

Verifies that an agent's Managed Identity is only permitted to access
topics declared in its registration (``Agent.publishedTopics``,
``Agent.subscribedTopics``), enforced via Azure RBAC role assignments.
Returns 403 for undeclared topic access.
"""

from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from registry.services.table_storage import TableStorageClient

logger = logging.getLogger(__name__)


class AuthorisationError(Exception):
    """Raised when an agent attempts to access an unauthorised topic."""


class TopicAuthoriser:
    """Validate topic-level access for agents.

    Checks that the requesting agent has the topic in its
    ``publishedTopics`` (for publish operations) or
    ``subscribedTopics`` (for subscribe operations).
    """

    def __init__(self, table_storage: TableStorageClient) -> None:
        self._storage = table_storage

    async def check_publish(
        self,
        agent_id: str | UUID,
        topic: str,
    ) -> None:
        """Verify the agent is authorised to publish to the topic.

        Raises
        ------
        AuthorisationError
            If the agent is not authorised to publish to the topic.
        """
        agent = await self._storage.get_agent(agent_id)
        if agent is None:
            raise AuthorisationError(f"Agent {agent_id} not found")

        if topic not in agent.published_topics:
            logger.warning(
                "Unauthorised publish: agent=%s topic=%s "
                "allowed_topics=%s",
                agent_id,
                topic,
                agent.published_topics,
            )
            raise AuthorisationError(
                f"Agent {agent_id} is not authorised to publish "
                f"to topic '{topic}'"
            )

    async def check_subscribe(
        self,
        agent_id: str | UUID,
        topic: str,
    ) -> None:
        """Verify the agent is authorised to subscribe to the topic.

        Raises
        ------
        AuthorisationError
            If the agent is not authorised to subscribe to the topic.
        """
        agent = await self._storage.get_agent(agent_id)
        if agent is None:
            raise AuthorisationError(f"Agent {agent_id} not found")

        if topic not in agent.subscribed_topics:
            logger.warning(
                "Unauthorised subscribe: agent=%s topic=%s "
                "allowed_topics=%s",
                agent_id,
                topic,
                agent.subscribed_topics,
            )
            raise AuthorisationError(
                f"Agent {agent_id} is not authorised to subscribe "
                f"to topic '{topic}'"
            )
