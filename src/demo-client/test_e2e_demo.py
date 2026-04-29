"""E2E demo test: Farmer → Orchestrator → Climate/Market via A2A.

Tests the full multi-agent flow after the best-practices refactor:
- MetadataA2AAgent (structured context via A2A metadata, not text headers)
- LoggingA2AExecutor (extracts metadata, sets ContextVar, logs correlation_id)
- LoggingMiddleware (per-agent logging with custom_dimensions)
- HandoffBuilder workflow (market agent)

Prerequisites:
    # Terminal 1 (climate):
    cd src/climate
    Get-Content .env | Where-Object { $_ -match '^\w' } | ForEach-Object {
        $k, $v = $_ -split '=', 2
        [System.Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
    }
    uvicorn climate_agent.app:app --host 0.0.0.0 --port 8000

    # Terminal 2 (market):
    cd src/market
    Get-Content .env | Where-Object { $_ -match '^\w' } | ForEach-Object {
        $k, $v = $_ -split '=', 2
        [System.Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
    }
    uvicorn market_agent.app:app --host 0.0.0.0 --port 8001

    # Terminal 3 (orchestrator):
    cd src/orchestrator
    Get-Content .env | Where-Object { $_ -match '^\w' } | ForEach-Object {
        $k, $v = $_ -split '=', 2
        [System.Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
    }
    uvicorn orchestrator_agent.app:app --host 0.0.0.0 --port 8002

    # Then run:
    python src/demo-client/test_e2e_demo.py

Usage:
    python src/demo-client/test_e2e_demo.py [--url http://localhost:8002] [--auto]
"""
from __future__ import annotations

import argparse
import sys
import time

import requests

BASE_URL = "http://localhost:8002"
FARMER_ID = "farmer-001-minh"

# Focused E2E scenario: one climate turn, one market turn, one agronomic turn
SCENARIOS = [
    # {
    #     "name": "Climate Risk",
    #     "turns": [
    #         {
    #             "title": "Climate: heat stress query (Vietnamese)",
    #             "message": (
    #                 "Thoi tiet nong qua, lua IR 50404 cua toi dang giai doan chin sap. "
    #                 "Co anh huong gi khong?"
    #             ),
    #         },
    #     ],
    #     "expect_keywords": ["temperature", "heat", "nhiet", "nong", "risk", "alert", "severity"],
    # },
    {
        "name": "Market Matching (multi-turn criteria + consent)",
        "turns": [
            {
                "title": "Market: start selling",
                "message": "I want to sell my IR 50404 rice, about 3.6 tonnes from my harvest.",
            },
            {
                "title": "Market: criteria turn 1 (price + speed)",
                "message": "Price is very important to me, I'd say high. Speed is medium.",
            },
            {
                "title": "Market: criteria turn 2 (distance + relationship + cost)",
                "message": (
                    "Distance is high — I want someone nearby. "
                    "Relationship is low. Cost is medium."
                ),
            },
            {
                "title": "Market: confirm criteria and find buyers",
                "message": "Yes, those weights look correct. Please find me buyers.",
            },
            {
                "title": "Market: accept first buyer",
                "message": "The first buyer looks good. I'd like to proceed with them.",
            },
            {
                "title": "Market: consent to share info",
                "message": "Yes, I agree to share my name and harvest details with this buyer.",
            },
        ],
        "expect_keywords": ["phone", "contact", "name", "disclosed", "consent", "granted"],
    },
    {
        "name": "Agronomic Knowledge",
        "turns": [
            {
                "title": "Agronomic: pest management",
                "message": "How do I control stem borers in my rice field?",
            },
        ],
        "expect_keywords": ["pest", "borer", "control", "insect", "spray", "manage"],
    },
]


def send(base_url: str, session_id: str | None, message: str) -> dict:
    """Send one turn to POST /api/v1/conversation."""
    payload = {"farmerId": FARMER_ID, "message": message}
    if session_id:
        payload["sessionId"] = session_id
    resp = requests.post(
        f"{base_url}/api/v1/conversation", json=payload, timeout=180,
    )
    resp.raise_for_status()
    return resp.json()


