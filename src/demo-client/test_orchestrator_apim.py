"""Test script — call Orchestrator Agent via APIM gateway with Entra ID auth.

Acquires a token via DefaultAzureCredential, sends a test conversation
request to the APIM-fronted orchestrator endpoint, and validates the response.

Usage:
    export APIM_GATEWAY_URL=https://<apim-name>.azure-api.net
    export ORCHESTRATOR_CLIENT_ID=<orchestrator-entra-app-client-id>
    python test_orchestrator_apim.py

    # Optional overrides:
    export FARMER_ID=farmer-001
    export TEST_MESSAGE="What is the weather forecast for my rice crops?"
"""
from __future__ import annotations

import os
import sys

import httpx
from azure.identity import DefaultAzureCredential

# ── Configuration ────────────────────────────────────────────────────

APIM_GATEWAY_URL = os.environ.get("APIM_GATEWAY_URL", "").rstrip("/")
ORCHESTRATOR_CLIENT_ID = os.environ.get("ORCHESTRATOR_CLIENT_ID", "")
FARMER_ID = os.environ.get("FARMER_ID", "farmer-001")
TEST_MESSAGE = os.environ.get(
    "TEST_MESSAGE",
    "What is the weather forecast for my rice crops this week?",
)


def _get_token(client_id: str) -> str:
    """Acquire an Entra ID token for the orchestrator app registration."""
    credential = DefaultAzureCredential()
    # Scope: the orchestrator app's Application ID URI or client ID
    scope = f"api://{client_id}/.default"
    token = credential.get_token(scope)
    return token.token


def main() -> None:
    if not APIM_GATEWAY_URL:
        print("ERROR: Set APIM_GATEWAY_URL environment variable")
        print("  e.g. export APIM_GATEWAY_URL=https://zd-apim-avis-dev-sea.azure-api.net")
        sys.exit(1)

    if not ORCHESTRATOR_CLIENT_ID:
        print("ERROR: Set ORCHESTRATOR_CLIENT_ID environment variable")
        print("  e.g. export ORCHESTRATOR_CLIENT_ID=<entra-app-client-id>")
        sys.exit(1)

    url = f"{APIM_GATEWAY_URL}/orchestrator/api/v1/conversation"

    print(f"Acquiring Entra ID token for client: {ORCHESTRATOR_CLIENT_ID}")
    token = _get_token(ORCHESTRATOR_CLIENT_ID)
    print(f"Token acquired (length={len(token)})")

    payload = {
        "farmerId": FARMER_ID,
        "message": TEST_MESSAGE,
    }

    print(f"\nPOST {url}")
    print(f"  farmerId: {FARMER_ID}")
    print(f"  message:  {TEST_MESSAGE}")
    print()

    with httpx.Client(timeout=60.0) as client:
        response = client.post(
            url,
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )

    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"Correlation ID: {data.get('correlationId', 'N/A')}")
        print(f"Session ID:     {data.get('sessionId', 'N/A')}")
        print(f"Processing:     {data.get('metadata', {}).get('processingTimeMs', 'N/A')}ms")
        print(f"\nResponse:\n{data.get('message', '')}")
    else:
        print(f"Error body:\n{response.text}")
        sys.exit(1)

    # ── Validate response structure ──────────────────────────────────
    print("\n--- Validation ---")
    data = response.json()
    required_fields = ["correlationId", "sessionId", "farmerId", "message", "metadata"]
    missing = [f for f in required_fields if f not in data]
    if missing:
        print(f"FAIL: Missing fields: {missing}")
        sys.exit(1)
    if data["farmerId"] != FARMER_ID:
        print(f"FAIL: farmerId mismatch: expected={FARMER_ID}, got={data['farmerId']}")
        sys.exit(1)
    print("PASS: All required fields present and farmerId matches")

    # ── Test health endpoint ─────────────────────────────────────────
    health_url = f"{APIM_GATEWAY_URL}/orchestrator/healthz"
    print(f"\nGET {health_url}")
    with httpx.Client(timeout=10.0) as client:
        health_resp = client.get(
            health_url,
            headers={"Authorization": f"Bearer {token}"},
        )
    print(f"Health status: {health_resp.status_code}")
    if health_resp.status_code == 200:
        print("PASS: Health check OK")
    else:
        print(f"WARN: Health check returned {health_resp.status_code}")


if __name__ == "__main__":
    main()
