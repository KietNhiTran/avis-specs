# AVIS Asia — Solution Architecture

> This document describes the architecture of the AVIS Asia prototype, including service topology, data flows, agent interactions, and design decisions.

**Related Documentation:**
- [README.md](../README.md) — Project overview and quick start
- [CONFIGURATION.md](CONFIGURATION.md) — Detailed service configuration
- [DEPLOYMENT.md](DEPLOYMENT.md) — Deployment runbook
- [DEVELOPMENT.md](DEVELOPMENT.md) — Local development guide

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Architecture Diagram](#architecture-diagram)
- [Voice Interaction Pipeline](#voice-interaction-pipeline)
- [AI Reasoning Pipeline](#ai-reasoning-pipeline)
- [Agent Topology](#agent-topology)
- [Data Architecture](#data-architecture)
- [Authentication & Identity](#authentication--identity)
- [Observability](#observability)
- [Network Architecture](#network-architecture)
- [Design Decisions](#design-decisions)
- [Production Backlog](#production-backlog)

---

## Architecture Overview

AVIS Asia follows a **multi-agent orchestration pattern** where a central Orchestrator Agent routes farmer requests to specialized domain agents (Climate Risk, Market Intelligence). All services run on **Azure Container Apps** in a shared Consumption environment with a single **User-Assigned Managed Identity** for zero-secret service-to-service authentication.

### Core Architectural Principles

| Principle | Implementation |
|-----------|---------------|
| **Voice-first** | Vietnamese STT/TTS pipeline with Speaker Verification |
| **Zero shared secrets** | User-assigned managed identity with Entra RBAC everywhere |
| **Unified gateway** | APIM serves as both AI gateway (token metering) and API gateway (auth, routing) |
| **Observable by default** | OpenTelemetry traces from voice input to voice response |
| **Extensible agents** | Agent Registry enables adding agents without modifying orchestrator logic |
| **Privacy by design** | Buyer info gated behind explicit consent; farmer PII protected |

---

## Architecture Diagram

```mermaid
graph TB
    subgraph Users["External Users"]
        Farmer["🧑‍🌾 Farmer<br/>(Voice - Vietnamese)"]
        Buyer["🏪 Buyer<br/>(Consent Portal)"]
        Ops["👩‍💻 Ops Team<br/>(Dashboard)"]
    end

    subgraph Auth["Authentication"]
        SpeakerVerify["Azure AI Speech<br/>Speaker Verification"]
        B2C["Azure AD B2C"]
        EntraID["Microsoft Entra ID"]
    end

    Farmer -->|"1. Voice call"| SpeakerVerify
    Buyer -->|"Login"| B2C
    Ops -->|"Login"| EntraID

    subgraph Voice["Voice Pipeline"]
        STT["Speech-to-Text<br/>(vi-VN)"]
        TTS["Text-to-Speech<br/>(vi-VN)"]
    end

    SpeakerVerify -->|"2. Auth'd audio"| STT
    TTS -->|"8. Voice response"| Farmer

    subgraph APIM["API Management<br/>zd-apim-gateway-dev-ase"]
        AIGateway["AI Gateway Policies<br/>(Token Metering, Retry)"]
        APIGateway["API Gateway Policies<br/>(Auth, Routing, CORS)"]
    end

    STT -->|"3. Text"| APIGateway

    subgraph Agents["Container Apps<br/>zd-cae-agents-dev-ase"]
        VoiceGW["Voice Gateway<br/>zd-ca-voicegw-dev-ase"]
        Orch["Orchestrator<br/>zd-ca-orchestrator-dev-ase"]
        Climate["Climate Agent<br/>zd-ca-climate-dev-ase"]
        Market["Market Agent<br/>zd-ca-market-dev-ase"]
        Registry["Agent Registry<br/>zd-ca-registry-dev-ase"]
        Dashboard["Dashboard<br/>zd-ca-dashboard-dev-ase"]
    end

    APIGateway -->|"4. Route"| VoiceGW
    VoiceGW -->|"4a. Request"| Orch
    Orch -->|"5a. Climate"| Climate
    Orch -->|"5b. Market"| Market
    Orch <-->|"Discovery"| Registry
    Climate -->|"6a. Response"| Orch
    Market -->|"6b. Response"| Orch
    Orch -->|"7. Composed"| VoiceGW
    VoiceGW -->|"7a. Synthesize"| TTS

    subgraph AI["AI Foundry V2<br/>zd-aif-avis-dev-ase"]
        ModelRouter["Model Router<br/>(GPT-4o / GPT-4o-mini)"]
    end

    Orch -->|"LLM via APIM"| AIGateway
    Climate -->|"LLM via APIM"| AIGateway
    Market -->|"LLM via APIM"| AIGateway
    AIGateway -->|"Token metering"| ModelRouter

    subgraph Data["Data Layer"]
        Cosmos[("Cosmos DB<br/>zd-cosmos-avis-dev-ase")]
        Search["AI Search<br/>zd-srch-avis-dev-ase"]
    end

    Orch --> Cosmos
    Orch --> Search
    Climate -->

---
**Governance warnings:**
- Key Vault access policies detected — use enable_rbac_authorization = true with role assignments instead.
- Possible incomplete echo statement in deploy script — verify all strings are properly closed.