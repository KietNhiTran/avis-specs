"""Orchestrator Agent definition.

Wires together:
- FoundryChatClient for LLM (tool selection = intent classification)
- A2AAgent.as_tool() for climate and market specialist agents
- Local @tool for agronomic fallback (with AI Search RAG)
- AzureAISearchContextProvider for RAG grounding
- CosmosHistoryProvider for conversation persistence
"""
from __future__ import annotations

import logging

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework_a2a import A2AAgent
from agent_framework_azure_ai_search import AzureAISearchContextProvider
from agent_framework_azure_cosmos import CosmosHistoryProvider
from azure.identity import DefaultAzureCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential

from orchestrator_agent.config import get_settings
from orchestrator_agent.prompts.system_prompt import SYSTEM_PROMPT
from orchestrator_agent.tools import query_agricultural_knowledge

logger = logging.getLogger(__name__)


def build_agent() -> Agent:
    """Construct and return the Orchestrator Agent instance."""
    settings = get_settings()

    # --- Chat client (Azure AI Foundry V2) ---------------------------------
    client = FoundryChatClient(
        project_endpoint=settings.foundry_project_endpoint,
        model=settings.foundry_model,
        credential=DefaultAzureCredential(),
    )

    # --- A2A tools: specialist agents as tools -----------------------------
    tools = []

    # Climate agent tool
    if settings.climate_agent_url:
        climate_a2a = A2AAgent(
            url=settings.climate_agent_url,
            name="Climate Risk Agent",
            description="Specialist climate risk assessment agent",
        )
        climate_tool = climate_a2a.as_tool(
            name="assess_climate_risk",
            description=(
                "Assess weather and climate risks for a farmer's region. "
                "Provides severity-classified alerts with agronomic remediation "
                "advice for hazards like heat stress, drought, flooding, cold "
                "snaps, and pest/disease outbreaks. Use this when the farmer "
                "asks about weather, climate, temperature, rainfall, flooding, "
                "drought, storms, or how weather affects their crops."
            ),
            arg_name="query",
            arg_description="The farmer's question about weather or climate risks",
            propagate_session=True,
        )
        tools.append(climate_tool)
        logger.info("Climate A2A tool registered: %s", settings.climate_agent_url)

    # Market agent tool
    if settings.market_agent_url:
        market_a2a = A2AAgent(
            url=settings.market_agent_url,
            name="Market Intelligence Agent",
            description="Specialist market intelligence and buyer-matching agent",
        )
        market_tool = market_a2a.as_tool(
            name="match_market_buyer",
            description=(
                "Find buyer-seller matches for a farmer's crops, analyze current "
                "market prices and trends, and facilitate introductions between "
                "farmers and buyers. Use this when the farmer asks about selling "
                "produce, market prices, finding buyers, crop prices, trade "
                "opportunities, or wants to connect with a buyer."
            ),
            arg_name="query",
            arg_description="The farmer's question about markets, prices, or selling crops",
            propagate_session=True,
        )
        tools.append(market_tool)
        logger.info("Market A2A tool registered: %s", settings.market_agent_url)

    # Agronomic fallback tool (local — agent is 'planned')
    tools.append(query_agricultural_knowledge)

    # --- RAG context provider (agentic mode) — for agronomic fallback ------
    context_providers: list = []
    if settings.azure_search_endpoint:
        try:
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
                    "Search the agricultural knowledge base for farming advice, "
                    "pest and disease management, climate adaptation techniques, "
                    "water management, soil health, crop varieties, and best "
                    "practices relevant to the farmer's question and region."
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
            history_provider = CosmosHistoryProvider(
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

    # --- Agent -------------------------------------------------------------
    agent = Agent(
        client=client,
        name=settings.agent_name,
        instructions=SYSTEM_PROMPT,
        tools=tools,
        context_providers=context_providers,
    )

    logger.info(
        "Orchestrator Agent built: model=%s, tools=%d, providers=%d",
        settings.foundry_model,
        len(tools),
        len(context_providers),
    )
    return agent
