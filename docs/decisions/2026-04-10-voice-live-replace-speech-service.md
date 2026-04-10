# Voice Live API Replaces Standalone Speech Service + Speaker Verification

**Date:** 2026-04-10
**Status:** Accepted
**Supersedes:** [2026-04-09 — Azure AI Speech SDK Local Auth Requirement](2026-04-09-speech-sdk-local-auth-requirement.md)
**Decision Makers:** AVIS Infrastructure Team
**Related:** Stage 3 AI Services deployment, Voice-First Interaction Architecture

## Context

The AVIS prototype previously used three separate Azure services for voice interaction:

1. **Azure AI Speech** (`zd-spch-avis-dev-sea`, Southeast Asia) — STT/TTS for Vietnamese farmer voice input/output
2. **Azure AI Speaker Verification** (via the same Speech resource) — biometric farmer authentication
3. **Voice Gateway Container App** (`zd-ca-voicegw-dev-sea`) — custom Python service bridging Speech SDK ↔ Orchestrator

This architecture had several issues documented in the [previous ADR](2026-04-09-speech-sdk-local-auth-requirement.md):

- **Speaker Verification SDK required local auth** (subscription keys), breaking the platform's zero-key security baseline
- **Key Vault workaround** added operational complexity (key rotation, secret management, expanded blast radius)
- **Cross-region latency**: Azure OpenAI (`zd-oai-avis-dev-aue`, Australia East) was in a different region from Speech (Southeast Asia), adding ~80-120ms per LLM call
- **Five Container Apps** to manage (including Voice Gateway)
- **Complex pipeline**: 6 sequential stages (mic → Voice Gateway SDK → STT → Orchestrator → TTS → speaker) with multiple failure points

In April 2025, Microsoft released **Voice Live API** as part of Azure AI Foundry, offering a fully managed speech-to-speech pipeline with function calling, built-in STT/TTS, server VAD, noise suppression, and echo cancellation — all via a single WebSocket connection.

Separately, Microsoft announced the **retirement of Azure AI Speaker Verification** (preview), with the service scheduled for deprecation.

## Decision

**Replace the standalone Azure AI Speech resource, Speaker Verification, and Voice Gateway Container App with Voice Live API on Azure AI Foundry V2**, consolidated into a single `AIServices`-kind resource in Southeast Asia.

### Architecture Changes

| Before | After |
|--------|-------|
| Azure OpenAI (`zd-oai-avis-dev-aue`, Australia East) | Azure AI Foundry V2 (`zd-ais-avis-dev-sea`, Southeast Asia, `AIServices` kind) |
| Azure AI Speech (`zd-spch-avis-dev-sea`) | Removed — capabilities absorbed by Voice Live API |
| Voice Gateway Container App (`zd-ca-voicegw-dev-sea`) | Removed — Voice Live manages the full voice pipeline |
| Speaker Verification (biometric auth) | Removed — replaced by conversational personal-info verification |
| GPT-4o + GPT-4o-mini (two models) | GPT-4.1 (single consolidated model) |
| text-embedding-3-small | text-embedding-3-large (3072 dimensions) |
| 5 Container Apps | 4 Container Apps |
| `disableLocalAuth: false` on Speech | `disableLocalAuth: true` everywhere — zero-key architecture restored |

### Voice Live API Integration

```
Farmer Phone → PSTN/SIP → Voice Live WebSocket → GPT-4.1 backbone
                                                    ↓ function calls
                                              verify_farmer → APIM → Orchestrator → Cosmos DB
                                              send_to_orchestrator → APIM → domain agents
```

Voice Live handles STT, TTS, server VAD, noise suppression, and echo cancellation internally. The AVIS orchestrator is invoked via function calling tools (`verify_farmer`, `send_to_orchestrator`) rather than receiving transcribed text from a custom Voice Gateway.

### Authentication Change

Speaker Verification (voiceprint biometric) is replaced with **conversational personal-info verification**:

1. Farmer states their name (Voice Live STT)
2. System asks for father's name (conversational challenge)
3. System asks for cooperative ID
4. `verify_farmer` tool calls APIM → Orchestrator → Cosmos DB `farmer-profiles` container
5. Matches against `personalVerification` field (name, fatherName, cooperativeId)

