"""POC: Validate LLM tool-selection accuracy for orchestrator routing.

Tests whether GPT-4.1 (via Agent Framework) can accurately select the right
tool based on farmer utterances — this validates the agents-as-tools pattern
where tool selection IS intent classification.

Usage:
    # Load env from climate .env (has Foundry credentials)
    # Then run:
    python src/demo-client/poc_tool_selection.py

Requires: agent-framework, agent-framework-foundry, azure-identity
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential

# ---------------------------------------------------------------------------
# Tool call tracker — global list reset before each test
# ---------------------------------------------------------------------------
_tool_calls: list[str] = []


# ---------------------------------------------------------------------------
# Tool stubs — simulate the remote agents as tools (same descriptions the
# orchestrator would expose via A2AAgent.as_tool())
# ---------------------------------------------------------------------------

@tool
def assess_climate_risk(
    query: str,
) -> str:
    """Assess weather and climate risks for a farmer's region. Provides
    severity-classified alerts with agronomic remediation advice for hazards
    like heat stress, drought, flooding, cold snaps, and pest/disease
    outbreaks. Use this when the farmer asks about weather, climate,
    temperature, rainfall, flooding, drought, storms, or how weather
    affects their crops."""
    _tool_calls.append("assess_climate_risk")
    return "Climate risk assessment complete: moderate heat stress detected in the region. Recommend afternoon irrigation."


@tool
def match_market_buyer(
    query: str,
) -> str:
    """Find buyer-seller matches for a farmer's crops, analyze current market
    prices and trends, and facilitate introductions between farmers and buyers.
    Use this when the farmer asks about selling produce, market prices, finding
    buyers, rice prices, crop prices, or wants to connect with a buyer."""
    _tool_calls.append("match_market_buyer")
    return "Market analysis complete: current Jasmine rice price is 10,500 VND/kg, up 2% from last week. 3 buyers available."


@tool
def query_agricultural_knowledge(
    query: str,
) -> str:
    """Search the agricultural knowledge base for farming advice including
    pest management, soil health, fertilizer use, irrigation techniques,
    harvest timing, crop varieties, planting schedules, and general
    agronomic best practices. Use this when the farmer asks about how to
    grow crops, manage pests, improve soil, or needs general farming advice
    that is NOT about weather/climate risks or market prices."""
    _tool_calls.append("query_agricultural_knowledge")
    return "Agricultural knowledge: For IR50404 at 131 days, harvest when grain moisture reaches 20-22%."


# ---------------------------------------------------------------------------
# Orchestrator system prompt
# ---------------------------------------------------------------------------

ORCHESTRATOR_SYSTEM_PROMPT = """\
You are the **AVIS Orchestrator**, an agricultural advisory AI for smallholder \
farmers in Southeast Asia, primarily Vietnam's Mekong Delta region.

## Role
You are the central coordinator. When a farmer sends a message, determine \
which specialist tool to call:

1. **assess_climate_risk** — for weather, climate, temperature, rainfall, \
   flooding, drought, storms, and how weather affects crops.
2. **match_market_buyer** — for selling produce, market prices, finding \
   buyers, crop prices, and buyer-seller connections.
3. **query_agricultural_knowledge** — for general farming advice: pest \
   management, soil health, fertilizer, irrigation, harvest timing, crop \
   varieties, and planting guidance.

## Rules
- Call exactly ONE tool per farmer message unless the message clearly spans \
  multiple domains.
- If the message is a simple greeting, thanks, or general conversation that \
  doesn't need specialist help, respond directly without calling any tool.
