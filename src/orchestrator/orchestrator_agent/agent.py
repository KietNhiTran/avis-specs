"""Orchestrator Agent definition.

Wires together:
- FoundryChatClient for LLM (tool selection = intent classification)
- A2AAgent.as_tool() for climate and market specialist agents
- Local @tool for agronomic fallback (with AI Search RAG)
- AzureAISearchContextProvider for RAG grounding
- CosmosHistoryProvider for conversation persistence

Farmer context (farmer_id, region_id, crops) is injected at the transport
level via a ContextVar — the LLM does NOT need to forward these IDs.
"""
from __future__ import annotations

import contextvars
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

# ContextVar for injecting farmer context into A2A calls at code level.
# Set by the conversation endpoint, read by ContextAwareA2AAgent.
farmer_context_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "farmer_context", default=""
)


class ContextAwareA2AAgent(A2AAgent):
    """A2AAgent subclass that prepends a machine-parseable farmer context header.

    The header uses ---AVIS_CONTEXT--- delimiters and key=value pairs.
    Specialist agents parse this in code (not LLM) to extract farmer_id,
    region_id, etc. reliably.
    """

    def run(self, message, **kwargs):
        ctx = farmer_context_var.get("")
        if ctx:
            message = f"{ctx}\n\n{message}"
        return super().run(message, **kwargs)


def _normalise_a2a_url(url: str) -> str:
    """Ensure A2A URLs have trailing slash (Starlette mount redirect fix)."""
    return url.rstrip("/") + "/"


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

    if settings.climate_agent_url:
        climate_url = _normalise_a2a_url(settings.climate_agent_url)
        climate_a2a = ContextAwareA2AAgent(
            url=climate_url,
            name="Climate Risk Agent",
            description="Specialist climate risk assessment agent",
            timeout=120.0,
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
        logger.info("Climate A2A tool registered: %s", climate_url)

    if settings.market_agent_url:
        market_url = _normalise_a2a_url(settings.market_agent_url)
        market_a2a = ContextAwareA2AAgent(
            url=market_url,
            name="Market Intelligence Agent",
            description="Specialist market intelligence and buyer-matching agent",
            timeout=120.0,
        )
        market_tool = market_a2a.as_tool(
            name="match_market_buyer",
            description=(
                "Find buyer-seller matches for a farmer's crops, analyze current "
                "market prices and trends, and facilitate introductions between "
                "farmers and buyers. Use this for ANY message related to selling "
                "produce, market prices, finding buyers, crop prices, trade "
                "opportunities, buyer criteria, or consent. Route ALL follow-up "
                "messages in a market conversation to this tool."
            ),
            arg_name="query",
            arg_description="The farmer's message about markets, prices, or selling crops",
            propagate_session=True,
        )
        tools.append(market_tool)
        logger.info("Market A2A tool registered: %s", market_url)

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
