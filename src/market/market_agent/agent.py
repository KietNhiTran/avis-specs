"""Market Intelligence Agent definition.

Wires together FoundryChatClient, AzureAISearchContextProvider (agentic mode),
CosmosHistoryProvider, @tool functions, and the system prompt.

This is the primary agent builder — produces a single stateless Agent that
navigates the criteria→matching→consent flow using conversation history
(CosmosHistoryProvider) and an external state machine (matching records in
Cosmos DB). No in-memory workflow state.
"""
from __future__ import annotations

import logging

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential

from market_agent.config import get_settings
from market_agent.prompts.system_prompt import SYSTEM_PROMPT
from market_agent.tools import (
    compute_match_scores,
    get_matching_status,
    query_buyer_profiles,
    query_market_prices,
    request_buyer_consent,
    skip_current_buyer,
)

logger = logging.getLogger(__name__)


def build_agent() -> Agent:
    """Construct and return the Market Intelligence Agent instance."""
    settings = get_settings()

    # --- Chat client (Azure AI Foundry V2) ---------------------------------
    client = FoundryChatClient(
        project_endpoint=settings.foundry_project_endpoint,
        model=settings.foundry_model,
        credential=DefaultAzureCredential(),
    )

    # --- RAG context provider (agentic mode via Foundry IQ) ----------------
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
                    "Search the agricultural knowledge base for market intelligence, "
                    "crop pricing trends, buyer-seller matching guidance, post-harvest "
                    "handling, and supply chain practices relevant to the farmer's "
                    "crops and region."
                ),
            )
            context_providers.append(search_provider)
        except Exception:
            logger.warning("AI Search context provider failed to init — RAG disabled", exc_info=True)
    else:
        logger.info("AZURE_SEARCH_ENDPOINT not set — RAG disabled")

    # --- Conversation history (Cosmos DB) ----------------------------------
    if settings.cosmos_endpoint:
        try:
            from agent_framework_azure_cosmos import CosmosHistoryProvider

            history_provider = CosmosHistoryProvider(
                source_id="market-agent",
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
            logger.warning("Cosmos history provider failed to init — history disabled", exc_info=True)
    else:
        logger.info("COSMOS_ENDPOINT not set — conversation history disabled")

    # --- Middleware ---------------------------------------------------------
    from avis_shared.middleware import LoggingMiddleware

    # --- Agent -------------------------------------------------------------
    agent = Agent(
        client=client,
        name=settings.agent_name,
        instructions=SYSTEM_PROMPT,
        tools=[
            get_matching_status,
            query_buyer_profiles,
            query_market_prices,
            compute_match_scores,
            request_buyer_consent,
            skip_current_buyer,
        ],
        context_providers=context_providers,
        middleware=[LoggingMiddleware(service_tag="MARKET")],
    )

    logger.info(
        "Market Agent built: model=%s, search_index=%s",
        settings.foundry_model,
        settings.azure_search_index_name,
    )
    return agent
