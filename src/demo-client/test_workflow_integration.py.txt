r"""Integration test: Market workflow end-to-end via workflow.run().

Tests the HandoffBuilder workflow directly -- no HTTP server needed.
Uses workflow.run(message) for turn 1 and workflow.run(responses={...})
for subsequent turns, following the handoff request/response protocol.

Requires Azure credentials (Foundry + Cosmos) so skip in CI without secrets.

Run:
    cd src/market
    # Load env vars first:
    Get-Content .env | Where-Object { $_ -match '^\w' } | ForEach-Object {
        $k, $v = $_ -split '=', 2
        [System.Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
    }
    python -m pytest tests/integration/test_workflow_integration.py -v -s
"""
from __future__ import annotations

import os

import pytest

# Skip entire module if no Foundry endpoint configured
pytestmark = pytest.mark.skipif(
    not os.environ.get("FOUNDRY_PROJECT_ENDPOINT"),
    reason="FOUNDRY_PROJECT_ENDPOINT not set -- skip live integration tests",
)


@pytest.fixture(scope="module")
def workflow():
    """Build the market workflow. Module-scoped (created once)."""
    from market_agent.services.cosmos_service import CosmosService
    from market_agent.tools import init_tools
    from market_agent.workflow import build_market_workflow

    cosmos = CosmosService()
    init_tools(cosmos)
    return build_market_workflow()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _run_workflow_turn(workflow, *, message=None, responses=None):
    """Run a single workflow turn, collecting text and pending requests.

    Returns (text, pending_requests).
    """
    if message is not None:
        stream = workflow.run(message, stream=True)
    elif responses is not None:
        stream = workflow.run(responses=responses, stream=True)
    else:
        raise ValueError("Provide message or responses")

    text_parts = []
    pending = []

    async for event in stream:
        if event.type == "output" and hasattr(event.data, "text") and event.data.text:
            text_parts.append(event.data.text)
        elif event.type == "request_info":
            pending.append(event)

    return "".join(text_parts), pending


async def _respond(workflow, pending, user_message):
    """Respond to a pending HandoffAgentUserRequest with a user message."""
    from agent_framework.orchestrations import HandoffAgentUserRequest

    if not pending:
        return "", []
    request_id = pending[0].request_id
    user_msgs = HandoffAgentUserRequest.create_response(user_message)
    return await _run_workflow_turn(workflow, responses={request_id: user_msgs})


def _set_farmer_context():
    from avis_shared.context_header import FarmerContext, agent_farmer_context
    agent_farmer_context.set(FarmerContext(
        farmer_id="farmer-001-minh",
        region_id="VN-CT-codo",
    ))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_turn1_criteria_agent_asks_price(workflow):
    """Turn 1: farmer wants to sell -> criteria_agent asks first question."""
    _set_farmer_context()

    text, pending = await _run_workflow_turn(
        workflow,
        message="Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: "
                "I want to sell my IR 50404 rice, about 3.6 tonnes.",
    )

    assert text, "Expected non-empty response"
    assert any(w in text.lower() for w in ["price", "important", "criteria"]), (
        f"Expected price question, got: {text[:200]}"
    )
    assert pending, "Expected pending request for next user input"
    print(f"\n[Turn 1]\n{text[:300].encode('ascii', 'replace').decode()}")


@pytest.mark.asyncio
async def test_criteria_flow_6_turns(workflow):
    """Turns 1-6: collect all 5 criteria then expect weight summary."""
    _set_farmer_context()

    text, pending = await _run_workflow_turn(
        workflow,
        message="Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: "
                "I want to sell my IR 50404 rice.",
    )
    print(f"\n[Turn 1] {text[:200].encode('ascii', 'replace').decode()}")

    criteria_answers = [
        "Price is very important. High.",
        "Speed is medium.",
        "Distance is high.",
        "Relationship is low.",
        "Cost is medium.",
    ]
    for i, answer in enumerate(criteria_answers, 2):
        text, pending = await _respond(workflow, pending, answer)
        print(f"[Turn {i}] {text[:200].encode('ascii', 'replace').decode()}")

    # After all 5 criteria, expect summary
    assert any(w in text.lower() for w in ["confirm", "summary", "weight", "correct", "price"]), (
        f"Expected weight summary, got: {text[:200]}"
    )


@pytest.mark.asyncio
async def test_full_flow_criteria_to_consent(workflow):
    """Turns 1-8: criteria -> matching -> consent -> disclosure."""
    _set_farmer_context()

    # Turn 1
    text, pending = await _run_workflow_turn(
        workflow,
        message="Farmer 'farmer-001-minh' in region 'VN-CT-codo' says: "
                "I want to sell my IR 50404 rice, about 3.6 tonnes.",
    )
    print(f"\n[Start] {text[:300].encode('ascii', 'replace').decode()}")

    # Turns 2-6: criteria
    for label, answer in [
        ("Price", "Price is very important. High."),
        ("Speed", "Speed is medium."),
        ("Distance", "Distance is high."),
        ("Relationship", "Relationship is low."),
        ("Cost", "Cost is medium."),
    ]:
        text, pending = await _respond(workflow, pending, answer)
        print(f"[{label}] {text[:200].encode('ascii', 'replace').decode()}")

    # Turn 7: confirm
    text, pending = await _respond(
        workflow, pending,
        "Yes, those weights look correct. Please find me the best buyers.",
    )
    print(f"[Confirm] {text[:400].encode('ascii', 'replace').decode()}")
    assert any(w in text.lower() for w in ["buyer", "match", "mill", "cooperative", "score"]), (
        f"Expected buyer results, got: {text[:200]}"
    )

    # Turn 8: consent
    if pending:
        text, pending = await _respond(
            workflow, pending,
            "Yes, I agree to share my name, quantity, and variety with the first buyer.",
        )
        print(f"[Consent] {text[:400].encode('ascii', 'replace').decode()}")
        assert any(w in text.lower() for w in ["phone", "contact", "consent", "disclosed", "name"]), (
            f"Expected disclosure, got: {text[:200]}"
        )
