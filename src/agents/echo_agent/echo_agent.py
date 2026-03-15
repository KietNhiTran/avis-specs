"""Echo agent implementation using Microsoft Agent Framework.

Tasks: T034 (Phase 3 — US1), T039 (Phase 4 — US2), T048 (Phase 6 — US4)

A reference implementation that:
- Extends ``AvisAgent`` (which extends Microsoft Agent Framework ``BaseAgent``)
- Auto-serves A2A Agent Card declaring echo skills
- Runs a heartbeat loop (30-second interval)
- Echoes received messages back with original correlationId
- Subscribes to ``echo-requests`` topic, echoes to ``echo-responses`` (T039)
- Integrates with App Configuration for runtime config reads (T048)

Registration is performed by the deployment pipeline — echo agent
expects to be pre-registered via POST /v1/registry/agents before startup.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any, Optional

from agent_framework import AgentResponse, AgentThread

from agent_base.avis_agent import AvisAgent
from agent_base.config import AppConfigClient
from agent_base.messaging import MessagePublisher, MessageSubscriber
from registry.models.message_envelope import MessageEnvelope

logger = logging.getLogger(__name__)

_ECHO_REQUEST_TOPIC = "echo-requests"
_ECHO_RESPONSE_TOPIC = "echo-responses"
_ECHO_SUBSCRIPTION = "echo-agent"


class EchoAgent(AvisAgent):
    """Echo agent — reference implementation for AVIS platform.

    Echoes received messages back to the caller with the original
    ``correlationId`` preserved.  Used for platform validation and
    integration testing.
    """

    async def run(
        self,
        messages: str | list[Any],
        *,
        thread: Optional[AgentThread] = None,
        **kwargs: Any,
    ) -> AgentResponse:
        """Echo the received message back.

        Parameters
        ----------
        messages:
            Input message string or list of message objects.
        thread:
            Optional conversation thread for context.
        **kwargs:
            Additional keyword arguments.

        Returns
        -------
        AgentResponse
            Response containing the echoed message.
        """
        if isinstance(messages, str):
            echo_content = f"ECHO: {messages}"
        elif isinstance(messages, list) and messages:
            last = messages[-1]
            text = getattr(last, "content", str(last))
            echo_content = f"ECHO: {text}"
        else:
            echo_content = "ECHO: (empty message)"

        logger.info(
            "Echo agent %s echoed message (thread=%s)",
            self.agent_id,
            thread.id if thread else "none",
        )

        return AgentResponse(message=echo_content)

    # ── Configuration Integration (T048) ─────────────────────────────────

    async def _init_config(self) -> None:
        """Initialise App Configuration client for runtime config reads."""
        self._config = AppConfigClient(
            endpoint=self.app_config_endpoint,
            credential=self.credential,
            on_refresh=self._on_config_change,
        )
        await self._config.start_refresh()

        # Read initial config values
        heartbeat = await self._config.get_int(
            "avis/agent/heartbeat-interval-seconds",
            default=self.heartbeat_interval_seconds,
        )
        if heartbeat != self.heartbeat_interval_seconds:
            logger.info(
                "Config override: heartbeat interval %d → %d",
                self.heartbeat_interval_seconds,
                heartbeat,
            )
            self.heartbeat_interval_seconds = heartbeat

        retention = await self._config.get_int(
            "avis/messaging/retention-hours",
            default=72,
        )
        logger.info(
            "Config: heartbeat_interval=%ds, messaging_retention=%dh",
            self.heartbeat_interval_seconds,
            retention,
        )

    def _on_config_change(
        self, key: str, old_value: Any, new_value: Any
    ) -> None:
        """Handle runtime config changes without restart (SC-005)."""
        logger.info(
            "Config hot-reload: key=%s old=%s new=%s",
            key,
            old_value,
            new_value,
        )
        if key == "avis/agent/heartbeat-interval-seconds":
            try:
                self.heartbeat_interval_seconds = int(new_value)
                logger.info(
                    "Heartbeat interval updated to %ds",
                    self.heartbeat_interval_seconds,
                )
            except (ValueError, TypeError):
                logger.warning("Invalid heartbeat interval value: %s", new_value)

    # ── Messaging Integration (T039) ─────────────────────────────────────

    async def on_start(self) -> None:
        """Perform echo agent-specific initialisation."""
        logger.info(
            "Echo agent %s (%s) starting — registry=%s",
            self.name,
            self.agent_id,
            self.registry_url,
        )

        # Initialise config client (T048)
        await self._init_config()

        # Initialise publisher and subscriber
        self._publisher = MessagePublisher(
            namespace=self.service_bus_namespace,
            credential=self.credential,
        )
        self._subscriber = MessageSubscriber(
            namespace=self.service_bus_namespace,
            credential=self.credential,
        )

        # Start subscription listener in background
        self._subscription_task: Optional[asyncio.Task[None]] = asyncio.create_task(
            self._listen_for_messages()
        )

    async def on_stop(self) -> None:
        """Perform echo agent-specific cleanup."""
        logger.info("Echo agent %s stopping", self.agent_id)
        if hasattr(self, "_subscription_task") and self._subscription_task:
            self._subscription_task.cancel()
            try:
                await self._subscription_task
            except asyncio.CancelledError:
                pass
        if hasattr(self, "_publisher"):
            await self._publisher.close()
        if hasattr(self, "_subscriber"):
            await self._subscriber.close()
        if hasattr(self, "_config"):
            await self._config.close()

    async def _listen_for_messages(self) -> None:
        """Subscribe to echo-requests and echo back to echo-responses."""
        try:
            await self._subscriber.subscribe(
                topic=_ECHO_REQUEST_TOPIC,
                subscription=_ECHO_SUBSCRIPTION,
                handler=self._handle_echo_message,
            )
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception(
                "Echo agent %s subscription listener failed", self.agent_id
            )

    async def _handle_echo_message(self, envelope: MessageEnvelope) -> None:
        """Handle an incoming echo request — echo payload to response topic."""
        logger.info(
            "Echo agent received message %s from %s",
            envelope.message_id,
            envelope.source_agent_id,
        )

        await self._publisher.publish(
            topic=_ECHO_RESPONSE_TOPIC,
            payload=envelope.payload,
            source_agent_id=self.agent_id,
            correlation_id=str(envelope.correlation_id),
            reply_to_topic=envelope.reply_to_topic,
            published_topics=[_ECHO_RESPONSE_TOPIC],
        )


def create_echo_agent() -> EchoAgent:
    """Factory function to create an EchoAgent from environment variables."""
    return EchoAgent(
        name="echo-agent",
        description=(
            "Reference echo agent for AVIS platform validation. "
            "Echoes received messages with correlationId preserved."
        ),
        agentId=os.getenv("AGENT_ID", "echo-agent-001"),
        registryUrl=os.getenv(
            "REGISTRY_URL", "https://avis-registry.internal"
        ),
        serviceBusNamespace=os.getenv(
            "SERVICE_BUS_NAMESPACE", "avis-servicebus.servicebus.windows.net"
        ),
        appConfigEndpoint=os.getenv(
            "APP_CONFIG_ENDPOINT",
            "https://avis-appconfig.azconfig.io",
        ),
        heartbeatIntervalSeconds=int(
            os.getenv("HEARTBEAT_INTERVAL_SECONDS", "30")
        ),
    )


if __name__ == "__main__":
    import asyncio

    from agent_base.observability import configure_logging

    configure_logging(service_name="echo-agent")

    agent = create_echo_agent()

    async def main() -> None:
        await agent.start()
        try:
            # Keep running until interrupted
            while True:
                await asyncio.sleep(1)
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        finally:
            await agent.stop()

    asyncio.run(main())
