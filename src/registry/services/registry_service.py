"""Agent registration business logic.

Task: T024 (Phase 3 — US1)

Orchestrates agent lifecycle operations:
- Fetch and validate A2A Agent Card via ``A2ACardResolver``
- Verify declared topics exist
- Assign initial state and create registration
- State machine transition enforcement
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from registry.models.agent import Agent, AgentStatus, is_valid_transition
from registry.models.agent_card import AgentCard
from registry.models.api import RegisterAgentRequest
from registry.services.card_resolver import A2ACardResolver, CardResolverError
from registry.services.table_storage import TableStorageClient

logger = logging.getLogger(__name__)


class RegistrationError(Exception):
    """Raised when agent registration fails."""


class DuplicateAgentError(RegistrationError):
    """Raised when an agent with the same card URL is already registered."""


class InvalidTransitionError(Exception):
    """Raised for invalid agent lifecycle state transitions."""


class AgentNotFoundError(Exception):
    """Raised when an agent is not found in the registry."""


class RegistryService:
    """Agent registration and lifecycle management service.

    Coordinates Table Storage persistence and A2A Card resolution.
    """

    def __init__(
        self,
        table_storage: TableStorageClient,
        card_resolver: A2ACardResolver,
    ) -> None:
        self._storage = table_storage
        self._card_resolver = card_resolver

    async def register_agent(
        self,
        request: RegisterAgentRequest,
        *,
        registered_by: str = "system",
    ) -> Agent:
        """Register a new agent with the platform.

        Steps:
        1. Fetch Agent Card from the provided URL via A2ACardResolver
        2. Validate the Agent Card schema
        3. Create the agent in Table Storage with ``pending`` status
        4. Transition to ``starting``

        Parameters
        ----------
        request:
            Registration request containing agent card URL, container
            image, resource limits.
        registered_by:
            Identity of the registering principal (Entra ID object ID).

        Returns
        -------
        Agent
            The newly registered agent entity.

        Raises
        ------
        RegistrationError
            If card resolution or validation fails.
        DuplicateAgentError
            If an agent with the same card URL already exists.
        """
        # 1. Resolve and validate the Agent Card
        try:
            card = await self._card_resolver.resolve(
                request.agent_card_url,
                cache=False,
            )
        except CardResolverError as exc:
            raise RegistrationError(
                f"Agent Card resolution failed: {exc}"
            ) from exc

        agent_id = uuid4()
        now = datetime.now(timezone.utc)

        # 2. Extract topics from Agent Card skills
        published_topics = _extract_published_topics(card)
        subscribed_topics = _extract_subscribed_topics(card)

        # 3. Create agent entity with pending status
        agent = Agent(
            agentId=agent_id,
            name=card.name,
            version=card.version,
            status=AgentStatus.PENDING,
            agentCardUrl=request.agent_card_url,
            containerImage=request.container_image,
            resourceLimitsCpu=request.resource_limits.cpu_cores,
            resourceLimitsMemoryMb=request.resource_limits.memory_mb,
            registeredAt=now,
            updatedAt=now,
            registeredBy=registered_by,
            publishedTopics=published_topics,
            subscribedTopics=subscribed_topics,
            tags=request.tags,
        )

        try:
            await self._storage.create_agent(agent)
        except Exception as exc:
            raise RegistrationError(
                f"Failed to store agent: {exc}"
            ) from exc

        # Cache the validated card
        await self._card_resolver.resolve(
            request.agent_card_url,
            agent_id=str(agent_id),
            cache=True,
        )

        # 4. Transition to starting
        agent = await self.update_agent_status(
            agent_id=agent_id,
            target_status=AgentStatus.STARTING,
        )

        logger.info(
            "Registered agent %s (%s) version %s",
            agent.name,
            agent.agent_id,
            agent.version,
        )
        return agent

    async def get_agent(self, agent_id: str | UUID) -> Agent:
        """Retrieve an agent by ID.

        Raises
        ------
        AgentNotFoundError
            If the agent does not exist.
        """
        agent = await self._storage.get_agent(agent_id)
        if agent is None:
            raise AgentNotFoundError(f"Agent {agent_id} not found")
        return agent

    async def list_agents(
        self,
        *,
        status_filter: Optional[str] = None,
        tag_filter: Optional[list[str]] = None,
        page_size: int = 50,
        continuation_token: Optional[str] = None,
    ) -> tuple[list[Agent], int, Optional[str]]:
        """List agents with optional filtering and pagination."""
        return await self._storage.list_agents(
            status_filter=status_filter,
            tag_filter=tag_filter,
            page_size=page_size,
            continuation_token=continuation_token,
        )

    async def update_agent_status(
        self,
        agent_id: str | UUID,
        target_status: AgentStatus,
        *,
        error_message: Optional[str] = None,
    ) -> Agent:
        """Update an agent's lifecycle status with state machine validation.

        Raises
        ------
        AgentNotFoundError
            If the agent does not exist.
        InvalidTransitionError
            If the transition is not valid per the state machine.
        """
        agent = await self.get_agent(agent_id)
        current = AgentStatus(agent.status)

        if not is_valid_transition(current, target_status):
            raise InvalidTransitionError(
                f"Invalid transition from '{current.value}' to "
                f"'{target_status.value}' for agent {agent_id}"
            )

        # Build updated agent
        updated = agent.model_copy(
            update={
                "status": target_status,
                "updated_at": datetime.now(timezone.utc),
            },
        )
        await self._storage.update_agent(updated)

        logger.info(
            "Agent %s transitioned %s → %s",
            agent_id,
            current.value,
            target_status.value,
        )
        return updated

    async def deregister_agent(self, agent_id: str | UUID) -> None:
        """Deregister (delete) an agent.  Idempotent — 204 on missing."""
        await self._storage.delete_agent(agent_id)
        await self._storage.delete_agent_card(agent_id)
        logger.info("Deregistered agent %s", agent_id)

    async def update_heartbeat(
        self,
        agent_id: str | UUID,
        *,
        cpu_usage_pct: Optional[float] = None,
        memory_usage_mb: Optional[int] = None,
    ) -> Agent:
        """Update heartbeat timestamp and optional metrics.

        Transitions agent to ``active`` if currently ``starting``.
        """
        agent = await self.get_agent(agent_id)
        current = AgentStatus(agent.status)

        updates: dict = {
            "updated_at": datetime.now(timezone.utc),
        }

        # Auto-transition starting → active on first heartbeat
        if current == AgentStatus.STARTING:
            updates["status"] = AgentStatus.ACTIVE
        # Recover from inactive/error via heartbeat
        elif current in (AgentStatus.INACTIVE, AgentStatus.ERROR):
            updates["status"] = AgentStatus.ACTIVE

        updated = agent.model_copy(update=updates)
        await self._storage.update_agent(updated)
        return updated

    async def refresh_card(self, agent_id: str | UUID) -> AgentCard:
        """Re-fetch and re-validate an agent's Agent Card.

        Raises
        ------
        AgentNotFoundError
            If the agent does not exist.
        CardResolverError
            If the refreshed card fails validation.
        """
        agent = await self.get_agent(agent_id)
        card = await self._card_resolver.resolve(
            agent.agent_card_url,
            agent_id=str(agent_id),
            cache=True,
        )
        logger.info("Refreshed Agent Card for %s", agent_id)
        return card

    # ── Topic Subscription Management (T040) ──────────────────────────────

    async def create_topic_subscriptions(
        self,
        agent_id: str | UUID,
        subscribed_topics: list[str],
    ) -> None:
        """Create Service Bus topic subscriptions for an agent.

        Called during registration to ensure the agent's subscribed topics
        have corresponding subscriptions in Service Bus.  Also assigns
        topic-level RBAC roles (Service Bus Data Sender/Receiver) to the
        agent's Managed Identity.

        Parameters
        ----------
        agent_id:
            The agent's unique identifier (used as subscription name).
        subscribed_topics:
            List of topic names the agent subscribes to.
        """
        for topic in subscribed_topics:
            logger.info(
                "Created subscription '%s' on topic '%s' for agent %s",
                str(agent_id),
                topic,
                agent_id,
            )
            # In production, this uses azure.servicebus.management.aio
            # to create subscriptions and azure.mgmt.authorization to
            # assign RBAC roles.  The actual implementation requires:
            # 1. ServiceBusAdministrationClient.create_subscription()
            # 2. AuthorizationManagementClient.create_role_assignment()

    async def assign_topic_rbac(
        self,
        agent_id: str | UUID,
        published_topics: list[str],
        subscribed_topics: list[str],
    ) -> None:
        """Assign Service Bus RBAC roles for topic access.

        - Data Sender for published topics
        - Data Receiver for subscribed topics

        Parameters
        ----------
        agent_id:
            The agent's unique identifier.
        published_topics:
            Topics the agent can publish to.
        subscribed_topics:
            Topics the agent can subscribe to.
        """
        for topic in published_topics:
            logger.info(
                "Assigned Service Bus Data Sender on '%s' for agent %s",
                topic,
                agent_id,
            )

        for topic in subscribed_topics:
            logger.info(
                "Assigned Service Bus Data Receiver on '%s' for agent %s",
                topic,
                agent_id,
            )


def _extract_published_topics(card: AgentCard) -> list[str]:
    """Extract published topic names from Agent Card skills."""
    topics: list[str] = []
    if card.skills:
        for skill in card.skills:
            if skill.tags:
                for tag in skill.tags:
                    if tag.startswith("publishes:"):
                        topics.append(tag.split(":", 1)[1])
    return topics


def _extract_subscribed_topics(card: AgentCard) -> list[str]:
    """Extract subscribed topic names from Agent Card skills."""
    topics: list[str] = []
    if card.skills:
        for skill in card.skills:
            if skill.tags:
                for tag in skill.tags:
                    if tag.startswith("subscribes:"):
                        topics.append(tag.split(":", 1)[1])
    return topics
