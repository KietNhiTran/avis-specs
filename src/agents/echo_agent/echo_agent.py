"""Echo agent implementation using Microsoft Agent Framework.

Task: T034 (Phase 3 — US1)

A reference implementation that:
- Extends ``AvisAgent`` (which extends Microsoft Agent Framework ``BaseAgent``)
- Auto-serves A2A Agent Card declaring echo skills
- Runs a heartbeat loop (30-second interval)
- Echoes received messages back with original correlationId

Registration is performed by the deployment pipeline — echo agent
expects to be pre-registered via POST /v1/registry/agents before startup.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Optional

from agent_framework import AgentResponse, AgentThread

from agent_base.avis_agent import AvisAgent

logger = logging.getLogger(__name__)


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

    async def on_start(self) -> None:
        """Perform echo agent-specific initialisation."""
        logger.info(
            "Echo agent %s (%s) starting — registry=%s",
            self.name,
            self.agent_id,
            self.registry_url,
        )

    async def on_stop(self) -> None:
        """Perform echo agent-specific cleanup."""
        logger.info("Echo agent %s stopping", self.agent_id)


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
