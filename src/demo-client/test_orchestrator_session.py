"""Interactive multi-turn test script for the AVIS Orchestrator Agent.

Walks through all three intent routes plus full market matching flow:
  1-2.   Climate intent — weather risk + follow-up (same session)
  3-10.  Market intent — full matching flow: start → 5 criteria →
         confirm → buyer selection + consent (same session, 8 turns)
  11-12. Agronomic intent — pest management + follow-up (same session)
  13.    Direct chat — greeting (no tool call)

Usage:
    # Start all three agents first:
    #   Terminal 1: cd src/climate && uvicorn climate_agent.app:app --port 8000
    #   Terminal 2: cd src/market  && uvicorn market_agent.app:app --port 8001
    #   Terminal 3: cd src/orchestrator && uvicorn orchestrator_agent.app:app --port 8002

    # Then run this script
    python src/demo-client/test_orchestrator_session.py

    # Or with a custom URL
    python src/demo-client/test_orchestrator_session.py --url http://localhost:8002
"""
from __future__ import annotations

import argparse
import sys
import time

import requests

# ── Configuration ────────────────────────────────────────────────────

DEFAULT_BASE_URL = "http://localhost:8002"
FARMER_ID = "farmer-001-minh"

# Each turn group is a list of messages to send in sequence.
# "new_session" = True means start a fresh session (don't pass sessionId).
TURNS: list[dict] = [
    # --- Climate intent (multi-turn) ---
    {
        "title": "1. Climate intent — weather risk",
        "message": "Thời tiết tuần này có ảnh hưởng gì đến lúa của tôi không?",
        "new_session": True,
        "expect_domain": "climate",
    },
    {
        "title": "2. Climate follow-up — same session",
        "message": "Vậy tôi nên làm gì để bảo vệ cây trồng?",
        "new_session": False,
        "expect_domain": "climate",
    },
    # --- Market intent (full matching flow → consent) ---
    {
        "title": "3. Market — start session",
        "message": "I want to sell about 3.6 tonnes of IR 50404 rice from my winter-spring harvest.",
        "new_session": True,
        "expect_domain": "market",
    },
    {
        "title": "4. Market — criterion: price",
        "message": "Price is very important to me. High.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "5. Market — criterion: speed",
        "message": "Speed is medium. I can wait a few days.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "6. Market — criterion: distance",
        "message": "Distance is high. I prefer someone nearby, I don't have a truck.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "7. Market — criterion: relationship",
        "message": "Relationship is low. I'm open to new buyers.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "8. Market — criterion: cost",
        "message": "Cost is medium.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "9. Market — confirm and run matching",
        "message": "Yes, those weights look correct. Please find me the best buyers.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "10. Market — select buyer and grant consent",
        "message": (
            "I'd like to go with the first buyer. "
            "Yes, you can share my name, quantity, and variety with them."
        ),
        "new_session": False,
        "expect_domain": "market",
    },
    # --- Agronomic intent (multi-turn) ---
    {
        "title": "11. Agronomic intent — pest management",
        "message": "How do I control stem borers in my field?",
        "new_session": True,
        "expect_domain": "agronomic",
    },
    {
        "title": "12. Agronomic follow-up — soil health",
        "message": "What about improving soil health after harvest?",
        "new_session": False,
        "expect_domain": "agronomic",
    },
    # --- Direct chat (no tool call expected) ---
    {
        "title": "13. Direct chat — greeting",
        "message": "Xin chào! Cảm ơn bạn đã giúp đỡ.",
        "new_session": True,
        "expect_domain": "direct",
    },
]

OPTIONAL_TURNS: list[dict] = [
    {
        "title": "14. (Optional) Mixed — ambiguous query",
        "message": "My crops are not growing well and I'm losing money. What should I do?",
        "new_session": True,
        "expect_domain": "any",
    },
    {
        "title": "15. (Optional) English climate query",
        "message": "Is there a flood risk in my area this week?",
        "new_session": True,
        "expect_domain": "climate",
    },
    {
        "title": "16. (Optional) Vietnamese market query",
        "message": "Giá lúa hôm nay bao nhiêu? Tôi muốn bán.",
        "new_session": True,
        "expect_domain": "market",
    },
]


# ── Helpers ──────────────────────────────────────────────────────────

