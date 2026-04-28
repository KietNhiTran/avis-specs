# A2A Protocol Orchestration Over Built-in Agent Framework Orchestration Patterns

**Date:** 2026-04-28
**Status:** Accepted

## Context

AVIS requires a central orchestrator to classify farmer intents and route them to specialist agents (Climate Risk, Market Intelligence, Agronomic Knowledge). The Microsoft Agent Framework (`agent-framework` 1.2.0) provides **two distinct approaches** for multi-agent coordination:

### Approach 1: A2A (Agent-to-Agent) Protocol
Agents run as **independent services** communicating via the A2A standard HTTP/JSON-RPC protocol. An orchestrator agent exposes specialist agents as LLM-callable tools via `A2AAgent.as_tool()`. Each agent has its own process, LLM client, tools, and deployment lifecycle.

### Approach 2: Built-in Orchestration Patterns (`agent-framework-orchestrations`)
Agents run **in-process** within a single orchestration runtime. The framework provides 5 patterns:

| Pattern | How it works | Best for |
|---------|-------------|----------|
| **Sequential** (`SequentialBuilder`) | Agents execute one after another, each receiving the accumulated conversation history. Output of agent N feeds into agent N+1. | Pipelines: classify → enrich → respond |
| **Concurrent** (`ConcurrentBuilder`) | All agents execute in parallel on the same input, then an aggregator combines results. | Fan-out: ask climate + market + agronomic simultaneously |
| **Handoff** (`HandoffBuilder`) | Agents hand off control to each other using `.add_handoff()`. Decentralised routing — each agent decides who should handle the next turn. | Customer service: triage → specialist → supervisor |
| **GroupChat** (`GroupChatBuilder`) | A central orchestrator selects which agent speaks next each turn, based on conversation state. Star topology. | Collaborative analysis: analyst + critic + summariser |
| **Magentic One** (`MagenticBuilder`) | An LLM-powered manager creates plans, assigns tasks to agents, tracks progress, and replans dynamically. Supports human-in-the-loop plan review. | Complex multi-step tasks: research → code → test → review |

## Options Considered

| Option | Description | Pattern |
|--------|-------------|---------|
| **A — A2A Protocol (chosen)** | Orchestrator agent uses `A2AAgent.as_tool()` to call specialist agents over HTTP. Each agent is a separate service. | Inter-service, LLM-routed |
| **B — Handoff** | Orchestrator + specialists run in one process. Orchestrator hands off to climate/market/agronomic based on intent. | In-process, decentralised |
| **C — GroupChat** | A selection function picks climate/market/agronomic agent per turn. All agents share conversation context. | In-process, centralised |
| **D — Sequential** | Classify intent → route to specialist → synthesise response. Fixed 3-step pipeline. | In-process, deterministic |
| **E — Magentic One** | LLM manager plans which agents to involve, executes, tracks progress. | In-process, plan-based |
| **F — Concurrent** | Fan out farmer's message to all 3 agents, aggregate best answer. | In-process, parallel |

## Decision

**Option A — A2A Protocol with LLM-routed orchestration.**

## Rationale

### Why A2A over the built-in orchestration patterns

| Factor | A2A (chosen) | Built-in Orchestrations |
|--------|-------------|------------------------|
| **Deployment independence** | Each agent is a separate Container App — scales, deploys, and fails independently | All agents must be in one process; can't scale climate separately during monsoon season |
| **Language/framework freedom** | Agents only need to speak A2A HTTP/JSON-RPC — could be Python, C#, or a 3rd-party service | All agents must be Python `Agent` instances in the same runtime |
| **Team autonomy** | Different team members own different repos/services | All agents in one codebase, one deployment unit |
| **Resource isolation** | Climate agent gets its own memory, CPU, Cosmos connection pool | Shared process — one agent's memory leak or crash affects all |
| **External interop** | A2A is an open protocol — future agents from partners or other orgs can plug in | Framework-specific; external agents cannot participate |

### Why each built-in pattern was rejected

**Handoff (Option B):**
- Handoff requires all agents to be `Agent` instances in one process — no independent deployment.
- Handoff is **decentralised** — each agent decides who to hand off to. This means each specialist agent would need to know about the others, violating separation of concerns.
- Works well for customer service escalation chains, not for intent-based routing.

