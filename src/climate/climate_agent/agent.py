"""Climate Risk Alert Agent definition.

Wires together FoundryChatClient, AzureAISearchContextProvider (agentic mode),
CosmosHistoryProvider, @tool functions, and the system prompt.
"""
from __future__ import annotations

import logging

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential

from climate_agent.config import get_settings
from climate_agent.prompts.system_prompt import SYSTEM_PROMPT
from climate_agent.tools import create_alert, get_active_alerts, query_weather_data, send_simulated_sms

logger = logging.getLogger(__name__)


def build_agent() -> Agent:
    """Construct and return the Climate Risk Agent instance."""
    settings = get_settings()

    # --- Chat client (Azure AI Foundry V2) ---------------------------------
    client = FoundryChatClient(
        project_endpoint=settings.foundry_project_endpoint,
        model=settings.foundry_model,
        credential=DefaultAzureCredential(),
    )

    # --- Context providers (RAG + history) ---------------------------------
    context_providers: list = []

    if settings.azure_search_endpoint:
        try:
            from agent_framework_azure_ai_search import AzureAISearchContextProvider

            search_provider = AzureAISearchContextProvider(
                endpoint=settings.azure_search_endpoint,
                index_name=settings.azure_search_index_name,
                credential=AsyncDefaultAzureCredential(),
                mode="agentic",
                azure_openai_resource_url=settings.azure_search_azure_openai_resource_url,
                model=settings.foundry_model,
                knowledge_base_output_mode="extractive_data",
                retrieval_reasoning_effort=settings.retrieval_reasoning_effort,
                retrieval_instructions=(
                    "Search the agricultural knowledge base for pest and disease management, "
                    "climate adaptation techniques, water management, and crop "
                    "best practices relevant to the farmer's region."
                ),
            )
            context_providers.append(search_provider)
        except Exception:
            logger.warning("AI Search provider failed — RAG disabled", exc_info=True)
    else:
        logger.info("AZURE_SEARCH_ENDPOINT not set — RAG disabled")

    if settings.cosmos_endpoint:
        try:
            from agent_framework_azure_cosmos import CosmosHistoryProvider

            history_provider = CosmosHistoryProvider(
                source_id="climate-agent",
                endpoint=settings.cosmos_endpoint,
                database_name=settings.cosmos_database,
                container_name=settings.cosmos_history_container,
                credential=AsyncDefaultAzureCredential(),
                store_inputs=True,
                store_outputs=True,
                load_messages=True,
            )
            context_providers.append(history_provider)
        except Exception:
            logger.warning("Cosmos history provider failed — history disabled", exc_info=True)
    else:
        logger.info("COSMOS_ENDPOINT not set — conversation history disabled")

    # --- Middleware ---------------------------------------------------------
    from avis_shared.middleware import LoggingMiddleware

    # --- Agent -------------------------------------------------------------
    agent = Agent(
        client=client,
        name=settings.agent_name,
        instructions=SYSTEM_PROMPT,
        tools=[get_active_alerts, query_weather_data, create_alert, send_simulated_sms],
        context_providers=context_providers,
        middleware=[LoggingMiddleware(service_tag="CLIMATE")],
    )

    logger.info(
        "Climate Agent built: model=%s, search_index=%s",
        settings.foundry_model,
        settings.azure_search_index_name,
    )
    return agent
