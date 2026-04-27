"""Interactive multi-turn test script for the Market Intelligence Agent.

Walks through the full matching conversation:
  1. Start session — farmer wants to sell rice
  2. Answer 5 criteria questions (price, speed, distance, relationship, cost)
  3. Confirm weights
  4. Agent runs matching and returns ranked buyers
  5. Farmer selects a buyer → bi-directional consent flow
  6. (Optional) Skip buyer and try the next one

Usage:
    # Start the market agent first (port 8001)
    cd src/market
    uvicorn market_agent.app:app --host 0.0.0.0 --port 8001

    # Then run this script
    python src/demo-client/test_market_session.py

    # Or with a custom base URL
    python src/demo-client/test_market_session.py --url http://localhost:8001
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import requests

# ── Configuration ────────────────────────────────────────────────────

DEFAULT_BASE_URL = "http://localhost:8001"
FARMER_ID = "farmer-001-minh"
REGION_ID = "VN-CT-codo"

# Pre-scripted turns for the matching walkthrough
TURNS: list[dict[str, str]] = [
    {
        "title": "1. Start matching session",
        "message": "I want to sell my IR 50404 rice, about 3.6 tonnes from my winter-spring harvest.",
    },
    {
        "title": "2. Criterion: Price",
        "message": "Price is very important to me. High.",
    },
    {
        "title": "3. Criterion: Speed",
        "message": "Speed is medium. I can wait a few days.",
    },
    {
        "title": "4. Criterion: Distance",
        "message": "Distance is high. I prefer someone nearby, I don't have a truck.",
    },
    {
        "title": "5. Criterion: Relationship",
        "message": "Relationship is low. I'm open to new buyers.",
    },
    {
        "title": "6. Criterion: Cost",
        "message": "Cost is medium.",
    },
    {
        "title": "7. Confirm weights and run matching",
        "message": "Yes, those weights look correct. Please find me the best buyers.",
    },
    {
        "title": "8. Select buyer and grant consent",
        "message": (
            "I'd like to go with the first buyer, the mill. "
            "Yes, you can share my name, quantity, and rice variety with them."
        ),
    },
]

# Optional follow-up turns (skip buyer, ask about market)
OPTIONAL_TURNS: list[dict[str, str]] = [
    {
        "title": "9. (Optional) Skip buyer — try next",
        "message": "Actually, skip this buyer. Show me the next option.",
    },
    {
        "title": "10. (Optional) Ask market context",
        "message": "What is the current market price trend for IR 50404 in my region?",
    },
]


# ── Helpers ──────────────────────────────────────────────────────────

def send_turn(
    base_url: str,
    session_id: str | None,
    message: str,
) -> dict:
    """Send a single turn to POST /api/v1/match and return the response."""
    payload = {
        "farmerId": FARMER_ID,
        "regionId": REGION_ID,
        "message": message,
    }
    if session_id:
        payload["sessionId"] = session_id

    resp = requests.post(
        f"{base_url}/api/v1/match",
        json=payload,
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def print_separator(title: str) -> None:
    width = 72
    print()
    print("=" * width)
    print(f"  {title}")
    print("=" * width)


def print_response(data: dict) -> None:
    """Pretty-print the agent response."""
    print(f"\n  Session ID : {data.get('sessionId', '—')}")
    print(f"  Match ID   : {data.get('matchId', '—')}")
    print(f"  Consent    : {data.get('consentStatus', '—')}")

    message = data.get("message", "")
    if message:
        # Try to parse as JSON for readability
        try:
            parsed = json.loads(message)
            message = parsed.get("message", message) if isinstance(parsed, dict) else message
        except (json.JSONDecodeError, TypeError):
            pass
        print(f"\n  Agent says:\n")
        # Word-wrap at ~68 chars
        for line in message.split("\n"):
            while len(line) > 68:
                split_at = line.rfind(" ", 0, 68)
                if split_at == -1:
                    split_at = 68
                print(f"    {line[:split_at]}")
                line = line[split_at:].lstrip()
            print(f"    {line}")

    ranked = data.get("rankedBuyers") or []
    if ranked:
        print(f"\n  Ranked buyers ({len(ranked)}):")
        for i, b in enumerate(ranked, 1):
            score = b.get("compositeScore", 0)
            btype = b.get("buyerType", "?")
            bid = b.get("buyerId", "?")
            print(f"    #{i}  {bid} ({btype}) — score {score:.2f}")

    meta = data.get("metadata") or {}
    if meta:
        print(f"\n  Tokens: {meta.get('llmTokensUsed', '?')}  |  "
              f"Time: {meta.get('processingTimeMs', '?')}ms")

    print()


def wait_for_user() -> str:
    """Pause and wait for user to press Enter or type 'q' to quit."""
    try:
        choice = input("  ▶ Press Enter to continue, 's' to skip rest, 'q' to quit: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        choice = "q"
    return choice


# ── Main ─────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Market Agent multi-turn test")
    parser.add_argument("--url", default=DEFAULT_BASE_URL, help="Base URL of the market agent")
    parser.add_argument("--auto", action="store_true", help="Run all turns without pausing")
    parser.add_argument("--include-optional", action="store_true", help="Include optional follow-up turns")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")

    # Health check
    print(f"\nConnecting to {base_url} ...")
    try:
        health = requests.get(f"{base_url}/healthz", timeout=5)
        health.raise_for_status()
        print(f"  ✓ Agent is healthy\n")
    except requests.RequestException as exc:
        print(f"  ✗ Health check failed: {exc}")
        print(f"    Make sure the market agent is running on {base_url}")
        sys.exit(1)

    turns = list(TURNS)
    if args.include_optional:
        turns.extend(OPTIONAL_TURNS)

    session_id: str | None = None

    print_separator("Market Agent — Multi-Turn Matching Test")
    print(f"  Farmer : {FARMER_ID}")
    print(f"  Region : {REGION_ID}")
    print(f"  Turns  : {len(turns)}")

    for i, turn in enumerate(turns):
        print_separator(turn["title"])
        print(f"\n  Farmer says: \"{turn['message']}\"\n")

        if not args.auto:
            choice = wait_for_user()
            if choice == "q":
                print("\n  Aborted by user.\n")
                return
            if choice == "s":
                print("\n  Skipping remaining turns.\n")
                break

        start = time.perf_counter()

        try:
            data = send_turn(base_url, session_id, turn["message"])
        except requests.HTTPError as exc:
            print(f"\n  ✗ HTTP Error: {exc}")
            print(f"    Response: {exc.response.text[:500] if exc.response else '—'}")
            return
        except requests.RequestException as exc:
            print(f"\n  ✗ Request failed: {exc}")
            return

        elapsed = time.perf_counter() - start

        # Capture session ID from first response
        if not session_id:
            session_id = data.get("sessionId")

        print(f"  ✓ Response received ({elapsed:.1f}s)")
        print_response(data)

    print_separator("Test Complete")
    print(f"  Session ID: {session_id}")
    print(f"  All {len(turns)} turns completed successfully.\n")


if __name__ == "__main__":
    main()
