# Voice Relay Pattern Over Voice-Native Agents

**Date:** 2026-05-01
**Status:** Accepted
**Builds on:** [2026-04-10 — Voice Live Replaces Standalone Speech Service](2026-04-10-voice-live-replace-speech-service.md)
**Related:** [2026-04-28 — A2A Orchestration Over Built-in Patterns](2026-04-28-a2a-orchestration-over-workflow.md)

## Context

The AVIS demo client (`src/demo-client/demo_call.py`) currently connects to Azure AI Foundry Voice Live API for farmer authentication via conversational personal-info verification. After authentication succeeds, the farmer has a verified identity (`farmer_id`, `region_id`) but no path to the orchestrator agent — the Voice Live session ends at "how can I help you today?"

The orchestrator agent (`src/orchestrator/orchestrator_agent/app.py`) already exposes a REST API at `POST /api/v1/conversation` that accepts `{farmerId, message, sessionId}`, routes queries to specialist agents (climate, market) via A2A protocol, and maintains multi-turn conversation history via CosmosHistoryProvider.

The question is: **how should voice connect to the agent system?**

## Options Considered

| Option | Description | Pattern |
|--------|-------------|---------|
| **A — Voice Relay (chosen)** | Voice Live handles STT/TTS only; a `send_to_orchestrator` function tool in demo_call.py bridges transcribed text to orchestrator REST API; response text is spoken back | Voice Live = transport, Orchestrator = brain |
| **B — Voice-Native Agents** | Convert all agents (orchestrator, climate, market) to Voice Live sessions, each with their own WebSocket connection | Each agent is a voice endpoint |
| **C — Voice Live as Full Agent** | Keep all intelligence in Voice Live's system prompt and tools; call Cosmos DB, AI Search, weather APIs directly via function calling | Voice Live = monolithic agent |
| **D — Separate STT/TTS Pipeline** | Use standalone Whisper + Azure TTS, transcribe locally, POST text to orchestrator, synthesise response | Custom pipeline, no Voice Live post-auth |

## Decision

**Option A — Voice Relay with `send_to_orchestrator` function tool.**

After authentication succeeds, demo_call.py sends a `session.update` to Voice Live that swaps the system prompt to a relay prompt and replaces `verify_farmer` with `send_to_orchestrator`. Voice Live's LLM role becomes: transcribe farmer speech → call `send_to_orchestrator(message)` → speak the response. All domain intelligence stays in the orchestrator and specialist agents.

### Post-Auth Architecture

```
Farmer speaks → Mic → demo_call.py → WebSocket → Voice Live (STT + relay LLM)
                                                      ↓ function call
                                                send_to_orchestrator(message)
                                                      ↓
                                                demo_call.py handler
                                                      ↓ HTTP POST
                                          Orchestrator /api/v1/conversation
                                                      ↓ A2A routing
                                              Climate / Market / Agronomic RAG
                                                      ↑ response text
                                              Voice Live TTS → Speaker
```

### Session Continuity

A single `session_id` (UUID) is generated at authentication success and reused for all orchestrator calls during the phone call. This enables multi-turn conversation via the orchestrator's CosmosHistoryProvider — the farmer can ask about weather, then follow up, then switch to market prices, all within one call.

## Rationale

### Why Voice Relay over Voice-Native Agents (Option B)

| Factor | Voice Relay (chosen) | Voice-Native Agents |
|--------|---------------------|---------------------|
| **Cost** | 1 Voice Live session per call | 3+ Voice Live sessions per call (each agent needs its own WebSocket) — 3x audio-minute billing |
| **Audio handoff** | Not needed — text flows via HTTP | Voice Live WebSocket is 1:1; no protocol for transferring audio between agents |
| **Existing investment** | Orchestrator + A2A routing already works; zero changes to agents | Every agent needs Voice Live integration, new system prompts for voice, audio config |
| **Latency** | STT once → orchestrator → TTS once | STT at each agent boundary → redundant transcription/synthesis |
| **Separation of concerns** | Voice = transport, agents = intelligence | Voice and intelligence coupled in every agent |

### Why Voice Relay over Monolithic Voice Live (Option C)

| Factor | Voice Relay (chosen) | Monolithic Voice Live |
|--------|---------------------|-----------------------|
| **Agent routing** | Orchestrator LLM with tuned system prompt + A2A tools — validated at 96.7% intent accuracy | Would need to replicate all routing logic as Voice Live function tools |
| **RAG** | AzureAISearchContextProvider in agentic mode on orchestrator | Would need custom function tools for AI Search queries |
| **Conversation history** | CosmosHistoryProvider (automatic, framework-managed) | Would need manual Cosmos read/write tools |
| **Multi-agent architecture** | Reuses all existing agents without modification | Centralises everything into one mega-prompt — violates modularity |
| **Testability** | Agents tested independently via REST + A2A | All logic in one Voice Live session — harder to unit test |

### Why Voice Relay over Custom STT/TTS Pipeline (Option D)

Voice Live already handles STT, TTS, VAD, noise suppression, and echo cancellation in a single managed WebSocket. Building a custom pipeline would reintroduce the complexity that ADR 2026-04-10 specifically eliminated.

## Implementation Scope

### In Scope (local demo-client MVP)

- Modify `src/demo-client/voice_live_config.py` — add post-auth relay prompt, `send_to_orchestrator` tool definition, and session config
- Modify `src/demo-client/demo_call.py` — add call state tracking, session transition on auth success, HTTP bridge to orchestrator
- No changes to orchestrator, climate, or market agents

### Out of Scope

- Deployed voice gateway Container App (`zd-ca-voicegw-dev-sea`) — future backlog item
- PSTN/SIP integration — requires telephony provider
- Voice-specific agent responses (e.g., shorter responses for voice) — can be tuned later via orchestrator system prompt

## Trade-offs

| Gain | Cost |
|------|------|
| Zero changes to existing agents | Extra HTTP hop: Voice Live → demo_call.py → orchestrator (~50ms local) |
| Single Voice Live session = lower cost | Voice Live LLM still runs (relay prompt) — small per-turn token cost for forwarding |
| Orchestrator maintains full conversation context | Demo_call.py must track call state (farmer_id, session_id) |
| Multi-turn works via existing CosmosHistoryProvider | Orchestrator must be running alongside Voice Live for demo |
| Clean separation: voice transport vs agent intelligence | Two system prompts to maintain (auth phase + relay phase) |

## Impact

- **Files modified:** `src/demo-client/demo_call.py`, `src/demo-client/voice_live_config.py`
- **Files unchanged:** All agent services (orchestrator, climate, market)
- **New dependency:** `httpx` for async HTTP in demo_call.py
- **Demo flow:** Farmer calls → auth via voice → session swap → voice relay to orchestrator → multi-turn conversation
