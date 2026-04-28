"""Interactive multi-turn test script for the AVIS Orchestrator Agent.

Walks through all three intent routes plus full market matching flow,
aligned to the Vietnam demo scenario (heat stress at dough stage):

  1-2.   Climate intent — heat-stress risk + irrigation follow-up
  3-4.   Climate intent — early harvest decision (same session)
  5-12.  Market intent — full matching flow: start → 5 criteria →
         confirm → buyer selection + consent (same session, 8 turns)
  13-14. Agronomic intent — pest management + follow-up (same session)
  15.    Direct chat — greeting (no tool call)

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
    # --- Climate intent (multi-turn, heat-stress scenario) ---
    {
        "title": "1. Climate — heat-stress risk query (Vietnamese)",
        "message": (
            "Thời tiết nóng quá, lúa IR 50404 của tôi đang giai đoạn chín sáp. "
            "Có ảnh hưởng gì không?"
        ),
        "new_session": True,
        "expect_domain": "climate",
    },
    {
        "title": "2. Climate — irrigation timing follow-up",
        "message": (
            "Tưới nước vào buổi chiều hay sáng sớm tốt hơn? "
            "Tôi sợ nước nóng làm hại thêm."
        ),
        "new_session": False,
        "expect_domain": "climate",
    },
    {
        "title": "3. Climate — early harvest decision",
        "message": "Lúa IR 50404 sắp thu hoạch rồi, nếu gặt sớm được không?",
        "new_session": False,
        "expect_domain": "climate",
    },
    {
        "title": "4. Climate — confirm action (crop protection)",
        "message": "Được rồi, tôi sẽ tưới chiều nay. Cảm ơn.",
        "new_session": False,
        "expect_domain": "climate",
    },
    # --- Market intent (full matching flow → consent) ---
    {
        "title": "5. Market — start session (post-harvest selling)",
        "message": (
            "Tôi quyết định gặt sớm lúa IR 50404, khoảng 3.6 tấn. "
            "Giá thương lái đang trả bao nhiêu? Có ai mua giá tốt hơn không?"
        ),
        "new_session": True,
        "expect_domain": "market",
    },
    {
        "title": "6. Market — criterion: price",
        "message": "Giá rất quan trọng. Cao.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "7. Market — criterion: speed",
        "message": "Tốc độ trung bình. Tôi chờ được vài ngày.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "8. Market — criterion: distance",
        "message": "Khoảng cách cao. Tôi thích người mua gần, không có xe tải.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "9. Market — criterion: relationship",
        "message": "Quan hệ thấp. Tôi sẵn sàng làm việc với người mua mới.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "10. Market — criterion: cost",
        "message": "Chi phí trung bình.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "11. Market — confirm and run matching",
        "message": "Đúng rồi, trọng số đó đúng. Tìm người mua tốt nhất cho tôi.",
        "new_session": False,
        "expect_domain": "market",
    },
    {
        "title": "12. Market — select buyer and grant consent",
        "message": (
            "Tôi chọn người mua đầu tiên. "
            "Đồng ý, chia sẻ tên, sản lượng, loại lúa của tôi với họ."
        ),
        "new_session": False,
        "expect_domain": "market",
    },
    # --- Agronomic intent (multi-turn) ---
    {
        "title": "13. Agronomic — pest management",
        "message": "Làm sao kiểm soát sâu đục thân trong ruộng?",
        "new_session": True,
        "expect_domain": "agronomic",
    },
    {
        "title": "14. Agronomic — soil health follow-up",
        "message": "Còn cải thiện sức khỏe đất sau thu hoạch thì sao?",
        "new_session": False,
        "expect_domain": "agronomic",
    },
    # --- Direct chat (no tool call expected) ---
    {
        "title": "15. Direct chat — greeting",
        "message": "Xin chào! Cảm ơn AVIS đã giúp đỡ.",
        "new_session": True,
        "expect_domain": "direct",
    },
]

OPTIONAL_TURNS: list[dict] = [
    {
        "title": "16. (Optional) Mixed — ambiguous query",
        "message": "Cây trồng của tôi không phát triển tốt và tôi đang thua lỗ. Phải làm sao?",
        "new_session": True,
        "expect_domain": "any",
    },
    {
        "title": "17. (Optional) English climate query",
        "message": "Is there a heat stress risk for my rice this week?",
        "new_session": True,
        "expect_domain": "climate",
    },
    {
        "title": "18. (Optional) English market query",
        "message": "What's the current price for IR 50404 rice? I want to sell.",
        "new_session": True,
        "expect_domain": "market",
    },
    {
        "title": "19. (Optional) Cross-domain pivot",
        "message": (
            "The heat damaged my rice so I'm harvesting early. "
            "Can you find me a buyer for 3 tonnes?"
        ),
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
    print("  Routes : climate → :8000/a2a, market → :8001/a2a, agronomic → local RAG")
    print("  Scenario: Heat stress at dough stage → early harvest → sell to buyer")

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
