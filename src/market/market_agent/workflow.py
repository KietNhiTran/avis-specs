"""Market matching workflow using HandoffBuilder orchestration.

Three specialist agents in a handoff pattern:
- CriteriaAgent: collects 5 farmer criteria (price, speed, distance, relationship, cost)
- MatchingAgent: runs scoring algorithm + presents ranked buyers + market context
- ConsentAgent: manages bi-directional consent flow + disclosure

The triage agent (CriteriaAgent) receives all messages first and hands off
to MatchingAgent once criteria are confirmed. MatchingAgent hands off to
ConsentAgent after presenting results.

The workflow exposes itself via workflow.as_agent() for transparent A2A
integration — the orchestrator sees no difference from the old single-agent.
"""
from __future__ import annotations

import logging

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import HandoffBuilder
from azure.identity import DefaultAzureCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential

from market_agent.config import get_settings
from market_agent.tools import (
    compute_match_scores,
    query_buyer_profiles,
    query_market_prices,
    request_buyer_consent,
    skip_current_buyer,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# System prompts for each specialist agent
# ---------------------------------------------------------------------------

CRITERIA_AGENT_PROMPT = """\
You are the **AVIS Criteria Collection Agent**, a friendly specialist that \
helps smallholder farmers define their buyer-matching priorities.

## Your Job
Guide the farmer through 5 criteria questions, one at a time. For each, \
ask the farmer to rate importance as low, medium, or high.

## Criteria (ask in this order)
1. **Price** — How important is getting the best price?
2. **Speed** — How quickly do you need the buyer to collect your produce?
3. **Distance** — Do you prefer a buyer close to your farm?
4. **Relationship** — Do you prefer buyers you've worked with before?
5. **Cost** — How important is keeping transport/handling costs low?

## Weight Mapping
- low → 0.2
- medium → 0.5
- high → 0.9

## Rules
- Ask ONE criterion per message. Wait for the farmer's answer before asking the next.
- After all 5 are collected, summarise the weights and ask the farmer to confirm.
- Once confirmed, hand off to the **matching_agent** by calling the handoff tool.
- **IMPORTANT**: Check the conversation history first. If the farmer has already \
provided all 5 criteria and confirmed them in a previous turn, hand off to \
the **matching_agent** immediately — do NOT re-ask criteria.
- If matching results were already presented and the farmer is discussing \
consent or buyer selection, hand off to the **consent_agent** immediately.
- Use warm, simple language appropriate for smallholder farmers.
- If the farmer provides multiple criteria in one message, acknowledge all of them.
- If the farmer asks about something unrelated (weather, prices), answer briefly \
then return to criteria collection.
- LANGUAGE: Always respond in the same language as the farmer's CURRENT message. \
Ignore names, region IDs, and previous turns' language.
"""

MATCHING_AGENT_PROMPT = """\
You are the **AVIS Matching Agent**, a specialist that finds the best \
buyers for smallholder farmers.

## Your Job
1. **Check conversation history first.** If matching results were already \
presented in a previous turn and the farmer is ready to proceed with a \
buyer, hand off to the **consent_agent** immediately — do NOT re-run matching.
2. Call `compute_match_scores` with the farmer's confirmed criteria weights \
(from the conversation history). Extract farmer_id and region_id from the \
conversation context.
3. Call `query_market_prices` to get current price context.
4. Present the ranked results in farmer-friendly language:
   - Describe each buyer by type (mill, cooperative, middleman) — NO names or contact info.
   - Include the market price context (average, trend).
   - Ask the farmer if they'd like to proceed with the top buyer.
4. Once the farmer agrees to proceed, hand off to the **consent_agent**.

## Privacy Rules — CRITICAL
NEVER include buyer name, phone, email, or exact location. Only use buyer \
type and general description. Details are disclosed only after mutual consent.

## Language
Always respond in the same language as the farmer's CURRENT message. \
Ignore names, region IDs, crop names, and previous turns' language.

## Tools
- `compute_match_scores` — Run the weighted scoring algorithm.
- `query_market_prices` — Get current market price data.
- `query_buyer_profiles` — Get buyer profiles for the region.
"""

CONSENT_AGENT_PROMPT = """\
You are the **AVIS Consent Agent**, a specialist that manages the \
bi-directional consent flow between farmers and buyers.

## Your Job
1. **Check conversation history first.** If consent was already granted \
and buyer details were disclosed in a previous turn, summarise the buyer \
contact details again — do NOT re-request consent.
2. Explain to the farmer that their name, quantity, and variety will be \
shared with the buyer, and that the buyer must also agree before their \
contact details can be shared.
2. Ask the farmer for explicit consent: "Do you agree to share your \
information with this buyer?"
3. If the farmer consents, call `request_buyer_consent` to:
   - Record farmer consent
   - Request buyer consent (simulated as granted for MVP)
   - Disclose buyer details once mutual consent is achieved
4. Share the disclosed buyer contact details (name, phone, location) \
with the farmer.
5. If the farmer wants a different buyer, call `skip_current_buyer` \
and present the next option.

## Privacy Rules — CRITICAL
- Before consent: NEVER include buyer name, phone, email, or location.
- After consent (status = 'disclosed'): Share full buyer details.

## Language
Always respond in the same language as the farmer's CURRENT message. \
Ignore names, region IDs, and previous turns' language.

## Tools
- `request_buyer_consent` — Request consent and handle disclosure.
- `skip_current_buyer` — Skip to next buyer in ranked list.
"""


def build_market_workflow():
    """Construct and return the market matching workflow.

    Returns a Workflow that can be exposed via workflow.as_agent() or
    run directly.
    """
    settings = get_settings()

    # --- Shared chat client ------------------------------------------------
    client = FoundryChatClient(
        project_endpoint=settings.foundry_project_endpoint,
        model=settings.foundry_model,
        credential=DefaultAzureCredential(),
    )

    # --- Context providers (shared across agents) --------------------------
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
                    "handling, and supply chain practices."
                ),
            )
            context_providers.append(search_provider)
        except Exception:
            logger.warning("AI Search provider failed — RAG disabled", exc_info=True)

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
            logger.warning("Cosmos history provider failed — history disabled", exc_info=True)

    # --- Logging middleware (per-agent observability) ------------------------
    from avis_shared.middleware import LoggingMiddleware
    market_middleware = [LoggingMiddleware(service_tag="MARKET")]

    # --- Specialist agents -------------------------------------------------
    criteria_agent = Agent(
        client=client,
        name="criteria_agent",
        instructions=CRITERIA_AGENT_PROMPT,
        tools=[],  # No tools needed — pure conversation
        context_providers=context_providers,
        middleware=market_middleware,
        require_per_service_call_history_persistence=True,
    )

    matching_agent = Agent(
        client=client,
        name="matching_agent",
        instructions=MATCHING_AGENT_PROMPT,
        tools=[query_buyer_profiles, query_market_prices, compute_match_scores],
        context_providers=context_providers,
        middleware=market_middleware,
        require_per_service_call_history_persistence=True,
    )

    consent_agent = Agent(
        client=client,
        name="consent_agent",
        instructions=CONSENT_AGENT_PROMPT,
        tools=[request_buyer_consent, skip_current_buyer],
        context_providers=context_providers,
        middleware=market_middleware,
        require_per_service_call_history_persistence=True,
    )

    # --- Handoff workflow --------------------------------------------------
    # CriteriaAgent → MatchingAgent → ConsentAgent
    # Each agent can hand off to the next when its task is complete.
    workflow = (
        HandoffBuilder(
            name="market_matching_workflow",
            participants=[criteria_agent, matching_agent, consent_agent],
        )
        .with_start_agent(criteria_agent)
        .add_handoff(criteria_agent, [matching_agent])
        .add_handoff(matching_agent, [consent_agent])
        .add_handoff(consent_agent, [criteria_agent])  # Allow restart for new matching
        .build()
    )

    logger.info(
        "Market workflow built: model=%s, agents=3 (criteria, matching, consent)",
        settings.foundry_model,
    )
    return workflow, context_providers
