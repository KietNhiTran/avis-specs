"""Test: Simulate A2A multi-turn by creating a fresh session each turn.

This mirrors what A2AExecutor does: create_session(session_id=context_id)
on every call, so the workflow starts fresh each turn. Conversation
history from CosmosHistoryProvider provides continuity.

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
def workflow_agent():
    """Build the workflow agent (same as app.py lifespan does)."""
    from market_agent.services.cosmos_service import CosmosService
    from market_agent.tools import init_tools
    from market_agent.workflow import build_market_workflow

    cosmos = CosmosService()
    init_tools(cosmos)
    workflow = build_market_workflow()
    return workflow.as_agent(name="test-a2a-sim")


def _safe_print(label, text):
    print(f"[{label}] {text[:300].encode('ascii', 'replace').decode()}")


async def _a2a_turn(agent, session_id: str, message: str) -> str:
    """Simulate one A2A turn: fresh session, single agent.run(), extract text.

    This is exactly what A2AExecutor does on each HTTP request.
    Clears pending_requests to avoid stale state from previous turns
    (WorkflowAgent stores them on the instance, not the session).
    """

    # A2AExecutor creates a fresh session each call
    session = agent.create_session(session_id=session_id)

    # Clear stale pending_requests from previous turn
    if hasattr(agent, "pending_requests"):
        agent.pending_requests.clear()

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
async def test_a2a_sim_turn1(workflow_agent):
    """Turn 1: fresh session, criteria agent should ask about price."""
    from avis_shared.context_header import FarmerContext, agent_farmer_context
    agent_farmer_context.set(FarmerContext(
        farmer_id="farmer-001-minh", region_id="VN-CT-codo",
    ))

    text = await _a2a_turn(
        workflow_agent,
        session_id="test-a2a-session-001",
        message="Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: "
                "I want to sell my IR 50404 rice, about 3.6 tonnes.",
    )

    _safe_print("Turn 1", text)
    assert text, "Expected non-empty response"
    assert any(w in text.lower() for w in ["price", "important", "criteria"]), (
        f"Expected price question, got: {text[:200]}"
    )


@pytest.mark.asyncio
async def test_a2a_sim_multi_turn(workflow_agent):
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
        text = await _a2a_turn(workflow_agent, session_id=sid, message=msg)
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
