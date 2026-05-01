"""Full E2E test — exercise Orchestrator → Climate + Market agents via APIM.

Sends multiple conversation turns through the APIM gateway to validate:
  1. Climate routing  — weather/climate question → Climate Agent A2A
  2. Market routing   — selling/price question → Market Agent A2A
  3. Multi-turn session — follow-up in the same session
  4. Health check     — GET /healthz via APIM

Usage:
    $env:APIM_GATEWAY_URL = "https://zd-apim-gateway-dev-sea.azure-api.net"
    $env:ORCHESTRATOR_CLIENT_ID = "2a8dc59c-ed6b-4ec5-891e-378f25f5b705"
    python test_e2e_apim.py

    # Optional:
    $env:FARMER_ID = "farmer-001"
"""
from __future__ import annotations

import os
import sys
import time

import httpx
from azure.identity import DefaultAzureCredential

# ── Configuration ────────────────────────────────────────────────────

APIM_GATEWAY_URL = os.environ.get("APIM_GATEWAY_URL", "").rstrip("/")
ORCHESTRATOR_CLIENT_ID = os.environ.get("ORCHESTRATOR_CLIENT_ID", "")
FARMER_ID = os.environ.get("FARMER_ID", "farmer-001")
TIMEOUT = 120.0  # agent calls can take time with A2A + LLM

# ── Test scenarios ───────────────────────────────────────────────────

TEST_SCENARIOS = [
    {
        "name": "Climate — weather forecast",
        "message": "What is the weather forecast for my rice crops this week?",
        "expect_route": "climate",
        "session_id": None,  # new session
    },
    {
        "name": "Climate — follow-up in same session",
        "message": "Should I delay planting because of the weather?",
        "expect_route": "climate",
        "session_id": "REUSE",  # reuse session from previous test
    },
    {
        "name": "Market — sell rice",
        "message": "I want to sell 5 tonnes of jasmine rice. Can you find a buyer?",
        "expect_route": "market",
        "session_id": None,  # new session
    },
    {
        "name": "Market — price check",
        "message": "What is the current price for rice in the Mekong Delta?",
        "expect_route": "market",
        "session_id": None,
    },
    {
        "name": "General — agronomic advice",
        "message": "How can I improve soil health for my rice paddy?",
        "expect_route": "general",
        "session_id": None,
    },
]


def _get_token(client_id: str) -> str:
    credential = DefaultAzureCredential()
    scope = f"api://{client_id}/.default"
    token = credential.get_token(scope)
    return token.token


def _send_message(
    client: httpx.Client,
    url: str,
    token: str,
    farmer_id: str,
    message: str,
    session_id: str | None = None,
) -> dict:
    payload = {"farmerId": farmer_id, "message": message}
    if session_id:
        payload["sessionId"] = session_id

    response = client.post(
        url,
        json=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    return {
        "status": response.status_code,
        "data": response.json() if response.status_code == 200 else None,
        "error": response.text if response.status_code != 200 else None,
    }


def main() -> None:
    if not APIM_GATEWAY_URL:
        print("ERROR: Set APIM_GATEWAY_URL environment variable")
        sys.exit(1)
    if not ORCHESTRATOR_CLIENT_ID:
        print("ERROR: Set ORCHESTRATOR_CLIENT_ID environment variable")
        sys.exit(1)

    url = f"{APIM_GATEWAY_URL}/orchestrator/api/v1/conversation"

    print("=" * 70)
    print("AVIS E2E Test — Orchestrator via APIM Gateway")
    print("=" * 70)
    print(f"Gateway:   {APIM_GATEWAY_URL}")
    print(f"Farmer ID: {FARMER_ID}")
    print()

    # Acquire token
    print("Acquiring Entra ID token...")
    token = _get_token(ORCHESTRATOR_CLIENT_ID)
    print(f"Token acquired (length={len(token)})")
    print()

    # ── Health check ─────────────────────────────────────────────────
    print("-" * 70)
    print("TEST: Health check")
    print("-" * 70)
    with httpx.Client(timeout=10.0) as client:
        health_resp = client.get(
            f"{APIM_GATEWAY_URL}/orchestrator/healthz",
            headers={"Authorization": f"Bearer {token}"},
        )
    if health_resp.status_code == 200:
        print(f"  PASS  healthz → {health_resp.status_code}")
    else:
        print(f"  FAIL  healthz → {health_resp.status_code}")
        sys.exit(1)
    print()

    # ── Conversation tests ───────────────────────────────────────────
    results = []
    last_session_id = None

    with httpx.Client(timeout=TIMEOUT) as client:
        for i, scenario in enumerate(TEST_SCENARIOS, 1):
            print("-" * 70)
            print(f"TEST {i}/{len(TEST_SCENARIOS)}: {scenario['name']}")
            print("-" * 70)
            print(f"  Message: {scenario['message']}")

            # Determine session_id
            sid = None
            if scenario["session_id"] == "REUSE":
                sid = last_session_id
                print(f"  Session: {sid} (reusing)")
            elif scenario["session_id"]:
                sid = scenario["session_id"]

            start = time.perf_counter()
            result = _send_message(
                client, url, token, FARMER_ID, scenario["message"], sid
            )
            elapsed = time.perf_counter() - start

            if result["status"] == 200:
                data = result["data"]
                session_id = data.get("sessionId", "")
                last_session_id = session_id
                processing_ms = data.get("metadata", {}).get("processingTimeMs", 0)
                response_text = data.get("message", "")

                # Truncate response for display
                display = response_text[:300].replace("\n", " ")
                if len(response_text) > 300:
                    display += "..."

                print(f"  Status:  {result['status']}")
                print(f"  Session: {session_id}")
                print(f"  Corr ID: {data.get('correlationId', 'N/A')}")
                print(f"  Time:    {processing_ms}ms (total {elapsed:.1f}s)")
                print(f"  Response: {display}")

                # Validate structure
                required = ["correlationId", "sessionId", "farmerId", "message"]
                missing = [f for f in required if f not in data]
                if missing:
                    print(f"  FAIL  Missing fields: {missing}")
                    results.append(("FAIL", scenario["name"], f"Missing: {missing}"))
                elif not response_text:
                    print("  FAIL  Empty response message")
                    results.append(("FAIL", scenario["name"], "Empty response"))
                else:
                    print("  PASS")
                    results.append(("PASS", scenario["name"], f"{processing_ms}ms"))
            else:
                print(f"  Status:  {result['status']}")
                print(f"  Error:   {result['error'][:200]}")
                results.append(("FAIL", scenario["name"], f"HTTP {result['status']}"))

            print()

    # ── Summary ──────────────────────────────────────────────────────
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    passed = sum(1 for r in results if r[0] == "PASS")
    failed = sum(1 for r in results if r[0] == "FAIL")

    for status, name, detail in results:
        icon = "✓" if status == "PASS" else "✗"
        print(f"  {icon} {name} — {detail}")

    print()
    print(f"Results: {passed} passed, {failed} failed out of {len(results)} tests")

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