**GroupChat (Option C):**
- GroupChat is designed for **collaborative dialogue** where agents discuss and build on each other's responses (analyst + critic pattern).
- AVIS needs **1:1 routing** — only one specialist should respond per turn, not a discussion.
- The selection function would effectively reimplement our LLM tool selection but with more overhead.

**Sequential (Option D):**
- Works for fixed pipelines (classify → enrich → respond) but AVIS conversations are not pipelines.
- A farmer's climate follow-up doesn't need to pass through a market agent — it should go directly to climate.
- Would waste LLM tokens running messages through agents that don't need to see them.

**Magentic One (Option E):**
- Designed for complex multi-step tasks requiring planning and replanning (research agent → code agent → test agent).
- AVIS conversations are simple request-response per turn, not multi-step plans.
- The planning overhead (create plan → review → execute → track progress → replan) adds latency without value for "what's the weather risk?" → answer.
- Would be compelling if AVIS had autonomous workflows (e.g., "monitor all farms and alert proactively") — but that's a future feature.

**Concurrent (Option F):**
- Sending every farmer message to all 3 agents wastes LLM tokens and increases latency.
- Only one agent is relevant per turn — the farmer asks about weather OR market, rarely both.
- Would increase Cosmos DB and AI Foundry costs 3x for no benefit.

### When built-in patterns would be better

| Scenario | Better pattern |
|----------|---------------|
| All agents in a monorepo, single deployment | **Handoff** — simpler wiring, no HTTP overhead |
| Agents need to collaborate on one answer | **GroupChat** — analyst + critic + summariser |
| Fixed processing pipeline | **Sequential** — classify → enrich → respond |
| Complex autonomous tasks | **Magentic One** — plan + execute + replan |
| Need all agents' perspectives simultaneously | **Concurrent** — fan-out + aggregate |
| AVIS evolves to have 10+ agents from different teams/orgs | **A2A** — already chosen, scales naturally |

### The A2A + LLM tool selection hybrid

Our approach is effectively a **hybrid**: we use the Agent Framework's `Agent` class with LLM tool selection (the orchestrator's `agent.run()` uses GPT-4.1 to pick which tool to call), but the tools themselves are A2A HTTP calls rather than in-process function calls. This gives us:

- **LLM intelligence** for intent classification (same as Handoff or GroupChat would use)
- **HTTP isolation** for deployment independence (same as microservices)
- **Session propagation** via `propagate_session=True` (framework handles context passing)

## Trade-offs

| Gain | Loss |
|------|------|
| Independent scaling, deployment, and failure isolation | ~50-100ms HTTP overhead per A2A call vs in-process |
| Open protocol — future external agent interop | Must manage 3 separate services (Container Apps, health probes, etc.) |
| Team autonomy — agents can evolve independently | Debugging spans 3 terminals instead of 1 |
| Each agent has focused system prompt and tools | Conversation context must be explicitly propagated (not shared memory) |
| LLM handles fuzzy multilingual intent naturally | LLM routing adds ~3-5s per turn |

## Mitigations

| Risk | Mitigation |
|------|-----------|
| HTTP overhead | Agents co-locate in same Azure Container Apps environment — latency <10ms between containers |
| Multi-service debugging | Added consistent `[AGENT-A2A] ← RECEIVE / → REPLY` logging across all agents |
| Intent misrouting | POC tool selection test validates 96.7% accuracy (60 test cases); system prompt tuned |
| Context loss across A2A boundary | `propagate_session=True` + `CosmosHistoryProvider` on all agents |
| Farmer context missing | Orchestrator enriches messages with `[Farmer Context]` block before forwarding |

## Impact

- **Architecture:** 3 independent services communicating via A2A protocol
- **Deployment:** Each agent is a separate Azure Container App
- **Code:** `A2AAgent.as_tool()` in orchestrator; `A2AStarletteApplication` mounted at `/a2a` in each agent
- **Testing:** Intent routing accuracy validated via `poc_tool_selection.py`
- **Package:** Uses `agent-framework-a2a` (1.0.0b260424) — not `agent-framework-orchestrations`