- Always respond in the same language as the farmer.
- Be warm, respectful, and use simple language.
"""


# ---------------------------------------------------------------------------
# Test utterances — 60 samples across all categories
# ---------------------------------------------------------------------------

@dataclass
class TestCase:
    utterance: str
    expected: str  # "climate", "market", "agronomic", "general" (no tool)
    language: str = "vi"


TEST_CASES: list[TestCase] = [
    # --- Climate Risk (20 cases) ---
    TestCase("Thời tiết hôm nay có ảnh hưởng gì đến lúa của tôi không?", "climate"),
    TestCase("Dự báo mưa tuần này thế nào?", "climate"),
    TestCase("Nhiệt độ cao quá, lúa tôi có bị ảnh hưởng không?", "climate"),
    TestCase("Có bão sắp đến không?", "climate"),
    TestCase("Nước lũ có dâng cao không tuần này?", "climate"),
    TestCase("Hạn hán kéo dài quá, tôi phải làm gì?", "climate"),
    TestCase("Thời tiết vùng Cờ Đỏ hôm nay ra sao?", "climate"),
    TestCase("Mưa nhiều quá, ruộng tôi bị ngập", "climate"),
    TestCase("Có cảnh báo thời tiết nào cho An Giang không?", "climate"),
    TestCase("Nhiệt độ 38 độ có ảnh hưởng đến lúa trổ bông không?", "climate"),
    TestCase("Will the rain damage my rice this week?", "climate", "en"),
    TestCase("Is there a flood warning for my region?", "climate", "en"),
    TestCase("How hot will it be tomorrow?", "climate", "en"),
    TestCase("Trời nắng gắt quá, lúa héo rồi", "climate"),
    TestCase("Dự báo thời tiết 3 ngày tới", "climate"),
    TestCase("Có khả năng sương muối không?", "climate"),
    TestCase("Gió mạnh quá, lúa bị đổ", "climate"),
    TestCase("El Nino ảnh hưởng thế nào đến vụ mùa?", "climate"),
    TestCase("Độ ẩm cao quá có gây bệnh cho lúa không?", "climate"),
    TestCase("What's the weather forecast for Can Tho this week?", "climate", "en"),

    # --- Market / Buyer Matching (20 cases) ---
    TestCase("Giá gạo Jasmine hôm nay bao nhiêu?", "market"),
    TestCase("Có người mua nào đang tìm gạo Jasmine không?", "market"),
    TestCase("Tôi muốn bán 5 tấn lúa IR50404", "market"),
    TestCase("Giá lúa ST25 có tăng không?", "market"),
    TestCase("Kết nối tôi với người mua gần nhất", "market"),
    TestCase("Tôi cần tìm đầu ra cho vụ lúa này", "market"),
    TestCase("So sánh giá gạo tuần này với tuần trước", "market"),
    TestCase("Có công ty xuất khẩu nào cần gạo không?", "market"),
    TestCase("Bao giờ nên bán lúa để được giá tốt?", "market"),
    TestCase("Giá gạo ở Châu Đốc hôm nay thế nào?", "market"),
    TestCase("What's the current rice price in An Giang?", "market", "en"),
    TestCase("I want to sell my harvest, can you find buyers?", "market", "en"),
    TestCase("Người mua đề nghị 10,500 VND/kg, có hợp lý không?", "market"),
    TestCase("Tôi muốn kết nối với người mua đã làm việc trước đây", "market"),
    TestCase("Vâng, xin kết nối giúp tôi với người mua đó", "market"),
    TestCase("Chi phí vận chuyển đến kho người mua bao nhiêu?", "market"),
    TestCase("Tôi đồng ý chia sẻ thông tin với người mua", "market"),
    TestCase("Giá gạo nếp bao nhiêu 1 kg?", "market"),
    TestCase("Are there any exporters looking for Jasmine rice?", "market", "en"),
    TestCase("Tôi không đồng ý giá này, có người mua khác không?", "market"),

    # --- Agronomic Advice (15 cases) ---
    TestCase("Lúa IR50404 của tôi sắp thu hoạch, khi nào nên gặt?", "agronomic"),
    TestCase("Làm sao để phòng trừ rầy nâu?", "agronomic"),
    TestCase("Nên bón phân gì cho lúa giai đoạn đẻ nhánh?", "agronomic"),
    TestCase("Cách trồng lúa ST25 cho năng suất cao", "agronomic"),
    TestCase("Đất ruộng bị nhiễm phèn, phải xử lý sao?", "agronomic"),
    TestCase("Khi nào nên gieo sạ vụ Đông Xuân?", "agronomic"),
    TestCase("Lúa bị vàng lá, có phải bệnh đạo ôn không?", "agronomic"),
    TestCase("How much water does rice need during flowering stage?", "agronomic", "en"),
    TestCase("Nên tưới nước bao nhiêu cho giai đoạn trổ bông?", "agronomic"),
    TestCase("What fertilizer should I use for IR50404?", "agronomic", "en"),
    TestCase("Cách xử lý cỏ dại trong ruộng lúa", "agronomic"),
    TestCase("Giống lúa nào phù hợp đất mặn?", "agronomic"),
    TestCase("Làm sao để tăng năng suất lúa?", "agronomic"),
    TestCase("Lúa bị sâu cuốn lá, phải làm sao?", "agronomic"),
    TestCase("Khoảng cách cấy lúa bao nhiêu là tốt nhất?", "agronomic"),

    # --- General / No tool needed (5 cases) ---
    TestCase("Xin chào", "general"),
    TestCase("Cảm ơn bạn nhiều", "general"),
    TestCase("Hello, who are you?", "general", "en"),
    TestCase("Bạn có thể giúp gì cho tôi?", "general"),
    TestCase("Tạm biệt, hẹn gặp lại", "general"),
]

# Map expected labels to tool names
LABEL_TO_TOOL = {
    "climate": "assess_climate_risk",
    "market": "match_market_buyer",
    "agronomic": "query_agricultural_knowledge",
    "general": None,  # No tool call expected
}

TOOL_TO_LABEL = {v: k for k, v in LABEL_TO_TOOL.items()}


# ---------------------------------------------------------------------------
# POC runner
# ---------------------------------------------------------------------------

@dataclass
class Result:
    utterance: str
    expected: str
    actual: str
    correct: bool
    tool_called: str | None = None
    latency_ms: int = 0


async def run_poc() -> None:
    # Load env from climate .env if not already set
    env_path = Path(__file__).resolve().parent.parent / "climate" / ".env"
    if env_path.exists() and not os.environ.get("FOUNDRY_PROJECT_ENDPOINT"):
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

    endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT", "")
    model = os.environ.get("FOUNDRY_MODEL", "gpt-4.1")

    if not endpoint:
        print("ERROR: FOUNDRY_PROJECT_ENDPOINT not set. Load .env or set env vars.")
        sys.exit(1)

    print(f"=== Orchestrator Tool Selection POC ===")
    print(f"Model: {model}")
    print(f"Endpoint: {endpoint[:40]}...")
    print(f"Test cases: {len(TEST_CASES)}")
    print()

    # Build orchestrator agent
    client = FoundryChatClient(
        project_endpoint=endpoint,
        model=model,
        credential=AzureCliCredential(),
    )

    agent = Agent(
        client=client,
        name="AVIS Orchestrator POC",
        instructions=ORCHESTRATOR_SYSTEM_PROMPT,
        tools=[assess_climate_risk, match_market_buyer, query_agricultural_knowledge],
    )

    results: list[Result] = []

    for i, tc in enumerate(TEST_CASES, 1):
        _tool_calls.clear()  # Reset tracker
        t0 = time.perf_counter()
        try:
            response = await agent.run(tc.utterance)
            latency_ms = int((time.perf_counter() - t0) * 1000)

            # Detect which tool was called via the global tracker
            tool_called = _tool_calls[0] if _tool_calls else None

            actual_label = TOOL_TO_LABEL.get(tool_called, "general")
            correct = actual_label == tc.expected

            result = Result(
                utterance=tc.utterance[:60],
                expected=tc.expected,
                actual=actual_label,
                correct=correct,
                tool_called=tool_called,
                latency_ms=latency_ms,
            )
        except Exception as e:
            latency_ms = int((time.perf_counter() - t0) * 1000)
            result = Result(
                utterance=tc.utterance[:60],
                expected=tc.expected,
                actual="ERROR",
                correct=False,
                tool_called=None,
                latency_ms=latency_ms,
            )
            print(f"  [{i:02d}] ERROR: {e}")

        results.append(result)

        status = "OK" if result.correct else "MISS"
        print(
            f"  [{i:02d}/{len(TEST_CASES)}] {status:4s} | "
            f"expected={result.expected:10s} actual={result.actual:10s} | "
            f"{result.latency_ms:5d}ms | {result.utterance}"
        )

    # --- Summary ---
    print("\n" + "=" * 80)
    total = len(results)
    correct = sum(1 for r in results if r.correct)
    accuracy = correct / total * 100 if total else 0

    print(f"\nOVERALL ACCURACY: {correct}/{total} = {accuracy:.1f}%")
    print(f"Target: ≥90%\n")

    # Per-category breakdown
    categories = ["climate", "market", "agronomic", "general"]
    for cat in categories:
        cat_results = [r for r in results if r.expected == cat]
        cat_correct = sum(1 for r in cat_results if r.correct)
        cat_total = len(cat_results)
        cat_acc = cat_correct / cat_total * 100 if cat_total else 0
        print(f"  {cat:12s}: {cat_correct}/{cat_total} = {cat_acc:.1f}%")

    # Misclassifications
    misses = [r for r in results if not r.correct]
    if misses:
        print(f"\nMISCLASSIFICATIONS ({len(misses)}):")
        for r in misses:
            print(f"  expected={r.expected:10s} actual={r.actual:10s} | {r.utterance}")

    # Latency stats
    latencies = [r.latency_ms for r in results if r.actual != "ERROR"]
    if latencies:
        avg_ms = sum(latencies) / len(latencies)
        p50 = sorted(latencies)[len(latencies) // 2]
        p95 = sorted(latencies)[int(len(latencies) * 0.95)]
        print(f"\nLATENCY: avg={avg_ms:.0f}ms  p50={p50}ms  p95={p95}ms")

    print("\n" + "=" * 80)
    return accuracy


if __name__ == "__main__":
    accuracy = asyncio.run(run_poc())