def send_turn(
    base_url: str,
    session_id: str | None,
    message: str,
) -> dict:
    """Send a single turn to POST /api/v1/conversation."""
    payload = {
        "farmerId": FARMER_ID,
        "message": message,
    }
    if session_id:
        payload["sessionId"] = session_id

    resp = requests.post(
        f"{base_url}/api/v1/conversation",
        json=payload,
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def check_health(base_url: str) -> dict:
    """Check both healthz and readyz endpoints."""
    results = {}
    for endpoint in ("healthz", "readyz"):
        try:
            resp = requests.get(f"{base_url}/{endpoint}", timeout=10)
            results[endpoint] = {"status": resp.status_code, "ok": resp.ok}
        except requests.RequestException as exc:
            results[endpoint] = {"status": 0, "ok": False, "error": str(exc)}
    return results


def check_agents(base_url: str) -> list:
    """Fetch the agent registry listing."""
    try:
        resp = requests.get(f"{base_url}/api/v1/agents", timeout=10)
        resp.raise_for_status()
        return resp.json().get("agents", [])
    except requests.RequestException:
        return []


def print_separator(title: str) -> None:
    width = 72
    print()
    print("=" * width)
    print(f"  {title}")
    print("=" * width)


def print_response(data: dict, expect_domain: str) -> None:
    """Pretty-print the orchestrator response."""
    print(f"\n  Session ID : {data.get('sessionId', '—')}")
    print(f"  Farmer ID  : {data.get('farmerId', '—')}")
    print(f"  Expected   : {expect_domain}")

    message = data.get("message", "")
    if message:
        print("\n  Agent says:\n")
        for line in message.split("\n"):
            while len(line) > 68:
                split_at = line.rfind(" ", 0, 68)
                if split_at == -1:
                    split_at = 68
                print(f"    {line[:split_at]}")
                line = line[split_at:].lstrip()
            print(f"    {line}")

    meta = data.get("metadata") or {}
    if meta:
        print(f"\n  Processing time: {meta.get('processingTimeMs', '?')}ms")

    print()


def wait_for_user() -> str:
    """Pause and wait for user input."""
    try:
        choice = input("  ▶ Press Enter to continue, 's' to skip rest, 'q' to quit: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        choice = "q"
    return choice


# ── Main ─────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Orchestrator Agent multi-turn test")
    parser.add_argument("--url", default=DEFAULT_BASE_URL, help="Base URL of the orchestrator agent")
    parser.add_argument("--auto", action="store_true", help="Run all turns without pausing")
    parser.add_argument("--include-optional", action="store_true", help="Include optional turns")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")

    # ── Pre-flight checks ────────────────────────────────────────────
    print(f"\nConnecting to {base_url} ...")
    health = check_health(base_url)

    for endpoint, result in health.items():
        if result["ok"]:
            print(f"  ✓ /{endpoint} — {result['status']}")
        else:
            print(f"  ✗ /{endpoint} — {result.get('error', result['status'])}")

    if not health.get("healthz", {}).get("ok"):
        print(f"\n  ✗ Orchestrator is not reachable at {base_url}")
        print("    Make sure all agents are running:")
        print("      climate  → port 8000")
        print("      market   → port 8001")
        print("      orchestrator → port 8002")
        sys.exit(1)

    # Agent registry
    agents = check_agents(base_url)
    if agents:
        print(f"\n  Registered agents ({len(agents)}):")
        for a in agents:
            name = a.get("name", a.get("agentId", "?"))
            status = a.get("status", "?")
            protocol = a.get("protocol", "?")
            print(f"    • {name} [{status}] ({protocol})")
    else:
        print("\n  ⚠ No agents in registry (Cosmos may not be connected — OK for local)")

    # ── Run turns ────────────────────────────────────────────────────
    turns = list(TURNS)
    if args.include_optional:
        turns.extend(OPTIONAL_TURNS)

    session_id: str | None = None
    completed = 0
    failed = 0
    timings: list[float] = []

    print_separator("Orchestrator Agent — Intent Routing Test")
    print(f"  Farmer : {FARMER_ID}")
    print(f"  Turns  : {len(turns)}")
    print(f"  Routes : climate → :8000/a2a, market → :8001/a2a, agronomic → local RAG")

    for turn in turns:
        # Start a new session if flagged
        if turn.get("new_session"):
            session_id = None

        print_separator(turn["title"])
        print(f"\n  Farmer says: \"{turn['message']}\"")
        if session_id:
            print(f"  (continuing session {session_id[:12]}...)")
        else:
            print("  (new session)")
        print()

        if not args.auto:
            choice = wait_for_user()
            if choice == "q":
                print("\n  Aborted by user.\n")
                break
            if choice == "s":
                print("\n  Skipping remaining turns.\n")
                break

        start = time.perf_counter()

        try:
            data = send_turn(base_url, session_id, turn["message"])
        except requests.HTTPError as exc:
            print(f"\n  ✗ HTTP Error: {exc}")
            body = exc.response.text[:500] if exc.response else "—"
            print(f"    Response: {body}")
            failed += 1
            continue
        except requests.RequestException as exc:
            print(f"\n  ✗ Request failed: {exc}")
            failed += 1
            continue

        elapsed = time.perf_counter() - start
        timings.append(elapsed)

        # Track session
        resp_session = data.get("sessionId")
        if not session_id:
            session_id = resp_session
        elif session_id != resp_session:
            print(f"  ⚠ Session ID mismatch: expected {session_id[:12]}..., got {resp_session[:12]}...")

        message = data.get("message", "")
        if message:
            print(f"  ✓ Response received ({elapsed:.1f}s, {len(message)} chars)")
            print_response(data, turn.get("expect_domain", "?"))
            completed += 1
        else:
            print(f"  ⚠ Empty response ({elapsed:.1f}s)")
            failed += 1

    # ── Summary ──────────────────────────────────────────────────────
    print_separator("Test Summary")
    total = completed + failed
    print(f"  Completed : {completed}/{total}")
    print(f"  Failed    : {failed}/{total}")
    if timings:
        avg_ms = int(sum(timings) / len(timings) * 1000)
        max_ms = int(max(timings) * 1000)
        min_ms = int(min(timings) * 1000)
        print(f"  Avg time  : {avg_ms}ms")
        print(f"  Min/Max   : {min_ms}ms / {max_ms}ms")
    print(f"  Last session: {session_id}")
    if failed == 0 and completed > 0:
        print("\n  ✓ All turns passed!\n")
    elif failed > 0:
        print(f"\n  ✗ {failed} turn(s) failed.\n")
        sys.exit(1)
    print()


if __name__ == "__main__":
    main()