This approach:
- Requires no biometric data collection (privacy advantage)
- Works with any phone/device (no enrollment step)
- Aligns with cultural norms in Vietnamese farming communities
- Maintains sufficient security for agricultural advisory (non-financial) use case

## Consequences

### Positive

- ✅ **Zero-key architecture restored** — `disableLocalAuth: true` on all resources; no subscription keys anywhere
- ✅ **Single region** — all AI services in Southeast Asia, eliminating cross-region latency (~80-120ms saved per LLM call)
- ✅ **Fewer moving parts** — 4 Container Apps instead of 5; ~12 Azure resources instead of ~15
- ✅ **Simpler voice pipeline** — single WebSocket replaces 6 sequential stages
- ✅ **Lower cost** — Voice Live bundles STT/TTS/LLM per audio-minute; no separate Speech resource billing
- ✅ **Speaker Verification retirement unblocked** — no dependency on deprecated preview service
- ✅ **No Key Vault workaround** — removes speech-subscription-key secret, Key Vault Secrets User RBAC, rotation backlog item

### Negative

- ❌ **Voice Live is preview** — API surface may change; no SLA yet
- ❌ **Vietnamese (vi-VN) quality unknown** — STT/TTS quality in noisy rural environments needs validation
- ❌ **Less authentication assurance** — personal-info verification is weaker than biometric; acceptable for advisory but not financial transactions
- ❌ **Vendor lock-in** — deeper dependency on Azure AI Foundry managed pipeline

### Neutral

- 🔄 GPT-4.1 consolidation removes GPT-4o-mini cost optimization but simplifies model management
- 🔄 text-embedding-3-large increases vector dimensions (3072 vs 1536) — better retrieval quality but slightly higher AI Search storage

## Options Considered

### Option A: Keep Standalone Speech + Fix Local Auth (Status Quo)

- Wait for Speaker Verification SDK to add AAD support
- **Rejected:** Speaker Verification has been announced for retirement; timeline for AAD support is moot

### Option B: Voice Live API on AI Foundry V2 (Selected)

- Consolidate all AI services into single `AIServices` resource
- Use Voice Live for full voice pipeline
- Replace Speaker Verification with personal-info verification
- **Selected:** Simplifies architecture, restores zero-key baseline, uses fully managed pipeline

### Option C: Custom STT/TTS Pipeline with Whisper + Azure TTS

- Deploy Whisper model for STT, keep Azure TTS for synthesis
- **Rejected:** Requires custom hosting, model management, and doesn't solve Speaker Verification retirement

### Option D: Third-Party Voice Platform (Twilio, Amazon Connect)

- Use external voice platform with webhook integration
- **Rejected:** Adds external vendor dependency, data sovereignty concerns for Vietnamese farmer data, higher cost for PSTN integration

## Impact

### Files Modified

- `concept/docs/ARCHITECTURE.md` — comprehensive update across all sections (~25+ edit operations)
- `concept/infra/bicep/stage-3-ai-services/` — Bicep modules will need updating (tracked separately)

### Stages Affected

- **Stage 3 (AI Services):** New `AIServices` resource replaces OpenAI + Speech resources
- **Stage 4 (Container Apps):** Voice Gateway Container App removed; 5 → 4 apps
- **Stage 5 (Configuration):** Endpoint references, RBAC assignments, Key Vault secrets updated
- **Stage 6 (APIM):** Voice Gateway backend pool removed; Voice Live routes added

### Backlog Items Resolved

- P1-06 (Private endpoint for AI services) — simplified to single endpoint for Foundry V2
- P1-07 (Speech private endpoint) — N/A, Speech resource removed
- P2-02 (Voice gateway concurrency) — N/A, Voice Gateway removed

## References

- [Voice Live API Documentation](https://learn.microsoft.com/azure/ai-services/speech-service/voice-live-api-overview)
- [Azure AI Speaker Verification Retirement Notice](https://learn.microsoft.com/azure/ai-services/speech-service/speaker-recognition-overview)
- [Azure AI Foundry V2 (AIServices kind)](https://learn.microsoft.com/azure/ai-services/multi-service-resource)
- Previous ADR: [2026-04-09 — Speech SDK Local Auth Requirement](2026-04-09-speech-sdk-local-auth-requirement.md)
