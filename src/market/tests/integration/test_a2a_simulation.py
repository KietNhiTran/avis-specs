"""Test: Simulate A2A multi-turn with a single stateless agent.

Each turn creates a fresh AgentSession (matching A2AExecutor behavior).
Conversation history from CosmosHistoryProvider provides continuity.
Matching records in Cosmos provide phase state via get_matching_status.

Run:
    cd src/market
    # Load env vars
    python -m pytest tests/integration/test_a2a_simulation.py -v -s
"""
from __future__ import annotations

import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("FOUNDRY_PROJECT_ENDPOINT"),
    reason="FOUNDRY_PROJECT_ENDPOINT not set",
)


@pytest.fixture(scope="module")
def market_agent():
    """Build the single stateless agent (same as app.py lifespan does)."""
    from market_agent.agent import build_agent
    from market_agent.services.cosmos_service import CosmosService
    from market_agent.tools import init_tools

    cosmos = CosmosService()
    init_tools(cosmos)
    return build_agent()


def _safe_print(label, text):
    print(f"[{label}] {text[:300].encode('ascii', 'replace').decode()}")


async def _a2a_turn(agent, session_id: str, message: str) -> str:
    """Simulate one A2A turn: fresh session, single agent.run(), extract text.

    This is exactly what A2AExecutor does on each HTTP request —
    creates a fresh AgentSession with the context_id as session_id.
    """
    from agent_framework import AgentSession

    session = AgentSession(session_id=session_id)
    result = await agent.run(message, session=session)

    # Extract text (same as A2AExecutor.handle_events)
    if hasattr(result, "text") and result.text:
        return result.text
    if hasattr(result, "messages") and result.messages:
        return "\n".join(
            m.text for m in result.messages if hasattr(m, "text") and m.text
        )
    return str(result)


@pytest.mark.asyncio
async def test_a2a_sim_turn1(market_agent):
    """Turn 1: fresh session, agent should ask about price criteria."""
    from avis_shared.context_header import FarmerContext, agent_farmer_context
    agent_farmer_context.set(FarmerContext(
        farmer_id="farmer-001-minh", region_id="VN-CT-codo",
    ))

    text = await _a2a_turn(
        market_agent,
        session_id="test-a2a-session-001",
        message="Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: "
                "I want to sell my IR 50404 rice, about 3.6 tonnes.",
    )

    _safe_print("Turn 1", text)
    assert text, "Expected non-empty response"


@pytest.mark.asyncio
async def test_a2a_sim_multi_turn(market_agent):
    """Multi-turn: fresh session each turn (A2A pattern). History provides continuity."""
    from avis_shared.context_header import FarmerContext, agent_farmer_context
    agent_farmer_context.set(FarmerContext(
        farmer_id="farmer-001-minh", region_id="VN-CT-codo",
    ))

    sid = "test-a2a-session-002"

    turns = [
        ("Start", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: I want to sell my IR 50404 rice."),
        ("Price", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: Price is very important. High."),
        ("Speed", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: Speed is medium."),
        ("Distance", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: Distance is high."),
        ("Relationship", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: Relationship is low."),
        ("Cost", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: Cost is medium."),
        ("Confirm", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: Yes, those weights look correct. Find me buyers."),
        ("Consent", "Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: Yes, share my info with the first buyer."),
    ]

    results = {}
    for label, msg in turns:
        text = await _a2a_turn(market_agent, session_id=sid, message=msg)
        results[label] = text
        _safe_print(label, text)

    # After confirm: should have buyer results
    assert any(w in results["Confirm"].lower() for w in ["buyer", "match", "mill"]), (
        f"Expected buyers after confirm: {results['Confirm'][:200]}"
    )

    # After consent: should have disclosure
    assert any(w in results["Consent"].lower() for w in ["phone", "contact", "name", "consent"]), (
        f"Expected disclosure after consent: {results['Consent'][:200]}"
    )