def safe_print(text: str, width: int = 72) -> None:
    """Print with fallback for Windows consoles that can't handle Unicode."""
    import sys
    for line in text.split("\n"):
        while len(line) > width:
            cut = line.rfind(" ", 0, width)
            if cut == -1:
                cut = width
            try:
                print(f"  {line[:cut]}")
            except UnicodeEncodeError:
                print(f"  {line[:cut].encode(sys.stdout.encoding or 'utf-8', 'replace').decode()}")
            line = line[cut:].lstrip()
        try:
            print(f"  {line}")
        except UnicodeEncodeError:
            print(f"  {line.encode(sys.stdout.encoding or 'utf-8', 'replace').decode()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="E2E demo test")
    parser.add_argument("--url", default=BASE_URL)
    parser.add_argument("--auto", action="store_true")
    args = parser.parse_args()
    base_url = args.url.rstrip("/")

    # Health check
    print(f"\nChecking {base_url} ...")
    try:
        r = requests.get(f"{base_url}/healthz", timeout=5)
        r.raise_for_status()
        print("  Orchestrator: OK")
    except Exception as e:
        print(f"  Orchestrator FAILED: {e}")
        print("  Start all 3 agents first (see docstring).")
        sys.exit(1)

    total_turns = sum(len(s["turns"]) for s in SCENARIOS)
    print(f"\n{'=' * 72}")
    print(f"  E2E Demo Test — {len(SCENARIOS)} scenarios, {total_turns} turns")
    print(f"  Farmer: {FARMER_ID}")
    print(f"{'=' * 72}")

    passed = 0
    failed = 0

    for scenario in SCENARIOS:
        print(f"\n{'─' * 72}")
        print(f"  SCENARIO: {scenario['name']}")
        print(f"{'─' * 72}")

        session_id = None  # New session per scenario

        for turn in scenario["turns"]:
            print(f"\n  [{turn['title']}]")
            print(f"  Farmer: {turn['message'][:80]}...")

            if not args.auto:
                choice = input("  > Enter=continue, s=skip, q=quit: ").strip().lower()
                if choice == "q":
                    print("\n  Aborted.")
                    sys.exit(0)
                if choice == "s":
                    break

            start = time.perf_counter()
            try:
                data = send(base_url, session_id, turn["message"])
            except requests.HTTPError as e:
                print(f"  ERROR: {e}")
                if e.response:
                    print(f"  Response: {e.response.text[:300]}")
                failed += 1
                continue
            except requests.RequestException as e:
                print(f"  ERROR: {e}")
                failed += 1
                continue
            elapsed = time.perf_counter() - start

            session_id = data.get("sessionId")
            correlation_id = data.get("correlationId", "?")
            message = data.get("message", "")

            print(f"  Session: {session_id}")
            print(f"  Correlation: {correlation_id}")
            print(f"  Time: {elapsed:.1f}s")
            print("  Response:")
            safe_print(message[:500] if message else "(empty)")

        # Check keywords in the last response
        if message:
            msg_lower = message.lower()
            hits = [kw for kw in scenario["expect_keywords"] if kw in msg_lower]
            if hits:
                print(f"\n  PASS: found keywords: {hits}")
                print("  Received message:")
                safe_print(message[:600])
                passed += 1
            else:
                print(f"\n  WARN: none of {scenario['expect_keywords']} found in response")
                print("  Received message:")
                safe_print(message[:600])
                failed += 1
        else:
            print("\n  FAIL: empty response")
            failed += 1

    print(f"\n{'=' * 72}")
    print(f"  Results: {passed} passed, {failed} failed out of {len(SCENARIOS)} scenarios")
    print(f"{'=' * 72}")

    # Remind to check agent logs
    print("""
  CHECK AGENT LOGS for:
    [ORCHESTRATOR] Farmer context set: {...correlation_id...}
    [ORCHESTRATOR] -> A2A metadata injected: farmer=... corr=...
    [CLIMATE-A2A]  <- RECEIVE farmer=... (via metadata)
    [MARKET-A2A]   <- RECEIVE farmer=... (via metadata)
    [CLIMATE] -> Climate Risk Alert Agent  input=...
    [MARKET]  -> criteria_agent  input=...
""")


if __name__ == "__main__":
    main()
