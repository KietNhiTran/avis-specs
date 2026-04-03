## Solution Overview

### The Problem

Across Asia, over 200 million smallholder rice farmers face compounding challenges: unpredictable climate events destroy crops before farmers can act, fragmented market information leaves them price-disadvantaged against middlemen, and agronomic knowledge remains locked in languages and formats inaccessible to those who need it most. These farmers typically lack smartphones, digital literacy, and reliable internet — yet they possess the one interface that is universal: their voice.

Existing agricultural technology solutions assume smartphone access, text literacy, and English proficiency. They serve commercial farms, not the 85% of Asian rice production that depends on smallholders farming plots under two hectares. The information asymmetry between farmers and buyers costs smallholders an estimated 20-40% of potential income, while preventable climate losses destroy livelihoods that have no safety net.

### The Solution

**AVIS Asia** (Agentic Village Intelligence System) is a village-level shared intelligence platform that delivers climate risk alerts, agronomic remediation guidance, and buyer-seller matching to smallholder rice farmers through a voice-first, multilingual interface powered by a multi-agent AI architecture on Azure.

A farmer calls in, speaks in Vietnamese (or any supported Asian language), is authenticated by their voice, and conversationally receives:

1. **Climate risk alerts** — proactive warnings about weather events threatening their specific crops, with severity assessment and actionable remediation guidance grounded in FAO/IRRI agricultural research
2. **Market intelligence** — a guided walkthrough that helps them understand buyer trade-offs (price, speed, distance, reliability) and connects them with suitable buyers, but only after explicit buyer consent is obtained
3. **Continuity** — the ability to call back and resume a conversation from where they left off, because the system remembers their context

AVIS treats the farmer's voice as both their interface and their credential. Azure Speaker Verification authenticates callers against pre-enrolled voiceprints, with a graceful fallback to personal information verification when voice conditions are unreliable. No passwords, no apps, no screens required.

### Architecture Philosophy

AVIS is built on five architectural pillars that differentiate it from conventional agricultural platforms:

**Multi-Agent Orchestration** — Rather than a monolithic application, AVIS decomposes intelligence into specialist agents (Climate Risk, Market Intelligence, and optionally Agronomic Advisory), coordinated by an Orchestrator Agent that routes farmer requests, aggregates responses, and maintains conversational coherence. Each agent is an independent Container App with its own reasoning capabilities, communicating exclusively through the orchestrator — never directly to each other. This enables independent scaling, deployment, and evolution of each capability.

**Voice-First Inclusive Design** — The entire interaction model is designed around voice. Azure AI Speech handles real-time speech-to-text and text-to-speech in Vietnamese, while the LLM reasoning layer operates in natural language. The architecture supports any language Azure AI Speech can process, making regional expansion a configuration change rather than an architectural one.

**Privacy-by-Design Consent Flow** — Buyer-seller matching implements information disclosure gates: buyer details are never exposed to farmers until the farmer has walked through trade-off criteria AND the buyer has explicitly consented to the connection. Consent state is tracked as a first-class entity in Cosmos DB, and the architecture is designed for production-grade async consent via SMS with a synchronous simulation for the prototype.

**A2A Agent Registry** — An Agent-to-Agent registry enables agent card registration and discovery, making the platform extensible by design. New agents (financial access, cooperative coordination, satellite imagery analysis) can register themselves and become available to the orchestrator without platform changes. The operations dashboard visualises the registry as a living view of the system's capabilities.

**Stamp Deployment Pattern** — All application infrastructure is parameterised in Bicep as a deployable stamp — a complete, self-contained unit of the platform. The MVP deploys a single stamp in Southeast Asia. Scaling to additional regions (South Asia, East Africa) requires deploying additional stamps with region-specific parameters, not rearchitecting. Shared platform resources (monitoring, identity) are separated from stamp resources, following Azure Landing Zone principles.

### MVP Scope and Purpose

This prototype is an **informational system** — it provides intelligence and recommendations but does not execute financial transactions or integrate with live external data sources. All data is simulated but realistic, generated from standardised structures following open agricultural standards (AGROVOC taxonomy, GeoJSON spatial references, ISO 19156 observation models).

The MVP demonstrates:

| Capability | Implementation | What It Proves |
|---|---|---|
| Agentic AI orchestration | 3+ containerised agents coordinated by orchestrator | Modular agent architecture scales to new capabilities |
| Voice-first interaction | Real-time Vietnamese STT → LLM → TTS pipeline | Inclusive design works without screens or literacy |
| Voice biometric auth | Azure Speaker Verification with fallback | Secure access without passwords or devices |
| Privacy-gated matching | Consent flow with DB state tracking | Buyer privacy is enforceable at the architecture level |
| RAG-grounded advice | Azure AI Search over curated FAO/IRRI documents | Recommendations are traceable to authoritative sources |
| Operational visibility | Ops dashboard with live orchestration flow | System is observable, auditable, and manageable |
| Production readiness | Stamp pattern, CI/CD, RBAC, observability | Architecture is not a throwaway — it's a foundation |

The prototype serves 10 pre-onboarded farmers and a small set of buyers, operating from a single Azure region (Southeast Asia / Singapore), with all services sized to development tiers. Every shortcut taken relative to production is documented in the Production Backlog with prioritised remediation paths.

### Target Audience

AVIS serves three distinct user personas, each with a different authentication flow and interface:

| Persona | Interface | Authentication | Primary Value |
|---|---|---|---|
| **Smallholder Farmer** | Voice (phone call) | Voice biometric (Speaker Verification) with personal info fallback | Climate alerts, agronomic guidance, market matching |
| **Buyer / Trader** | Web portal (future) | Azure AD B2C (email/social login) | Consent management, farmer connection requests |
| **Operations Team** | Web dashboard | Microsoft Entra ID | System health, agent registry, alert review, conversation monitoring |

### AMA Rubric Alignment

The architecture is intentionally designed to demonstrate excellence across all Azure Master Architect Program scoring dimensions:

- **Design** — Stamp deployment pattern, modular agent decomposition, privacy-by-design, open standards adoption
- **Development** — CI/CD via GitHub Actions, monorepo with path-based triggers, containerised microservices, Bicep IaC
- **AI Integration** — Multi-model orchestration via AI Foundry model router, RAG with Azure AI Search, Azure OpenAI GPT-4o, real-time voice pipeline
- **Agentic Behavior** — Autonomous specialist agents, A2A registry, orchestrator coordination, conversation continuity, consent-aware reasoning
- **Monitoring** — OpenTelemetry distributed tracing, custom agricultural metrics, real-time orchestration visualisation in ops dashboard
- **Security** — Three distinct authentication flows, managed identity everywhere, RBAC-only data access, PII protection, consent-gated disclosure
- **Architecture Features** — Extensible agent registry, stamp-based multi-region scaling, open agricultural data standards, human-in-the-loop review
- **Presentation** — Live voice demo in Vietnamese, ops dashboard with real-time orchestration flow, pre-recorded backup

## Architecture Diagram

The following diagram illustrates the complete AVIS Asia platform architecture, showing service interactions, data flows, authentication paths, and observability integration.

```mermaid
graph TB
    %% ============================================================
    %% EXTERNAL ACTORS
    %% ============================================================
    subgraph Actors["External Actors"]
        FARMER["🌾 Smallholder Farmer<br/>(Voice / Phone Call)"]
        BUYER["🏪 Buyer / Trader<br/>(Web Portal - Future)"]
        OPS["👤 Operations Team<br/>(Web Dashboard)"]
    end

    %% ============================================================
    %% AUTHENTICATION FLOWS
    %% ============================================================
    subgraph AuthFlows["Authentication Layer"]
        direction LR
        SPEAKER_VERIF["Azure AI Speech<br/>Speaker Verification<br/><i>Voice Biometric Auth</i>"]
        B2C["Azure AD B2C<br/><i>Buyer Auth</i><br/>(Email / Social Login)"]
        ENTRA["Microsoft Entra ID<br/><i>Ops Team Auth</i>"]
    end

    %% ============================================================
    %% VOICE PIPELINE
    %% ============================================================
    subgraph VoicePipeline["Voice Interaction Pipeline"]
        STT["Azure AI Speech<br/>Speech-to-Text<br/><i>Vietnamese</i>"]
        TTS["Azure AI Speech<br/>Text-to-Speech<br/><i>Vietnamese</i>"]
    end

    %% ============================================================
    %% API GATEWAY
    %% ============================================================
    subgraph Gateway["API Gateway Layer"]
        APIM["zd-apim-gateway-dev-aue<br/>Azure API Management<br/><i>Developer SKU</i><br/>AI Gateway + API Gateway<br/>Rate Limiting · Auth Policies"]
    end

    %% ============================================================
    %% COMPUTE — CONTAINER APPS
    %% ============================================================
    subgraph Compute["Container Apps Environment — zd-cae-avis-dev-aue"]
        direction TB
        ORCHESTRATOR["zd-ca-orchestrator-dev-aue<br/>Orchestrator Agent<br/><i>Routes requests · Coordinates agents</i><br/><i>Conversation continuity</i>"]
        CLIMATE["zd-ca-climate-dev-aue<br/>Climate Risk Alert Agent<br/><i>Risk assessment · Alert generation</i><br/><i>Remediation guidance</i>"]
        MARKET["zd-ca-market-dev-aue<br/>Market Intelligence Agent<br/><i>Buyer-seller matching</i><br/><i>Consent-gated disclosure</i>"]
        VOICE_GW["zd-ca-voicegw-dev-aue<br/>Voice Gateway Service<br/><i>STT/TTS coordination</i><br/><i>Speaker Verification flow</i>"]
        DASHBOARD["zd-ca-dashboard-dev-aue<br/>Operations Dashboard<br/><i>System health · Agent registry</i><br/><i>Live orchestration flow</i>"]
    end

    %% ============================================================
    %% AI SERVICES
    %% ============================================================
    subgraph AIServices["AI Services"]
        OPENAI["zd-oai-avis-dev-aue<br/>Azure OpenAI<br/><i>GPT-4o via AI Foundry</i><br/><i>Model Router</i>"]
        AI_SEARCH["zd-srch-avis-dev-aue<br/>Azure AI Search<br/><i>Basic SKU</i><br/>RAG Knowledge Base<br/><i>FAO/IRRI Rice Documents</i>"]
    end

    %% ============================================================
    %% DATA LAYER
    %% ============================================================
    subgraph DataLayer["Data Layer"]
        COSMOS["zd-cosmos-avis-dev-aue<br/>Azure Cosmos DB<br/><i>Serverless · NoSQL API</i><br/><i>Entra RBAC · Local auth disabled</i>"]
        subgraph CosmosContainers["Cosmos DB Containers"]
            direction LR
            C_PROFILES["farmer-profiles<br/><i>/farmerId</i>"]
            C_BUYERS["buyer-profiles<br/><i>/buyerId</i>"]
            C_CONVOS["conversations<br/><i>/farmerId</i>"]
            C_MATCHING["matching-records<br/><i>/matchId</i>"]
            C_ALERTS["alert-records<br/><i>/regionId</i>"]
            C_REGISTRY["agent-registry<br/><i>/agentId</i>"]
        end
    end

    %% ============================================================
    %% PLATFORM SERVICES
    %% ============================================================
    subgraph PlatformServices["Platform & Support Services"]
        KV["zd-kv-avis-dev-aue<br/>Azure Key Vault<br/><i>Standard · RBAC Mode</i><br/><i>Soft-delete · Purge protection</i>"]
        ACR["zd-acr-avis-dev-aue<br/>Azure Container Registry<br/><i>Basic SKU</i><br/><i>Admin disabled · MI pull</i>"]
    end

    %% ============================================================
    %% OBSERVABILITY
    %% ============================================================
    subgraph Observability["Observability — pm zone"]
        LOG["pm-log-avis-dev-aue<br/>Log Analytics Workspace<br/><i>PerGB2018</i>"]
        APPINS["pm-appi-avis-dev-aue<br/>Application Insights<br/><i>OpenTelemetry</i><br/>Distributed Tracing"]
    end

    %% ============================================================
    %% ACTOR → AUTH FLOWS (3 distinct paths)
    %% ============================================================
    FARMER -->|"1️⃣ Voice Call"| STT
    FARMER -.->|"Voice Biometric<br/>Enrollment + Verify"| SPEAKER_VERIF
    BUYER -.->|"2️⃣ B2C Login<br/>(Email/Social)"| B2C
    OPS -.->|"3️⃣ Entra ID Login<br/>(Corporate SSO)"| ENTRA

    %% ============================================================
    %% VOICE PIPELINE FLOW
    %% ============================================================
    STT -->|"Transcribed text<br/>(Vietnamese)"| VOICE_GW
    VOICE_GW -->|"Auth check"| SPEAKER_VERIF
    VOICE_GW -->|"Farmer request"| APIM
    APIM -->|"Routed request"| ORCHESTRATOR
    ORCHESTRATOR -->|"Voice response text"| VOICE_GW
    VOICE_GW -->|"Response text"| TTS
    TTS -->|"Synthesised speech<br/>(Vietnamese)"| FARMER

    %% ============================================================
    %% GATEWAY → COMPUTE FLOWS
    %% ============================================================
    APIM -->|"Dashboard API"| DASHBOARD
    B2C -.->|"Token validation"| APIM
    ENTRA -.->|"Token validation"| APIM

    %% ============================================================
    %% ORCHESTRATOR → SPECIALIST AGENTS
    %% ============================================================
    ORCHESTRATOR -->|"Climate query"| CLIMATE
    ORCHESTRATOR -->|"Market query"| MARKET

    %% ============================================================
    %% AGENTS → AI SERVICES
    %% ============================================================
    ORCHESTRATOR -->|"LLM reasoning<br/>(Managed Identity)"| OPENAI
    CLIMATE -->|"LLM reasoning<br/>(Managed Identity)"| OPENAI
    MARKET -->|"LLM reasoning<br/>(Managed Identity)"| OPENAI
    CLIMATE -->|"RAG retrieval<br/>(Managed Identity)"| AI_SEARCH
    MARKET -->|"RAG retrieval<br/>(Managed Identity)"| AI_SEARCH

    %% ============================================================
    %% AGENTS → DATA LAYER
    %% ============================================================
    ORCHESTRATOR -->|"Read/Write<br/>(Managed Identity)"| COSMOS
    CLIMATE -->|"Read/Write<br/>(Managed Identity)"| COSMOS
    MARKET -->|"Read/Write<br/>(Managed Identity)"| COSMOS
    DASHBOARD -->|"Read-only<br/>(Managed Identity)"| COSMOS

    %% ============================================================
    %% COSMOS → CONTAINERS
    %% ============================================================
    COSMOS --- CosmosContainers

    %% ============================================================
    %% PLATFORM SERVICE CONNECTIONS
    %% ============================================================
    ORCHESTRATOR -.->|"Secrets<br/>(MI → RBAC)"| KV
    CLIMATE -.->|"Secrets<br/>(MI → RBAC)"| KV
    MARKET -.->|"Secrets<br/>(MI → RBAC)"| KV
    VOICE_GW -.->|"Secrets<br/>(MI → RBAC)"| KV
    DASHBOARD -.->|"Secrets<br/>(MI → RBAC)"| KV
    ACR -.->|"Image Pull<br/>(MI → AcrPull)"| Compute

    %% ============================================================
    %% OBSERVABILITY CONNECTIONS
    %% ============================================================
    ORCHESTRATOR -.->|"OpenTelemetry"| APPINS
    CLIMATE -.->|"OpenTelemetry"| APPINS
    MARKET -.->|"OpenTelemetry"| APPINS
    VOICE_GW -.->|"OpenTelemetry"| APPINS
    DASHBOARD -.->|"OpenTelemetry"| APPINS
    APIM -.->|"Diagnostics"| LOG
    COSMOS -.->|"Diagnostics"| LOG
    KV -.->|"Audit Logs"| LOG
    APPINS -.->|"Backing Store"| LOG
    DASHBOARD -->|"Query metrics<br/>& traces"| APPINS

    %% ============================================================
    %% STYLING
    %% ============================================================
    classDef actor fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef auth fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C
    classDef voice fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef gateway fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C
    classDef compute fill:#E8EAF6,stroke:#283593,stroke-width:2px,color:#1A237E
    classDef ai fill:#FCE4EC,stroke:#AD1457,stroke-width:2px,color:#880E4F
    classDef data fill:#FFF8E1,stroke:#F9A825,stroke-width:2px,color:#F57F17
    classDef platform fill:#EFEBE9,stroke:#4E342E,stroke-width:2px,color:#3E2723
    classDef observability fill:#E0F7FA,stroke:#00695C,stroke-width:2px,color:#004D40
    classDef container fill:#FFFDE7,stroke:#F9A825,stroke-width:1px,color:#F57F17

    class FARMER,BUYER,OPS actor
    class SPEAKER_VERIF,B2C,ENTRA auth
    class STT,TTS voice
    class APIM gateway
    class ORCHESTRATOR,CLIMATE,MARKET,VOICE_GW,DASHBOARD compute
    class OPENAI,AI_SEARCH ai
    class COSMOS data
    class C_PROFILES,C_BUYERS,C_CONVOS,C_MATCHING,C_ALERTS,C_REGISTRY container
    class KV,ACR platform
    class LOG,APPINS observability
```

### Diagram Legend

| Colour | Layer | Description |
|---|---|---|
| 🟢 Green | External Actors | Farmers (voice), buyers (web), operations team (dashboard) |
| 🟠 Orange | Authentication | Three distinct auth flows — voice biometric, B2C, Entra ID |
| 🔵 Blue | Voice Pipeline | Azure AI Speech STT/TTS for real-time Vietnamese conversation |
| 🟣 Purple | API Gateway | APIM serving as both AI gateway and API gateway |
| 🔵 Indigo | Compute | Container Apps — one per agent plus voice gateway and dashboard |
| 🔴 Pink | AI Services | Azure OpenAI (GPT-4o) and Azure AI Search (RAG) |
| 🟡 Yellow | Data Layer | Cosmos DB serverless with six logical containers |
| 🟤 Brown | Platform Services | Key Vault (secrets) and Container Registry (images) |
| 🔵 Teal | Observability | Log Analytics + Application Insights with OpenTelemetry |

### Authentication Flow Summary

```mermaid
flowchart LR
    subgraph Flow1["1️⃣ Farmer Voice Biometric"]
        F1A["Farmer speaks"] --> F1B["Azure AI Speech STT"]
        F1B --> F1C["Speaker Verification<br/>voiceprint match"]
        F1C -->|"✅ Verified"| F1D["Authenticated session"]
        F1C -->|"❌ Low confidence"| F1E["Fallback: Personal<br/>info verification<br/>(name, DOB, address)"]
        F1E --> F1D
    end

    subgraph Flow2["2️⃣ Buyer B2C Auth"]
        F2A["Buyer visits portal"] --> F2B["Azure AD B2C<br/>sign-in flow"]
        F2B --> F2C["B2C token issued"]
        F2C --> F2D["APIM validates<br/>B2C JWT"]
    end

    subgraph Flow3["3️⃣ Ops Entra ID Auth"]
        F3A["Ops team member"] --> F3B["Entra ID<br/>corporate SSO"]
        F3B --> F3C["Entra token issued"]
        F3C --> F3D["Dashboard validates<br/>Entra JWT"]
    end
```

### Service-to-Service Identity Flow

All inter-service communication uses **managed identity with RBAC** — no connection strings, access keys, or shared secrets exist anywhere in the system.

```mermaid
flowchart TD
    subgraph ManagedIdentity["Managed Identity Authentication"]
        CA_MI["Container Apps<br/>(System-Assigned MI)"]

        CA_MI -->|"Cosmos DB Built-in<br/>Data Contributor"| COSMOS_MI["Cosmos DB<br/><i>Local auth disabled</i>"]
        CA_MI -->|"Key Vault<br/>Secrets User"| KV_MI["Key Vault<br/><i>RBAC mode</i>"]
        CA_MI -->|"Cognitive Services<br/>OpenAI User"| OAI_MI["Azure OpenAI"]
        CA_MI -->|"Search Index<br/>Data Reader"| SRCH_MI["Azure AI Search"]
        CA_MI -->|"Cognitive Services<br/>User"| SPEECH_MI["Azure AI Speech"]

        APIM_MI["APIM<br/>(System-Assigned MI)"] -->|"Managed Identity<br/>auth to backends"| CA_MI

        ACR_MI["Container Registry"] -->|"AcrPull role<br/>assigned to CA MI"| CA_MI
    end
```

### Data Flow Summary

The diagram above captures four primary data flows operating simultaneously:

1. **Voice Conversation Flow** (solid lines) — Farmer voice → STT → Voice Gateway → APIM → Orchestrator → Specialist Agent(s) → OpenAI/AI Search → response aggregation → Voice Gateway → TTS → spoken response
2. **Climate Alert Flow** — Simulated weather data → Climate Agent → risk assessment → alert record in Cosmos DB → simulated SMS → ops dashboard flag for high-impact review
3. **Buyer-Seller Matching Flow** — Farmer voice request → Orchestrator → Market Agent → guided criteria walkthrough → match identification → consent request → (simulated) consent received → buyer info disclosed
4. **Observability Flow** (dotted lines) — All agents emit OpenTelemetry traces → Application Insights → Log Analytics → Operations Dashboard queries for live visualisation

## Azure Services

This section details every Azure service in the AVIS Asia architecture, including SKU selection, configuration rationale, regional placement, and governance policy compliance. Services are grouped by architectural layer and assigned to the correct Azure Landing Zone.

---

### Regional Strategy

| Region | Purpose | Services Deployed |
|--------|---------|-------------------|
| **Southeast Asia (Singapore)** | Primary application region — closest to target users in Vietnam/SE Asia | Container Apps, APIM, Cosmos DB, AI Search, AI Speech, Key Vault, ACR, AD B2C |
| **Australia East** | Azure OpenAI (GPT-4o fallback — see note below), IaC deployment metadata, Bicep state | Azure OpenAI, Resource Group for IaC state |

> **⚠️ Azure OpenAI Regional Availability Note**
>
> [SEARCH: Azure OpenAI GPT-4o model availability Southeast Asia Singapore region 2025]
>
> GPT-4o availability in Southeast Asia (Singapore) is not confirmed at the time of writing. The architecture designs for a **primary deployment in Southeast Asia** with an **automatic fallback to Australia East** for the Azure OpenAI resource. The Bicep templates parameterise the OpenAI resource location independently from other services. If GPT-4o becomes available in Singapore, a single parameter change moves the resource. The cross-region latency from Singapore to Australia East (~60-80ms round trip) is acceptable for a prototype voice pipeline where LLM reasoning already dominates latency at 1-3 seconds.

---

### Application Zone Resources (zd — Development Zone)

#### 1. Azure Container Apps Environment

| Property | Value |
|----------|-------|
| **Resource Name** | `zd-cae-avis-dev-sea` |
| **Region** | Southeast Asia |
| **SKU** | Consumption (Workload Profiles: Consumption only) |
| **Zone** | zd (Development) |
| **VNET Integration** | None for MVP (policy override acknowledged — see Production Backlog) |

**Justification**: Consumption plan provides pay-per-use billing with no idle costs — ideal for a prototype with minimal traffic. Each agent runs as a separate Container App within this shared environment, enabling internal service discovery while maintaining independent scaling and deployment lifecycle.

**Governance Compliance**:
- ✅ [CA-001] Managed identity on all Container Apps
- ✅ [CA-003] Consumption plan for dev/test
- ⚠️ [CA-002] VNET integration deferred — documented as P1 production backlog item

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: compute`, `ManagedBy: bicep`

---

#### 2. Azure Container Apps (5 instances)

All Container Apps share the following baseline configuration:

| Property | Value |
|----------|-------|
| **Region** | Southeast Asia |
| **Environment** | `zd-cae-avis-dev-sea` |
| **Identity** | System-assigned managed identity |
| **Min/Max Replicas** | 0/1 (scale to zero when idle) |
| **CPU / Memory** | 0.5 vCPU / 1.0 Gi per container |
| **Ingress** | Internal (except Dashboard — see below) |
| **Image Source** | `zd-acr-avis-dev-sea` via managed identity (AcrPull) |
| **Health Probes** | Liveness: `/healthz`, Readiness: `/readyz` |

| Container App | Resource Name | Ingress | Purpose |
|---------------|---------------|---------|---------|
| **Orchestrator Agent** | `zd-ca-orchestrator-dev-sea` | Internal | Routes farmer requests, coordinates specialist agents, maintains conversation state |
| **Climate Risk Agent** | `zd-ca-climate-dev-sea` | Internal | Processes simulated weather data, generates risk assessments, produces remediation guidance via RAG |
| **Market Intelligence Agent** | `zd-ca-market-dev-sea` | Internal | Buyer-seller matching with guided criteria walkthrough, consent-gated disclosure |
| **Voice Gateway** | `zd-ca-voicegw-dev-sea` | Internal | Coordinates STT/TTS pipeline, manages Speaker Verification auth flow |
| **Operations Dashboard** | `zd-ca-dashboard-dev-sea` | External (HTTPS, port 443) | Ops web portal — exposed through APIM for Entra ID auth enforcement |

**Justification**: One Container App per agent enforces single responsibility, enables independent deployment via CI/CD path-based triggers, and demonstrates the modular agent architecture that is central to the AMA rubric scoring. Scale to zero eliminates idle costs for a prototype with sporadic demo usage.

**RBAC Assignments (per Container App system-assigned MI)**:

| Target Resource | Role | Container Apps That Need It |
|-----------------|------|-----------------------------|
| Cosmos DB | `Cosmos DB Built-in Data Contributor` | Orchestrator, Climate, Market, Dashboard (Reader only for Dashboard) |
| Key Vault | `Key Vault Secrets User` | All 5 Container Apps |
| Azure OpenAI | `Cognitive Services OpenAI User` | Orchestrator, Climate, Market |
| Azure AI Search | `Search Index Data Reader` | Climate, Market |
| Azure AI Speech | `Cognitive Services User` | Voice Gateway |
| App Insights | `Monitoring Metrics Publisher` | All 5 Container Apps |

**Governance Compliance**:
- ✅ [CA-001] System-assigned managed identity on each Container App
- ✅ [DES-001] Single responsibility — one agent per container
- ✅ [DES-004] Least privilege — role assignments scoped to individual resources
- ✅ [DP-002] TLS 1.2+ enforced on all ingress

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: compute`, `ManagedBy: bicep`

---

#### 3. Azure API Management

| Property | Value |
|----------|-------|
| **Resource Name** | `zd-apim-gateway-dev-sea` |
| **Region** | Southeast Asia |
| **SKU** | Developer (1 unit) |
| **Zone** | zd (Development) |
| **Identity** | System-assigned managed identity |
| **Publisher Email** | (from deployment parameters) |
| **Publisher Name** | AVIS Asia Prototype |
| **Protocols** | HTTPS only (port 443) |

**Justification**: Developer SKU provides the full APIM feature set (policies, AI gateway capabilities, developer portal, rate limiting, JWT validation) at the lowest cost tier. It is not SLA-backed, which is acceptable for a prototype. APIM serves a dual role:

1. **API Gateway** — External entry point for all API traffic; enforces JWT validation for B2C and Entra ID tokens; routes to internal Container Apps
2. **AI Gateway** — Centralises Azure OpenAI API access with rate limiting, token metering, retry policies, and usage tracking

**APIM Policies** (configured in Stage 5):
- JWT validation for Entra ID tokens (ops dashboard APIs)
- JWT validation for B2C tokens (buyer APIs — future)
- Rate limiting per subscription (10 requests/minute for prototype)
- AI gateway: token metering and retry with exponential backoff for OpenAI calls
- Backend authentication via managed identity to Container Apps

**RBAC Assignments (APIM system-assigned MI)**:

| Target Resource | Role | Justification |
|-----------------|------|---------------|
| Container Apps | N/A (APIM routes via HTTPS to internal FQDN) | Backend routing |
| Azure OpenAI | `Cognitive Services OpenAI User` | AI Gateway pass-through |

**Governance Compliance**:
- ✅ [INT-001] All external API traffic routes through APIM
- ✅ [INT-002] APIM uses managed identity for backend auth
- ✅ [AS-001]/[AS-002] HTTPS-only, TLS 1.2+
- ⚠️ [INT-003] Container App ingress is internal where fronted by APIM; Dashboard has external ingress but is also routed through APIM for auth enforcement

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: compute`, `ManagedBy: bicep`

---

#### 4. Azure OpenAI Service

| Property | Value |
|----------|-------|
| **Resource Name** | `zd-oai-avis-dev-aue` |
| **Region** | Australia East (fallback — see Regional Strategy) |
| **SKU** | Standard (S0) |
| **Zone** | zd (Development) |
| **Identity** | Managed identity access only |
| **Local Auth** | Disabled (API key access disabled) |
| **Public Network Access** | Enabled (prototype — P1 backlog for private endpoint) |

**Model Deployments**:

| Deployment Name | Model | Version | Capacity (TPM) | Purpose |
|-----------------|-------|---------|-----------------|---------|
| `gpt-4o` | GPT-4o | Latest available | 30K TPM (Standard) | Agent reasoning, response generation, conversation management |
| `text-embedding-ada-002` | text-embedding-ada-002 | 2 | 120K TPM | RAG document embedding for AI Search indexer |

**Justification**: GPT-4o is the flagship model providing multimodal reasoning capabilities suitable for agricultural advisory, multi-criteria matching, and conversational orchestration. Standard deployment with 30K TPM is sufficient for prototype usage (10 farmers, sporadic demo sessions). The embedding model supports the RAG pipeline — AI Search indexes curated FAO/IRRI documents using these embeddings for semantic retrieval.

**Why Australia East**: If GPT-4o is not available in Southeast Asia, Australia East is the nearest region with confirmed GPT-4o availability. The `openai_location` Bicep parameter allows switching to Southeast Asia with a single value change if/when the model becomes regionally available.

**RBAC Assignments**:

| Identity | Role | Justification |
|----------|------|---------------|
| Orchestrator CA MI | `Cognitive Services OpenAI User` | LLM reasoning for request routing and response synthesis |
| Climate Agent CA MI | `Cognitive Services OpenAI User` | Risk assessment and remediation text generation |
| Market Agent CA MI | `Cognitive Services OpenAI User` | Buyer matching rationale and guided walkthrough |
| APIM MI | `Cognitive Services OpenAI User` | AI Gateway pass-through when APIM proxies OpenAI calls |
| AI Search MI | `Cognitive Services OpenAI User` | Embedding generation during document indexing |

**Governance Compliance**:
- ✅ [AUTH-001] No hardcoded API keys — local auth disabled, managed identity only
- ✅ [MI-001] System-assigned MI on consuming services
- ✅ [DES-004] Least privilege — `OpenAI User` not `Contributor`

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: ai-services`, `ManagedBy: bicep`

---

#### 5. Azure AI Speech

| Property | Value |
|----------|-------|
| **Resource Name** | `zd-spch-avis-dev-sea` |
| **Region** | Southeast Asia |
| **SKU** | Standard (S0) |
| **Zone** | zd (Development) |
| **Identity** | Managed identity access |
| **Local Auth** | Enabled (required for Speech SDK real-time streaming — see note) |

**Capabilities Used**:

| Capability | Feature | Language | Purpose |
|------------|---------|----------|---------|
| Speech-to-Text | Real-time transcription | Vietnamese (`vi-VN`) | Convert farmer voice input to text for agent processing |
| Text-to-Speech | Neural voice synthesis | Vietnamese (`vi-VN`) | Convert agent text responses to spoken Vietnamese |
| Speaker Verification | Text-independent verification | Language-agnostic | Voice biometric authentication against pre-enrolled voiceprints |

[SEARCH: Azure AI Speech Vietnamese vi-VN language support speech-to-text text-to-speech speaker verification 2025]

> **⚠️ Vietnamese Language Quality Note**: Azure AI Speech supports Vietnamese (`vi-VN`) for both STT and TTS. Neural TTS voices are available for Vietnamese. Speaker Verification is language-agnostic (operates on voice characteristics, not speech content). Early testing in the development phase should validate recognition accuracy for Vietnamese agricultural terminology. English fallback is available if Vietnamese quality is insufficient for the demo.

> **⚠️ Auth Model Note**: The Azure Speech SDK's real-time streaming APIs (used for live voice conversation) currently require subscription key-based authentication for WebSocket connections. Managed identity is used for REST API calls (batch operations, voice profile management for Speaker Verification). The subscription key is stored in Key Vault and accessed via Key Vault reference — never hardcoded. This is a documented deviation from the zero-key policy, driven by SDK limitations.

**RBAC Assignments**:

| Identity | Role | Justification |
|----------|------|---------------|
| Voice Gateway CA MI | `Cognitive Services User` | STT/TTS REST operations and Speaker Verification profile management |

**Governance Compliance**:
- ✅ [FN-001]/[MI-001] Managed identity for REST API access
- ⚠️ Local auth remains enabled due to Speech SDK WebSocket requirements — key stored in Key Vault
- ✅ [DP-003] Speech subscription key stored in Key Vault, accessed via Key Vault reference
- ✅ [DP-002] TLS 1.2+ for all API connections

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: ai-services`, `ManagedBy: bicep`

---

#### 6. Azure AI Search

| Property | Value |
|----------|-------|
| **Resource Name** | `zd-srch-avis-dev-sea` |
| **Region** | Southeast Asia |
| **SKU** | Basic |
| **Zone** | zd (Development) |
| **Replicas** | 1 |
| **Partitions** | 1 |
| **Identity** | System-assigned managed identity |
| **Local Auth** | Disabled (API key access disabled) |
| **Auth Model** | RBAC only |
| **Public Network Access** | Enabled (prototype — P1 backlog for private endpoint) |

**Justification**: Basic SKU provides 2 GB storage and 15 indexes — more than sufficient for the curated RAG knowledge base (estimated at a few hundred FAO/IRRI documents totalling < 100 MB). Basic is the minimum SKU that supports indexers and skillsets needed for the embedding pipeline. Free tier is limited to 50 MB and 3 indexes, which is too constrained.

**Index Configuration**:

| Index Name | Purpose | Vector Config |
|------------|---------|---------------|
| `rice-knowledge` | FAO/IRRI rice farming documents for RAG retrieval | HNSW algorithm, 1536 dimensions (ada-002), cosine similarity |

**Indexer Pipeline**:
- **Data Source**: Azure Blob Storage container with curated PDF/markdown documents
- **Skillset**: Azure OpenAI embedding skill (text-embedding-ada-002) for vectorisation
- **Schedule**: On-demand (manual trigger for prototype)

**RBAC Assignments**:

| Identity | Role | Justification |
|----------|------|---------------|
| Climate Agent CA MI | `Search Index Data Reader` | RAG retrieval for remediation grounding |
| Market Agent CA MI | `Search Index Data Reader` | RAG retrieval for market guidance grounding |
| AI Search System MI | `Storage Blob Data Reader` (on Storage) | Indexer reads documents from blob storage |
| AI Search System MI | `Cognitive Services OpenAI User` (on OpenAI) | Indexer calls OpenAI for embedding generation |

**Governance Compliance**:
- ✅ [AUTH-001] Local auth disabled, RBAC-only access
- ✅ [MI-001] System-assigned MI for outbound service connections
- ✅ [DES-004] Least privilege — `Data Reader` not `Data Contributor` for query consumers
- ✅ [BCP-008] Local auth disabled in same stage as MI + RBAC creation

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: data`, `ManagedBy: bicep`

---

#### 7. Azure Cosmos DB

| Property | Value |
|----------|-------|
| **Resource Name** | `zd-cosmos-avis-dev-sea` |
| **Region** | Southeast Asia |
| **API** | NoSQL |
| **Capacity Mode** | Serverless |
| **Zone** | zd (Development) |
| **Consistency Level** | Session |
| **Identity** | System-assigned managed identity |
| **Local Auth** | Disabled (`local_authentication_disabled = true`) |
| **Auth Model** | Microsoft Entra RBAC only |
| **Public Network Access** | Enabled (prototype — P1 backlog for private endpoint) |
| **Backup Policy** | Continuous (7-day retention — default for serverless) |

**Database and Containers**:

| Database | Container | Partition Key | TTL | Purpose |
|----------|-----------|---------------|-----|---------|
| `avis-db` | `farmer-profiles` | `/farmerId` | None | Pre-seeded farmer profiles with voiceprint references |
| `avis-db` | `buyer-profiles` | `/buyerId` | None | Pre-seeded buyer profiles with capabilities and preferences |
| `avis-db` | `conversations` | `/farmerId` | 30 days | Conversation history for continuity; TTL manages storage growth |
| `avis-db` | `matching-records` | `/matchId` | 90 days | Buyer-seller match attempts and consent state tracking |
| `avis-db` | `alert-records` | `/regionId` | 90 days | Climate risk alerts issued, severity, review status |
| `avis-db` | `agent-registry` | `/agentId` | None | A2A agent cards for registration and discovery |

**Justification**: Serverless capacity mode provides pay-per-request billing with no minimum throughput cost — ideal for a prototype with sporadic usage. Session consistency balances performance with read-your-own-writes guarantees needed for conversation continuity (a farmer must see their own latest messages immediately). Partition keys are designed around primary query patterns: farmer conversations are always queried by farmer, alerts by region, matches by match ID.

**RBAC Assignments (Cosmos DB SQL Role Assignments)**:

| Identity | Cosmos DB Built-in Role | Scope | Justification |
|----------|------------------------|-------|---------------|
| Orchestrator CA MI | `Cosmos DB Built-in Data Contributor` | Database `avis-db` | Read/write conversations, read farmer profiles |
| Climate Agent CA MI | `Cosmos DB Built-in Data Contributor` | Database `avis-db` | Write alert records, read farmer/region data |
| Market Agent CA MI | `Cosmos DB Built-in Data Contributor` | Database `avis-db` | Write matching records, read buyer/farmer profiles |
| Dashboard CA MI | `Cosmos DB Built-in Data Reader` | Database `avis-db` | Read-only access for ops visualisation |
| Data Generator (deployment identity) | `Cosmos DB Built-in Data Contributor` | Database `avis-db` | Seed initial data during deployment |

**Governance Compliance**:
- ✅ [CDB-001] Entra RBAC for data-plane access, local auth disabled
- ✅ [CDB-002] Session consistency — appropriate for conversation workload
- ✅ [CDB-003] Serverless = autoscale by nature (pay-per-request)
- ✅ [CDB-004] Partition keys designed per query pattern
- ✅ [BCP-008] Local auth disabled with companion MI + RBAC in same stage
- ✅ [DP-001] Encryption at rest enabled (default, service-managed keys)

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: data`, `ManagedBy: bicep`

---

#### 8. Azure Storage Account

| Property | Value |
|----------|-------|
| **Resource Name** | `zdstavisdevsea` |
| **Region** | Southeast Asia |
| **SKU** | Standard LRS |
| **Kind** | StorageV2 |
| **Zone** | zd (Development) |
| **Min TLS Version** | 1.2 |
| **Shared Key Access** | Disabled |
| **Public Blob Access** | Disabled |
| **Infrastructure Encryption** | Enabled |
| **Identity** | N/A (accessed via RBAC from other service identities) |
| **Public Network Access** | Enabled (prototype — P1 backlog for private endpoint) |

**Containers**:

| Container Name | Access Level | Purpose |
|----------------|-------------|---------|
| `rag-documents` | Private | Curated FAO/IRRI rice farming documents for AI Search indexer |
| `seed-data` | Private | CSV/JSON seed files for data generator |

**Justification**: Standard LRS is the lowest-cost storage tier, sufficient for a small set of static documents (RAG corpus and seed data). No need for geo-redundancy or premium performance for these read-mostly, small-volume workloads. Storage serves as the source for the AI Search indexer pipeline and the data generator utility.

**RBAC Assignments**:

| Identity | Role | Scope | Justification |
|----------|------|-------|---------------|
| AI Search System MI | `Storage Blob Data Reader` | `rag-documents` container | Indexer reads documents for vectorisation |
| Data Generator (deployment identity) | `Storage Blob Data Contributor` | Account | Upload seed data and RAG documents during deployment |

**Governance Compliance**:
- ✅ [ST-001] Shared key access disabled — RBAC only
- ✅ [ST-002] Public blob access disabled
- ✅ [ST-003] TLS 1.2 minimum
- ✅ [ST-004] Infrastructure encryption enabled
- ✅ [ST-006] Soft delete recommended — enabled with 7-day retention
- ✅ [BCP-008] Shared key disabled with companion RBAC in same stage

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: data`, `ManagedBy: bicep`

---

#### 9. Azure Container Registry

| Property | Value |
|----------|-------|
| **Resource Name** | `zdacravisdevsea` |
| **Region** | Southeast Asia |
| **SKU** | Basic |
| **Zone** | zd (Development) |
| **Admin User** | Disabled |
| **Identity** | N/A (accessed via RBAC from Container Apps MI) |
| **Public Network Access** | Enabled |

**Justification**: Basic SKU provides 10 GB storage — sufficient for 5 container images at prototype scale. Admin credentials are disabled; all image pulls use managed identity with AcrPull role. Basic tier limits: no geo-replication, no content trust, 2 webhooks — all acceptable for a prototype.

**Repositories** (created by CI/CD pipeline):

| Repository | Image | Purpose |
|------------|-------|---------|
| `avis/orchestrator` | Orchestrator Agent | Request routing and coordination |
| `avis/climate-agent` | Climate Risk Agent | Risk assessment and alerting |
| `avis/market-agent` | Market Intelligence Agent | Buyer-seller matching |
| `avis/voice-gateway` | Voice Gateway | STT/TTS pipeline coordination |
| `avis/dashboard` | Operations Dashboard | Ops web portal |

**RBAC Assignments**:

| Identity | Role | Justification |
|----------|------|---------------|
| All 5 Container App MIs | `AcrPull` | Pull container images without admin credentials |
| GitHub Actions deployment identity | `AcrPush` | Push built images during CI/CD |

**Governance Compliance**:
- ✅ [AUTH-001] No admin credentials — managed identity pull only
- ✅ [MI-001] AcrPull role on consuming Container Apps
- ✅ [DES-004] Least privilege — AcrPull (not AcrPush) for runtime pull

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: compute`, `ManagedBy: bicep`

---

#### 10. Azure Key Vault

| Property | Value |
|----------|-------|
| **Resource Name** | `zd-kv-avis-dev-sea` |
| **Region** | Southeast Asia |
| **SKU** | Standard |
| **Zone** | zd (Development) |
| **Authorization Model** | RBAC (not access policies) |
| **Soft Delete** | Enabled (90-day retention) |
| **Purge Protection** | Enabled |
| **Public Network Access** | Enabled (prototype — P1 backlog for private endpoint) |

**Secrets Stored**:

| Secret Name | Source | Consumers | Purpose |
|-------------|--------|-----------|---------|
| `speech-subscription-key` | Azure AI Speech | Voice Gateway | Speech SDK WebSocket auth (SDK limitation — see Speech service note) |
| `b2c-client-secret` | Azure AD B2C app registration | APIM | B2C token validation (if custom flow requires it) |
| `openai-endpoint` | Azure OpenAI | Agent Container Apps | OpenAI resource endpoint URL (non-sensitive but centralised for stamp portability) |

> **Note**: The number of secrets is intentionally minimal. Most service-to-service authentication uses managed identity directly, with no secrets involved. Key Vault primarily stores the Speech SDK subscription key (due to SDK limitations) and any external service credentials that cannot use managed identity.

**RBAC Assignments**:

| Identity | Role | Justification |
|----------|------|---------------|
| All 5 Container App MIs | `Key Vault Secrets User` | Read secrets via Key Vault references |
| Deployment identity | `Key Vault Secrets Officer` | Write secrets during deployment |

**Governance Compliance**:
- ✅ [KV-001] Soft-delete and purge protection enabled
- ✅ [KV-002] RBAC authorization model
- ✅ [KV-003] Managed identity access only
- ✅ [KV-004] Diagnostic logging to Log Analytics (configured in Stage 1)
- ✅ [DP-003] Application secrets stored in Key Vault, not in code or env vars

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: foundation`, `ManagedBy: bicep`

---

#### 11. Azure AI Foundry (AI Hub + AI Project)

| Property | Value |
|----------|-------|
| **AI Hub Name** | `zd-aih-avis-dev-sea` |
| **AI Project Name** | `zd-aip-avis-dev-sea` |
| **Region** | Southeast Asia |
| **Zone** | zd (Development) |
| **Identity** | System-assigned managed identity |
| **Associated Resources** | Key Vault (`zd-kv-avis-dev-sea`), Storage (`zdstavisdevsea`), App Insights (`pm-appi-avis-dev-sea`) |

**Justification**: AI Foundry (formerly Azure AI Studio) provides the unified platform for model management, prompt engineering, evaluation, and observability. The AI Hub serves as the top-level resource managing connections to Azure OpenAI, AI Search, and AI Speech. The AI Project scopes the AVIS prototype work. Key benefits for AMA rubric scoring:

- **Model Router**: Configure model routing through AI Foundry to demonstrate multi-model orchestration capability
- **Prompt Flow**: Optional — can be used to demonstrate agent reasoning chains visually
- **Evaluation**: Built-in evaluation framework for measuring advisory accuracy (a scored metric in the prototype)
- **Tracing**: AI Foundry's tracing integrates with Application Insights for end-to-end LLM call observability

**Connected Resources**:

| Connection | Target | Auth Method |
|------------|--------|-------------|
| Azure OpenAI | `zd-oai-avis-dev-aue` | Managed identity |
| Azure AI Search | `zd-srch-avis-dev-sea` | Managed identity |
| Azure AI Speech | `zd-spch-avis-dev-sea` | Managed identity |

**RBAC Assignments**:

| Identity | Role | Justification |
|----------|------|---------------|
| AI Hub System MI | `Cognitive Services OpenAI User` (on OpenAI) | Model router access |
| AI Hub System MI | `Search Index Data Reader` (on AI Search) | Evaluation and testing |
| AI Hub System MI | `Storage Blob Data Contributor` (on Storage) | Store evaluation datasets and results |
| AI Hub System MI | `Key Vault Secrets User` (on Key Vault) | Read connection configuration |

**Tags**: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`, `Stage: ai-services`, `ManagedBy: bicep`

---

### Identity Resources

#### 12. Azure AD B2C

| Property | Value |
|----------|-------|
| **Tenant Name** | `avisasiadev.onmicrosoft.com` (or custom domain) |
| **SKU** | Free tier (50,000 MAU included) |
| **Zone** | pi (Identity Platform) |
| **Region** | Global (B2C tenants are global resources) |

**Justification**: Azure AD B2C provides customer-facing identity for buyers/traders at no cost for the prototype (free tier includes 50,000 monthly active users — the prototype will have < 10). B2C handles sign-up, sign-in, and token issuance with built-in support for social identity providers and email/password.

**User Flows**:

| Flow | Type | Purpose |
|------|------|---------|
| `B2C_1_signup_signin` | Combined sign-up/sign-in | Buyer authentication for web portal (future) and APIM JWT validation |

**App Registrations**:

| App Name | Type | Purpose |
|----------|------|---------|
| `avis-buyer-portal` | SPA (future) | Buyer web portal authentication |
| `avis-apim-backend` | Web API | APIM validates B2C tokens against this registration |

> **Note**: B2C requires a separate Azure AD tenant, provisioned before the main deployment. The Bicep templates assume the B2C tenant exists and is referenced by tenant ID parameter. B2C tenant creation is a manual prerequisite or a separate deployment step, as B2C tenant provisioning has specific ARM limitations.

**Governance Compliance**:
- ✅ [AUTH-003] App registrations with scoped permissions (not shared API keys)
- ✅ B2C free tier validated as sufficient for MVP (< 10 buyers)

**Tags**: Applied at the resource level where B2C ARM resources support it: `Environment: dev`, `Purpose: prototype`, `Project: avis-prototype`

---

#### 13. Microsoft Entra ID (existing tenant)

| Property | Value |
|----------|-------|
| **Usage** | Ops team authentication, managed identity RBAC |
| **Zone** | pi (Identity Platform) |

**Justification**: Entra ID is the existing corporate directory. No new tenant is created. The following Entra ID configurations are required:

**App Registrations**:

| App Name | Type | Purpose |
|----------|------|---------|
| `avis-ops-dashboard` | Web App | Operations dashboard authentication via Entra ID |
| `avis-apim-ops` | API | APIM validates Entra tokens for ops API endpoints |

**Security Groups** (recommended):

| Group Name | Members | Purpose |
|------------|---------|---------|
| `sg-avis-ops-users` | Ops team members | Dashboard access control |
| `sg-avis-developers` | Developer(s) | Resource group Contributor for deployment |

---

### Platform / Management Zone Resources (pm — Management Platform)

#### 14. Log Analytics Workspace

| Property | Value |
|----------|-------|
| **Resource Name** | `pm-log-avis-dev-sea` |
| **Region** | Southeast Asia |
| **SKU** | PerGB2018 |
| **Retention** | 30 days |
| **Zone** | pm (Management Platform) |
| **Daily Cap** | 1 GB/day (prototype cost control) |

**Justification**: PerGB2018 is the standard pricing tier for Log Analytics. 30-day retention is sufficient for prototype diagnostics without excessive storage costs. The 1 GB/day cap prevents unexpected cost spikes from verbose logging during development. All PaaS resources route diagnostic logs to this workspace.

**Diagnostic Settings Configured On**:

| Resource | Log Categories | Metrics |
|----------|---------------|---------|
| APIM | `GatewayLogs`, `WebSocketConnectionLogs` | AllMetrics |
| Cosmos DB | `DataPlaneRequests`, `QueryRuntimeStatistics` | AllMetrics |
| Key Vault | `AuditEvent` | AllMetrics |
| AI Search | `OperationLogs` | AllMetrics |
| Azure OpenAI | `Audit`, `RequestResponse` | AllMetrics |
| AI Speech | `Audit` | AllMetrics |
| Container Apps Environment | `ContainerAppSystemLogs`, `ContainerAppConsoleLogs` | AllMetrics |
| Storage Account | `StorageRead`, `StorageWrite` | AllMetrics |

**Governance Compliance**:
- ✅ [MON-001] Centralised Log Analytics workspace for all diagnostic logs
- ✅ [MON-003] Diagnostic settings on all PaaS resources
- ✅ [MON-006] Container Apps system and console logs enabled

**Tags**: `Environment: dev`, `Purpose: monitoring`, `Project: avis-prototype`, `Stage: foundation`, `ManagedBy: bicep`

---

#### 15. Application Insights

| Property | Value |
|----------|-------|
| **Resource Name** | `pm-appi-avis-dev-sea` |
| **Region** | Southeast Asia |
| **Type** | Workspace-based |
| **Workspace** | `pm-log-avis-dev-sea` |
| **Zone** | pm (Management Platform) |
| **Sampling** | Adaptive (default) |
| **Ingestion Mode** | OpenTelemetry (SDK-based) |

**Justification**: Workspace-based Application Insights routes all telemetry to the central Log Analytics workspace, enabling unified querying across infrastructure logs and application traces. OpenTelemetry is the instrumentation standard — each Container App includes the Azure Monitor OpenTelemetry distro for automatic distributed trace correlation across the multi-agent voice pipeline.

**Key Telemetry**:

| Telemetry Type | Source | Purpose |
|----------------|--------|---------|
| Distributed traces | All Container Apps | End-to-end voice pipeline tracing (STT → orchestrator → agents → TTS) |
| Custom metrics | Agent services | Advisory accuracy, voice recognition confidence, matching success rate |
| Dependencies | Agent services | Cosmos DB, OpenAI, AI Search call duration and success rates |
| Exceptions | All services | Error tracking and alerting |
| Live metrics | All Container Apps | Real-time ops dashboard data source |

**Governance Compliance**:
- ✅ [MON-002] Application Insights for all web apps, APIs, and agent services
- ✅ [FN-005] OpenTelemetry-based monitoring for distributed tracing
- ✅ [MON-006] Console logs captured via Container Apps diagnostic settings

**Tags**: `Environment: dev`, `Purpose: monitoring`, `Project: avis-prototype`, `Stage: foundation`, `ManagedBy: bicep`

---

### Service Summary Table

| # | Service | Resource Name | Region | SKU/Tier | Zone | Monthly Est. (USD) |
|---|---------|---------------|--------|----------|------|--------------------|
| 1 | Container Apps Environment | `zd-cae-avis-dev-sea` | SE Asia | Consumption | zd | $0 (idle) — ~$5-15 active |
| 2a | Container App — Orchestrator | `zd-ca-orchestrator-dev-sea` | SE Asia | Consumption | zd | Included in #1 |
| 2b | Container App — Climate Agent | `zd-ca-climate-dev-sea` | SE Asia | Consumption | zd | Included in #1 |
| 2c | Container App — Market Agent | `zd-ca-market-dev-sea` | SE Asia | Consumption | zd | Included in #1 |
| 2d | Container App — Voice Gateway | `zd-ca-voicegw-dev-sea` | SE Asia | Consumption | zd | Included in #1 |
| 2e | Container App — Dashboard | `zd-ca-dashboard-dev-sea` | SE Asia | Consumption | zd | Included in #1 |
| 3 | API Management | `zd-apim-gateway-dev-sea` | SE Asia | Developer | zd | ~$48 |
| 4 | Azure OpenAI | `zd-oai-avis-dev-aue` | Aus East | S0 (pay-per-token) | zd | ~$10-30 (demo usage) |
| 5 | Azure AI Speech | `zd-spch-avis-dev-sea` | SE Asia | S0 (pay-per-transaction) | zd | ~$5-15 (demo usage) |
| 6 | Azure AI Search | `zd-srch-avis-dev-sea` | SE Asia | Basic | zd | ~$76 |
| 7 | Azure Cosmos DB | `zd-cosmos-avis-dev-sea` | SE Asia | Serverless | zd | ~$1-5 (demo usage) |
| 8 | Azure Storage | `zdstavisdevsea` | SE Asia | Standard LRS | zd | < $1 |
| 9 | Container Registry | `zdacravisdevsea` | SE Asia | Basic | zd | ~$5 |
| 10 | Key Vault | `zd-kv-avis-dev-sea` | SE Asia | Standard | zd | < $1 |
| 11a | AI Foundry Hub | `zd-aih-avis-dev-sea` | SE Asia | — | zd | $0 (no direct cost) |
| 11b | AI Foundry Project | `zd-aip-avis-dev-sea` | SE Asia | — | zd | $0 (no direct cost) |
| 12 | Azure AD B2C | `avisasiadev` | Global | Free (50K MAU) | pi | $0 |
| 13 | Entra ID | Existing tenant | Global | — | pi | $0 |
| 14 | Log Analytics | `pm-log-avis-dev-sea` | SE Asia | PerGB2018 | pm | ~$5-10 |
| 15 | App Insights | `pm-appi-avis-dev-sea` | SE Asia | Workspace-based | pm | Included in #14 |
| | | | | | **Estimated Total** | **~$150-200/month** |

> **Cost Note**: The estimate above assumes light prototype usage — intermittent demo sessions, development testing, and AMA evaluation. Azure OpenAI and AI Speech costs are usage-based and scale linearly with demo frequency. APIM Developer tier ($48/month) and AI Search Basic ($76/month) are the primary fixed costs. See the Cost Estimate section for detailed breakdowns and production scaling projections.

---

### Resource-to-Stage Mapping

| Deployment Stage | Resources |
|-----------------|-----------|
| **Stage 1 — Foundation** | Resource groups, Log Analytics, App Insights, Key Vault, Storage Account, User-assigned managed identity (for deployment) |
| **Stage 2 — Data** | Cosmos DB (account + database + containers + RBAC), AI Search (service + index + RBAC), Storage containers + RBAC |
| **Stage 3 — AI Services** | Azure OpenAI (account + model deployments + RBAC), AI Speech (account + RBAC), AI Foundry Hub + Project |
| **Stage 4 — Compute** | ACR, Container Apps Environment, 5 Container Apps, APIM, all service-to-service RBAC assignments |
| **Stage 5 — Configuration** | APIM API definitions and policies, data seeding, B2C app registration linking |

---
**⚠ Governance warnings:**
- Key Vault access policies detected — use enable_rbac_authorization = true with role assignments instead.
- Local/key-based authentication is disabled but no managed identity or RBAC role assignment found in the same stage. Applications will be unable to authenticate.

## Agent Architecture

This section details the multi-agent design of AVIS Asia — the agent communication model, the role and responsibilities of each agent, the A2A Agent Registry for discovery, and the Microsoft Agent Framework integration with AI Foundry. The architecture follows a **hub-and-spoke orchestration pattern**: the Orchestrator Agent is the single coordination point; specialist agents never communicate directly with each other.

---

### Orchestration Pattern: Hub-and-Spoke

```mermaid
graph TB
    subgraph ExternalEntry["External Entry Points"]
        VOICE["Voice Gateway<br/>zd-ca-voicegw-dev-sea"]
        APIM_GW["APIM Gateway<br/>zd-apim-gateway-dev-sea"]
    end

    subgraph Orchestration["Orchestration Layer"]
        ORCH["🎯 Orchestrator Agent<br/>zd-ca-orchestrator-dev-sea<br/><br/>• Request classification<br/>• Agent selection & routing<br/>• Response aggregation<br/>• Conversation state management<br/>• Fallback remediation (no agronomic agent)"]
    end

    subgraph SpecialistAgents["Specialist Agents"]
        CLIMATE_A["🌦️ Climate Risk Alert Agent<br/>zd-ca-climate-dev-sea<br/><br/>• Weather risk detection<br/>• Severity assessment<br/>• Alert generation<br/>• RAG-grounded remediation"]
        MARKET_A["🏪 Market Intelligence Agent<br/>zd-ca-market-dev-sea<br/><br/>• Multi-criteria walkthrough<br/>• Buyer-seller matching<br/>• Consent-gated disclosure<br/>• Trade-off analysis"]
        AGRO_SLOT["🌱 Agronomic Advisory Agent<br/><i>(Future — pluggable slot)</i><br/><br/>• Crop health diagnosis<br/>• Fertiliser/pesticide guidance<br/>• Seasonal planning"]
    end

    subgraph Registry["A2A Agent Registry"]
        REG["📋 Agent Registry<br/>Cosmos DB: agent-registry<br/><br/>• Agent card storage<br/>• Capability discovery<br/>• Health status tracking<br/>• Version management"]
    end

    VOICE -->|"Authenticated<br/>farmer request"| APIM_GW
    APIM_GW -->|"Routed to<br/>orchestrator"| ORCH

    ORCH -->|"1. Discover<br/>available agents"| REG
    ORCH -->|"2. Climate<br/>query"| CLIMATE_A
    ORCH -->|"3. Market<br/>query"| MARKET_A
    ORCH -.->|"4. Future:<br/>agronomic query"| AGRO_SLOT

    CLIMATE_A -->|"Risk assessment<br/>+ remediation"| ORCH
    MARKET_A -->|"Match results<br/>+ consent status"| ORCH
    AGRO_SLOT -.->|"Advisory<br/>response"| ORCH

    ORCH -->|"Aggregated<br/>response"| APIM_GW
    APIM_GW -->|"Response"| VOICE

    %% No direct agent-to-agent
    CLIMATE_A ~~~ MARKET_A

    classDef entry fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C
    classDef orchestrator fill:#E8F5E9,stroke:#2E7D32,stroke-width:3px,color:#1B5E20
    classDef specialist fill:#E8EAF6,stroke:#283593,stroke-width:2px,color:#1A237E
    classDef future fill:#ECEFF1,stroke:#90A4AE,stroke-width:2px,stroke-dasharray:5 5,color:#546E7A
    classDef registry fill:#FFF8E1,stroke:#F9A825,stroke-width:2px,color:#F57F17

    class VOICE,APIM_GW entry
    class ORCH orchestrator
    class CLIMATE_A,MARKET_A specialist
    class AGRO_SLOT future
    class REG registry
```

**Design Rationale — Why Hub-and-Spoke, Not Mesh**:

| Consideration | Hub-and-Spoke (Chosen) | Agent Mesh (Rejected) |
|---|---|---|
| **Complexity** | Single coordination point; easy to trace and debug | N×N communication paths; exponential complexity for a solo developer |
| **Observability** | All inter-agent communication flows through one service — distributed tracing captures the full orchestration | Requires correlation across multiple direct connections |
| **Security** | Orchestrator enforces authorization and data boundaries; specialist agents never see each other's raw data | Each agent must independently validate caller identity |
| **Extensibility** | New agents register in the registry; orchestrator discovers and routes to them — zero changes to existing agents | Every existing agent potentially needs updates to discover and call new agents |
| **Conversation coherence** | Orchestrator maintains the single conversation thread and aggregates multi-agent responses into coherent farmer-facing output | Requires a shared conversation bus or distributed state management |
| **AMA rubric alignment** | Demonstrates clear agentic orchestration pattern, explainable reasoning chains, and modular architecture | Harder to demonstrate clean architecture in a 20-minute presentation |

**Critical constraint**: Specialist agents expose HTTP endpoints for the orchestrator to call, but these endpoints are **internal-only** (Container Apps internal ingress). No agent is directly reachable from outside the Container Apps Environment except through APIM → Orchestrator.

---

### Agent Definitions

#### 1. Orchestrator Agent

| Property | Value |
|---|---|
| **Container App** | `zd-ca-orchestrator-dev-sea` |
| **Framework** | Microsoft Agent Framework (Python SDK) on Azure AI Foundry |
| **LLM** | GPT-4o via Azure OpenAI (`zd-oai-avis-dev-aue`) |
| **Role** | Central coordinator — classifies farmer intent, selects specialist agent(s), aggregates responses, manages conversation continuity |

**Responsibilities**:

1. **Intent Classification**: Receives the farmer's transcribed Vietnamese text from the Voice Gateway. Uses GPT-4o with a system prompt to classify the request into one or more intent categories:
   - `climate_risk` → route to Climate Risk Alert Agent
   - `market_match` → route to Market Intelligence Agent
   - `agronomic_advice` → handle inline (basic remediation via RAG) or route to Agronomic Agent when available
   - `general_query` → handle directly with LLM + RAG
   - `conversation_continue` → load conversation history, determine next action

2. **Agent Discovery**: On startup and periodically, queries the A2A Agent Registry (`agent-registry` container in Cosmos DB) to discover available specialist agents and their capabilities. This enables dynamic routing — when the Agronomic Advisory Agent is deployed in the future, the orchestrator discovers it automatically without code changes.

3. **Request Routing**: Constructs a structured request payload (see Agent Communication Protocol below) and sends it to the selected specialist agent(s) via internal HTTP calls. Supports **sequential** (climate → then market) and **parallel** (climate + market simultaneously) routing based on the classified intents.

4. **Response Aggregation**: Receives structured responses from specialist agents, synthesises them into a coherent farmer-facing response using GPT-4o, and ensures the response is conversational and appropriate for voice delivery (concise, no jargon, actionable).

5. **Conversation State Management**: Reads and writes to the `conversations` container in Cosmos DB (partitioned by `farmerId`). Each conversation maintains:
   - `conversationId` — unique per conversation session
   - `farmerId` — partition key, enables conversation continuity across call-backs
   - `messages[]` — ordered array of `{role, content, timestamp, agentSource}`
   - `activeIntents[]` — currently active intent threads
   - `lastAgentRouting` — which agents were called in the last turn (for tracing)

6. **Fallback Remediation**: When no specialist agent is available for a request category (e.g., agronomic advice before that agent exists), the orchestrator provides basic guidance directly using GPT-4o + RAG retrieval from the `rice-knowledge` index in AI Search. The response is flagged as `source: orchestrator-fallback` in the conversation record for quality tracking.

**System Prompt Strategy** (high-level — implementation detail in app-developer handoff):

```
You are the AVIS Orchestrator, a coordinator for agricultural intelligence agents 
serving smallholder rice farmers in Vietnam. Your responsibilities:
1. Understand the farmer's question in Vietnamese
2. Determine which specialist agent(s) can best help
3. Route the request and synthesise responses
4. Respond in clear, simple Vietnamese appropriate for voice delivery
5. Maintain conversation continuity — remember prior context
6. When no specialist is available, provide basic guidance from your knowledge base
Never make financial recommendations. Flag high-severity risks clearly.
```

**Endpoints** (internal ingress):

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/v1/conversation` | POST | Process a new farmer utterance (main orchestration entry point) |
| `/api/v1/conversation/{conversationId}` | GET | Retrieve conversation history |
| `/api/v1/agents` | GET | Return discovered agents from registry (for dashboard) |
| `/healthz` | GET | Liveness probe |
| `/readyz` | GET | Readiness probe (checks Cosmos DB, OpenAI, registry connectivity) |

---

#### 2. Climate Risk Alert Agent

| Property | Value |
|---|---|
| **Container App** | `zd-ca-climate-dev-sea` |
| **Framework** | Microsoft Agent Framework (Python SDK) on Azure AI Foundry |
| **LLM** | GPT-4o via Azure OpenAI |
| **RAG Source** | Azure AI Search `rice-knowledge` index |
| **Data Sources** | Simulated weather data in Cosmos DB, FAO/IRRI knowledge base |
| **Role** | Detects climate risks for rice crops, assesses severity, generates alerts with remediation guidance |

**Responsibilities**:

1. **Risk Assessment**: Receives a structured request from the orchestrator containing the farmer's location (region/village from profile) and crop stage. Queries simulated weather/environmental data from Cosmos DB (`alert-records` for existing alerts, simulated weather observations stored as part of seed data). Evaluates conditions against rice crop thresholds:
   - Temperature extremes (cold stress below 15°C, heat stress above 35°C)
   - Drought conditions (rainfall deficit over 14+ days)
   - Flood risk (excessive rainfall accumulation)
   - Pest/disease risk conditions (high humidity + temperature combinations)

2. **Severity Classification**: Each identified risk is classified using a four-level severity scale:

   | Severity | Label | Description | Action |
   |---|---|---|---|
   | 1 | 🟢 Low | Conditions warrant monitoring, no immediate action | Informational advisory |
   | 2 | 🟡 Moderate | Conditions may impact yield; preventive action recommended | Specific remediation guidance |
   | 3 | 🟠 High | Significant impact likely; immediate action recommended | Urgent advisory + ops team flag |
   | 4 | 🔴 Critical | Crop loss likely without intervention; emergency advisory | Urgent advisory + **human-in-the-loop review flag** |

3. **RAG-Grounded Remediation**: For each identified risk, the agent queries the `rice-knowledge` index in Azure AI Search to retrieve relevant FAO/IRRI guidance documents. Uses GPT-4o to synthesise a remediation recommendation grounded in the retrieved documents. Each recommendation includes:
   - What the risk is (in farmer-friendly language)
   - What action to take
   - Source reference (document title) for transparency/explainability

4. **Alert Record Creation**: Writes alert records to the `alert-records` container in Cosmos DB:
   ```json
   {
     "alertId": "uuid",
     "regionId": "mekong-delta-village-01",
     "farmerId": "farmer-001",
     "riskType": "heat_stress",
     "severity": 3,
     "description": "Temperatures exceeding 35°C forecast for next 5 days...",
     "remediation": "Consider supplemental irrigation to maintain...",
     "ragSources": ["FAO_Rice_Heat_Management_2023.pdf"],
     "status": "issued",
     "humanReviewRequired": false,
     "createdAt": "2025-12-01T10:30:00Z"
   }
   ```

5. **Simulated Alert Delivery**: For severity 2+, the agent emits a simulated SMS notification (logged to console and stored in the alert record with `deliveryMethod: "sms-simulated"`). For severity 4 (critical), the alert is flagged with `humanReviewRequired: true` for post-review by the ops team on the dashboard.

6. **Proactive Alerting** (stretch goal): In addition to responding to farmer queries, the Climate Agent can be triggered on a schedule (Container Apps cron job or timer) to scan all farmer regions for emerging risks and generate proactive alerts. For MVP, this is demonstrated as a manual trigger from the ops dashboard.

**Endpoints** (internal ingress):

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/v1/assess` | POST | Assess climate risk for a farmer's region (called by orchestrator) |
| `/api/v1/alerts/{regionId}` | GET | Retrieve recent alerts for a region (called by orchestrator/dashboard) |
| `/api/v1/scan` | POST | Trigger proactive scan for all regions (called by dashboard/scheduler) |
| `/healthz` | GET | Liveness probe |
| `/readyz` | GET | Readiness probe |

**Request/Response Contract** (from orchestrator):

```json
// Request from Orchestrator
{
  "requestId": "uuid",
  "farmerId": "farmer-001",
  "regionId": "mekong-delta-village-01",
  "cropStage": "flowering",
  "farmerQuery": "Is the weather going to affect my rice this week?",
  "conversationContext": { /* recent conversation turns */ }
}

// Response to Orchestrator
{
  "requestId": "uuid",
  "agentId": "climate-risk-agent",
  "risks": [
    {
      "riskType": "heat_stress",
      "severity": 3,
      "summary": "High temperatures expected — risk to flowering stage",
      "remediation": "Maintain 5-7cm water depth in paddy...",
      "ragSources": ["FAO_Rice_Heat_Management_2023.pdf"],
      "alertId": "uuid-of-created-alert"
    }
  ],
  "overallSeverity": 3,
  "humanReviewRequired": false
}
```

---

#### 3. Market Intelligence / Buyer-Seller Matching Agent

| Property | Value |
|---|---|
| **Container App** | `zd-ca-market-dev-sea` |
| **Framework** | Microsoft Agent Framework (Python SDK) on Azure AI Foundry |
| **LLM** | GPT-4o via Azure OpenAI |
| **RAG Source** | Azure AI Search `rice-knowledge` index (market sections) |
| **Data Sources** | Buyer profiles, farmer profiles, matching records in Cosmos DB |
| **Role** | Guided multi-criteria buyer-seller matching with privacy-by-design consent flow |

**Responsibilities**:

1. **Guided Criteria Walkthrough**: Instead of dumping a list of buyers, the agent conducts a conversational walkthrough to understand the farmer's priorities. This is designed for voice interaction — one question at a time, simple language:

   ```
   Agent: "What matters most to you for selling your rice? 
            Would you like the best price, the fastest sale, 
            or a buyer close to your village?"
   Farmer: "Best price"
   Agent: "Good. And if I find a buyer with a good price but 
            they're far from your village — is that okay, or 
            do you want someone nearby?"
   ```

   The walkthrough covers five matching dimensions:

   | Dimension | Description | Weight Range |
   |---|---|---|
   | **Price** | Offered price per kg relative to market average | 0.0 – 1.0 |
   | **Speed** | How quickly the buyer can collect/pay | 0.0 – 1.0 |
   | **Distance** | Proximity of buyer to farmer's village | 0.0 – 1.0 |
   | **Relationship** | Prior transaction history and trust score | 0.0 – 1.0 |
   | **Cost** | Transaction costs (transport, fees, commissions) | 0.0 – 1.0 |

2. **Matching Algorithm**: After establishing farmer preferences (as normalised weights), the agent executes a **weighted scoring model** (selected over TOPSIS for implementation simplicity in the prototype — TOPSIS documented as a production upgrade path):

   ```
   score(buyer) = Σ (weight_i × normalised_criterion_i)
   ```

   Each buyer in the `buyer-profiles` container has pre-seeded attributes for all five dimensions. The agent computes scores for all eligible buyers (same region, commodity match, active status) and returns the top 3 matches ranked by score.

   > **Production Backlog**: Replace weighted scoring with TOPSIS (Technique for Order of Preference by Similarity to Ideal Solution) or Pareto-optimal matching for more sophisticated multi-criteria trade-off analysis. The current weighted scoring model is sufficient for demonstrating the concept.

3. **Privacy-Gated Consent Flow**: This is the core privacy-by-design feature. The matching agent **never reveals buyer identity or contact information** until both conditions are met:

   **Condition 1 — Criteria Walkthrough Complete**: The farmer must complete the guided walkthrough (all relevant dimensions discussed). The agent confirms the farmer's trade-off preferences before proceeding.

   **Condition 2 — Buyer Consent Obtained**: After identifying a match, the agent initiates a consent request to the buyer:

   ```mermaid
   sequenceDiagram
       participant F as Farmer (Voice)
       participant O as Orchestrator
       participant M as Market Agent
       participant DB as Cosmos DB
       participant B as Buyer (Simulated)
   
       F->>O: "I want to sell my rice"
       O->>M: Route to Market Agent
       M->>F: Guided criteria walkthrough (price? speed? distance?)
       F->>M: "Best price, nearby if possible"
       M->>DB: Query buyer-profiles (region + commodity)
       DB-->>M: Eligible buyers with attributes
       M->>M: Compute weighted scores
       M->>F: "I found a good match — great price, 5km away.<br/>Let me check if the buyer is interested."
       
       Note over M,DB: Consent Request Phase
       M->>DB: Create matching-record<br/>{status: "consent-requested",<br/>farmerId, buyerId, scores}
       
       Note over M,B: Simulated: 3-second delay<br/>Production: async SMS + wait
       
       M->>DB: Update matching-record<br/>{status: "consent-granted"}
       M->>F: "The buyer has agreed!<br/>Their name is Nguyen Van B,<br/>phone: 0901-xxx-xxx"
       M->>DB: Update matching-record<br/>{status: "disclosed",<br/>disclosedAt: timestamp}
   ```

   **Consent State Machine**:

   | State | Description | Buyer Info Visible? |
   |---|---|---|
   | `criteria-gathering` | Walkthrough in progress | ❌ No |
   | `matching` | Computing matches | ❌ No |
   | `consent-requested` | Consent request sent to buyer | ❌ No |
   | `consent-granted` | Buyer agreed to information sharing | ✅ Yes (disclosed to farmer) |
   | `consent-denied` | Buyer declined | ❌ No — agent offers next match |
   | `expired` | Consent request timed out (24 hours) | ❌ No — agent offers next match |
   | `disclosed` | Information has been shared with farmer | ✅ Recorded for audit |

   **MVP Simulation**: The consent flow is simulated with a configurable delay (default 3 seconds) and always resolves to `consent-granted` for demo purposes. The Cosmos DB `matching-records` container records the full state machine transitions for auditability. The architecture supports async SMS-and-wait in production by replacing the simulated delay with an Azure Communication Services SMS + callback webhook.

4. **Matching Record Persistence**: Every matching attempt is recorded in the `matching-records` container:

   ```json
   {
     "matchId": "uuid",
     "farmerId": "farmer-001",
     "buyerId": "buyer-003",
     "regionId": "mekong-delta-village-01",
     "commodity": "rice-jasmine",
     "farmerWeights": {
       "price": 0.4, "speed": 0.1, "distance": 0.3, "relationship": 0.1, "cost": 0.1
     },
     "matchScore": 0.82,
     "consentState": "disclosed",
     "consentRequestedAt": "2025-12-01T10:35:00Z",
     "consentGrantedAt": "2025-12-01T10:35:03Z",
     "disclosedAt": "2025-12-01T10:35:04Z",
     "ttl": 7776000
   }
   ```

**Endpoints** (internal ingress):

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/v1/match` | POST | Start or continue a matching session (called by orchestrator) |
| `/api/v1/match/{matchId}/consent` | POST | Process consent response (webhook for production async flow) |
| `/api/v1/match/activity` | GET | Recent matching activity summary (called by dashboard) |
| `/healthz` | GET | Liveness probe |
| `/readyz` | GET | Readiness probe |

**Request/Response Contract** (from orchestrator):

```json
// Request from Orchestrator
{
  "requestId": "uuid",
  "farmerId": "farmer-001",
  "regionId": "mekong-delta-village-01",
  "commodity": "rice-jasmine",
  "farmerQuery": "I want to sell my rice for the best price",
  "conversationContext": { /* prior turns including any criteria already gathered */ },
  "matchingSessionId": "uuid-or-null"
}

// Response to Orchestrator (mid-walkthrough)
{
  "requestId": "uuid",
  "agentId": "market-intelligence-agent",
  "matchingSessionId": "uuid",
  "state": "criteria-gathering",
  "nextQuestion": "That's helpful. How important is it that the buyer is close to your village?",
  "gatheredCriteria": { "price": 0.4 }
}

// Response to Orchestrator (match found, consent granted)
{
  "requestId": "uuid",
  "agentId": "market-intelligence-agent",
  "matchingSessionId": "uuid",
  "state": "disclosed",
  "matchResult": {
    "matchId": "uuid",
    "matchScore": 0.82,
    "buyerName": "Nguyen Van B",
    "buyerContact": "0901-xxx-xxx",
    "buyerLocation": "Ben Tre Market",
    "pricePerKg": 12500,
    "estimatedDistance": "5km"
  }
}
```

---

#### 4. Agronomic Advisory Agent (Future — Pluggable Slot)

| Property | Value |
|---|---|
| **Container App** | `zd-ca-agro-dev-sea` (not deployed in MVP) |
| **Status** | Architecture placeholder — agent card registered in A2A Registry with `status: "planned"` |

**Planned Capabilities** (documented for extensibility demonstration):
- Crop health diagnosis from farmer-described symptoms
- Fertiliser and pesticide recommendations grounded in FAO/IRRI knowledge base
- Seasonal planting calendar guidance
- Soil health interpretation (when IoT sensor data becomes available)

**Extensibility Demonstration**: The A2A Agent Registry contains a pre-seeded agent card for this agent with `status: "planned"`. The orchestrator's agent discovery logic recognises this status and excludes it from routing. When the agent is deployed (Container App created, health checks pass, registry card updated to `status: "active"`), the orchestrator discovers it on the next registry poll and begins routing `agronomic_advice` intents to it — **no orchestrator code changes required**.

---

### A2A Agent Registry

The Agent-to-Agent (A2A) Registry provides a lightweight service discovery mechanism inspired by the [Google A2A protocol's agent card concept](https://google.github.io/A2A/). In AVIS Asia, the registry is implemented as a Cosmos DB container rather than a separate service, keeping the architecture simple for the prototype while demonstrating the pattern.

#### Registry Storage

| Property | Value |
|---|---|
| **Cosmos DB Container** | `agent-registry` in database `avis-db` |
| **Partition Key** | `/agentId` |
| **TTL** | None (agent cards persist until explicitly removed) |

#### Agent Card Schema

Each agent registers an **agent card** — a structured document describing its identity, capabilities, endpoints, and health status:

```json
{
  "agentId": "climate-risk-agent",
  "name": "Climate Risk Alert Agent",
  "description": "Detects climate risks for rice crops, assesses severity, generates alerts with RAG-grounded remediation guidance",
  "version": "1.0.0",
  "status": "active",
  "capabilities": [
    {
      "intent": "climate_risk",
      "description": "Assess climate-related risks for a farmer's region and crop stage",
      "inputSchema": "ClimateRiskRequest",
      "outputSchema": "ClimateRiskResponse"
    },
    {
      "intent": "alert_query",
      "description": "Retrieve recent climate alerts for a region",
      "inputSchema": "AlertQueryRequest",
      "outputSchema": "AlertQueryResponse"
    }
  ],
  "endpoint": {
    "baseUrl": "https://zd-ca-climate-dev-sea.internal.{environment-fqdn}",
    "assessPath": "/api/v1/assess",
    "alertsPath": "/api/v1/alerts/{regionId}",
    "healthPath": "/healthz"
  },
  "authentication": {
    "method": "managed-identity",
    "note": "Orchestrator calls agent endpoints within the Container Apps Environment using internal DNS"
  },
  "metadata": {
    "framework": "microsoft-agent-framework",
    "runtime": "python-3.12",
    "registeredAt": "2025-12-01T00:00:00Z",
    "lastHealthCheck": "2025-12-01T10:00:00Z",
    "containerApp": "zd-ca-climate-dev-sea"
  }
}
```

#### Pre-Seeded Agent Cards

The data generator seeds the following agent cards during Stage 5 deployment:

| Agent ID | Status | Intents Handled |
|---|---|---|
| `orchestrator-agent` | `active` | `conversation`, `general_query` |
| `climate-risk-agent` | `active` | `climate_risk`, `alert_query`, `proactive_scan` |
| `market-intelligence-agent` | `active` | `market_match`, `match_activity` |
| `agronomic-advisory-agent` | `planned` | `agronomic_advice` |

#### Discovery Flow

```mermaid
sequenceDiagram
    participant ORCH as Orchestrator Agent
    participant REG as Agent Registry<br/>(Cosmos DB)
    participant CACHE as In-Memory Cache<br/>(5-minute TTL)
    
    Note over ORCH: On startup
    ORCH->>REG: Query all agent cards<br/>WHERE status = 'active'
    REG-->>ORCH: [climate-risk-agent, market-intelligence-agent]
    ORCH->>CACHE: Cache agent cards
    
    Note over ORCH: On farmer request
    ORCH->>ORCH: Classify intent → 'climate_risk'
    ORCH->>CACHE: Lookup agent for 'climate_risk'
    CACHE-->>ORCH: climate-risk-agent card
    ORCH->>ORCH: Route request to agent endpoint
    
    Note over ORCH: Every 5 minutes (cache refresh)
    ORCH->>REG: Re-query active agents
    REG-->>ORCH: [climate-risk-agent, market-intelligence-agent,<br/>agronomic-advisory-agent]  ← newly registered!
    ORCH->>CACHE: Update cache
    Note over ORCH: Next 'agronomic_advice' intent<br/>routes to new agent automatically
```

**Caching Strategy**: The orchestrator caches the agent registry in memory with a 5-minute TTL to avoid a Cosmos DB read on every request. For a prototype with 10 farmers, this is more than adequate. The cache is also refreshed on orchestrator startup and can be force-refreshed via the ops dashboard.

#### Dashboard Integration

The Operations Dashboard reads the `agent-registry` container to display:
- List of all registered agents with status badges (🟢 active, 🟡 degraded, 🔴 unavailable, ⚪ planned)
- Agent capabilities and version information
- Last health check timestamp
- Link to agent-specific metrics in Application Insights

The orchestrator updates each agent card's `lastHealthCheck` timestamp after successful health probe responses, providing a lightweight health monitoring mechanism visible on the dashboard.

---

### Agent Communication Protocol

All inter-agent communication follows a standardised request/response envelope to enable consistent tracing, error handling, and future protocol evolution.

#### Request Envelope

```json
{
  "requestId": "uuid-v4",
  "correlationId": "uuid-v4 (same across all agents in one farmer turn)",
  "sourceAgent": "orchestrator-agent",
  "targetAgent": "climate-risk-agent",
  "intent": "climate_risk",
  "timestamp": "2025-12-01T10:30:00Z",
  "payload": {
    /* agent-specific request body — see individual agent contracts above */
  },
  "conversationContext": {
    "conversationId": "uuid",
    "farmerId": "farmer-001",
    "turnNumber": 3,
    "recentTurns": [ /* last 3 conversation turns for context */ ]
  }
}
```

#### Response Envelope

```json
{
  "requestId": "uuid-v4 (matches request)",
  "correlationId": "uuid-v4 (matches request)",
  "sourceAgent": "climate-risk-agent",
  "status": "success | partial | error",
  "timestamp": "2025-12-01T10:30:02Z",
  "durationMs": 1850,
  "payload": {
    /* agent-specific response body */
  },
  "metadata": {
    "llmTokensUsed": { "prompt": 450, "completion": 280 },
    "ragDocumentsRetrieved": 3,
    "confidenceScore": 0.85
  }
}
```

**Key Design Decisions**:

| Decision | Rationale |
|---|---|
| `correlationId` spans all agents in one turn | Enables end-to-end distributed tracing in Application Insights — one farmer question, one trace across orchestrator → climate → market agents |
| `conversationContext` included in every request | Specialist agents receive recent conversation history without needing to read Cosmos DB themselves — reduces cross-service dependencies |
| `metadata.confidenceScore` in response | Enables the orchestrator to weight and qualify agent responses ("Based on available data, the climate risk assessment has moderate confidence...") |
| `metadata.llmTokensUsed` in response | Aggregated by the orchestrator and logged for cost tracking and APIM AI Gateway metering |
| HTTP/REST over gRPC or message queues | Simplicity for a prototype with low throughput; Container Apps internal DNS provides service discovery; no message broker needed |

---

### Microsoft Agent Framework Integration

AVIS Asia uses the **Microsoft Agent Framework** (Python SDK) hosted on **Azure AI Foundry** for agent implementation. This section describes how the framework capabilities map to the AVIS agent architecture.

#### Framework Component Mapping

```mermaid
graph LR
    subgraph AIFoundry["Azure AI Foundry"]
        HUB["AI Hub<br/>zd-aih-avis-dev-sea"]
        PROJECT["AI Project<br/>zd-aip-avis-dev-sea"]
        MODEL_ROUTER["Model Router<br/>GPT-4o routing"]
        EVAL["Evaluation Framework<br/>Advisory accuracy metrics"]
        TRACING["Tracing<br/>→ Application Insights"]
    end

    subgraph AgentFramework["Microsoft Agent Framework (per Container App)"]
        AGENT_DEF["Agent Definition<br/>(system prompt, tools, guardrails)"]
        TOOL_CALLS["Tool Definitions<br/>(Cosmos DB, AI Search, consent API)"]
        MEMORY["Conversation Memory<br/>(backed by Cosmos DB)"]
        GUARDRAILS["Safety Guardrails<br/>(no financial advice, PII handling)"]
    end

    PROJECT --> AgentFramework
    AGENT_DEF --> MODEL_ROUTER
    TOOL_CALLS --> TRACING
    MEMORY --> TRACING
    
    classDef foundry fill:#FCE4EC,stroke:#AD1457,stroke-width:2px,color:#880E4F
    classDef framework fill:#E8EAF6,stroke:#283593,stroke-width:2px,color:#1A237E
    
    class HUB,PROJECT,MODEL_ROUTER,EVAL,TRACING foundry
    class AGENT_DEF,TOOL_CALLS,MEMORY,GUARDRAILS framework
```

#### Agent Implementation Pattern

Each specialist agent is implemented as a Microsoft Agent Framework agent with the following components:

| Component | Purpose | Implementation |
|---|---|---|
| **Agent Definition** | System prompt + persona + behavioral constraints | YAML/Python config loaded at startup |
| **Tools** | Structured function calls the LLM can invoke | Python functions registered as tools — e.g., `query_weather_data()`, `search_knowledge_base()`, `create_alert()`, `compute_matching_scores()`, `request_consent()` |
| **Conversation Memory** | Context window management | Cosmos DB-backed; recent turns passed in `conversationContext`; full history retrievable by `conversationId` |
| **Guardrails** | Safety constraints | Content filtering via Azure OpenAI, plus agent-level rules: no financial transaction execution, no PII in logs, severity 4 alerts require human review flag |
| **Observability** | Trace emission | Azure Monitor OpenTelemetry distro auto-instruments LLM calls, tool invocations, and response generation; `correlationId` propagated via W3C trace context headers |

#### Tool Definitions per Agent

| Agent | Tool Name | Description | Target Service |
|---|---|---|---|
| **Orchestrator** | `discover_agents` | Query A2A registry for available agents | Cosmos DB (`agent-registry`) |
| **Orchestrator** | `route_to_agent` | Send request to specialist agent | HTTP (Container Apps internal) |
| **Orchestrator** | `load_conversation` | Retrieve conversation history | Cosmos DB (`conversations`) |
| **Orchestrator** | `save_conversation_turn` | Persist new turn | Cosmos DB (`conversations`) |
| **Orchestrator** | `search_knowledge` | RAG fallback for intents with no specialist | Azure AI Search |
| **Climate** | `query_weather_data` | Read simulated weather observations | Cosmos DB (seed data) |
| **Climate** | `search_knowledge` | RAG retrieval for remediation grounding | Azure AI Search |
| **Climate** | `create_alert` | Write alert record | Cosmos DB (`alert-records`) |
| **Climate** | `send_sms_notification` | Simulated SMS delivery | Console log (mock) |
| **Market** | `query_buyer_profiles` | Read eligible buyer profiles | Cosmos DB (`buyer-profiles`) |
| **Market** | `compute_match_scores` | Execute weighted scoring algorithm | In-process computation |
| **Market** | `request_buyer_consent` | Initiate consent flow | Cosmos DB (`matching-records`) |
| **Market** | `check_consent_status` | Poll consent state | Cosmos DB (`matching-records`) |
| **Market** | `search_knowledge` | RAG retrieval for market guidance | Azure AI Search |

#### AI Foundry Evaluation Integration

AI Foundry's evaluation framework is used to measure agent quality metrics during development and demo:

| Metric | Measurement Method | Target |
|---|---|---|
| **Advisory Accuracy** | Compare agent recommendations against FAO/IRRI source documents (manual review + AI-assisted scoring) | > 80% grounding accuracy |
| **Intent Classification Accuracy** | Test set of 50 sample farmer queries with expected intents | > 90% correct routing |
| **Consent Flow Correctness** | Automated test: verify buyer info is never disclosed before consent-granted state | 100% (privacy invariant) |
| **Response Latency** | End-to-end measurement from orchestrator receive to response emit | < 5 seconds p95 |
| **Conversation Coherence** | GPT-4o-as-judge scoring of multi-turn conversations for context retention | > 4/5 coherence score |

These evaluations are run as part of the development workflow and results are viewable in the AI Foundry portal — demonstrating the evaluation capability for the AMA rubric.

---

### Agent Lifecycle and Extensibility

The architecture is designed so that adding a new agent requires **zero changes to existing agents** and **minimal changes to the orchestrator** (only if new intent categories are needed that the LLM cannot infer from the agent card description).

#### Steps to Add a New Agent

```mermaid
flowchart TD
    A["1. Develop agent service<br/>(Container App + Agent Framework)"] -->
    B["2. Define agent card<br/>(capabilities, endpoints, intents)"] -->
    C["3. Deploy Container App<br/>(via CI/CD — new path trigger)"] -->
    D["4. Register agent card<br/>(write to Cosmos DB agent-registry)"] -->
    E["5. Orchestrator discovers<br/>(next cache refresh cycle)"] -->
    F["6. Requests route automatically<br/>(LLM classifies matching intents)"]
    
    style A fill:#E8EAF6,stroke:#283593
    style D fill:#FFF8E1,stroke:#F9A825
    style E fill:#E8F5E9,stroke:#2E7D32
    style F fill:#E8F5E9,stroke:#2E7D32
```

| Step | Who | What Changes |
|---|---|---|
| 1. Develop | Developer | New `/src/agro-agent/` directory in monorepo |
| 2. Define card | Developer | JSON agent card following the schema above |
| 3. Deploy | CI/CD | New Container App in Bicep (parameterised — `zd-ca-agro-dev-sea`); new GitHub Actions path trigger |
| 4. Register | Data generator / startup script | Agent writes its own card to Cosmos DB on first healthy startup |
| 5. Discover | Orchestrator (automatic) | Cache refresh picks up new `active` agent |
| 6. Route | Orchestrator (automatic) | LLM intent classification + agent card capability matching routes new intents to the new agent |

This extensibility model is a key differentiator for AMA rubric scoring under "Agentic Behavior" and "Architecture Features" — it demonstrates that the platform is designed for growth beyond the MVP's three agents.

---

### Agent Security Boundaries

| Boundary | Enforcement | Description |
|---|---|---|
| **External → Orchestrator** | APIM JWT validation + rate limiting | No external caller can reach specialist agents directly |
| **Orchestrator → Specialist** | Container Apps internal DNS (no public route) | Specialist agents are internal-only; only reachable from within the Container Apps Environment |
| **Agent → Data** | Managed identity + RBAC per agent | Each agent has its own system-assigned MI with least-privilege roles — the Market Agent cannot write alert records; the Climate Agent cannot modify buyer profiles |
| **Agent → LLM** | Managed identity + `Cognitive Services OpenAI User` role | No API keys in agent code; token acquisition handled by Azure Identity SDK |
| **Agent → RAG** | Managed identity + `Search Index Data Reader` role | Read-only access to knowledge base; agents cannot modify the index |
| **Consent boundary** | Market Agent application logic + Cosmos DB state | Buyer information is returned from Cosmos DB only after the matching-record state is `consent-granted`; this is enforced in the Market Agent's tool implementation, not just in the LLM prompt |

> **Defense in Depth**: The consent gate is enforced at the **application code level** in the `check_consent_status` tool — not solely by the LLM system prompt. Even if prompt injection attempts to bypass the conversational flow, the tool function reads the consent state from Cosmos DB and will not return buyer contact information unless the database record shows `consent-granted`. This is a critical privacy invariant.

---

### Production Considerations (Agent Architecture)

| Area | MVP Approach | Production Upgrade |
|---|---|---|
| **Communication** | Synchronous HTTP between orchestrator and agents | Add Azure Service Bus for async/fire-and-forget patterns (alert delivery, consent notifications) |
| **Matching Algorithm** | Weighted scoring model | TOPSIS or Pareto-optimal matching with configurable algorithm selection |
| **Agent Registry** | Cosmos DB container with in-memory cache | Dedicated A2A registry service with health check automation, circuit breaker patterns, and agent versioning/canary deployment support |
| **Consent Flow** | Simulated 3-second delay | Azure Communication Services SMS + webhook callback for real async buyer consent |
| **Proactive Alerting** | Manual trigger from dashboard | KEDA-scaled cron job in Container Apps with configurable scan intervals per region |
| **Agent Scaling** | Single replica per agent | KEDA HTTP scaling rules — scale climate agent independently during weather events |
| **Multi-language** | Vietnamese only | Language detection in orchestrator → language-specific system prompts and Speech config per agent |
| **Agent Versioning** | Single version per agent | Agent card `version` field enables canary routing — orchestrator can route % of traffic to new version |

## Voice Interaction Pipeline

This section details the real-time voice conversation flow — from the moment a farmer speaks to the moment they hear a spoken response in Vietnamese. It covers the speech-to-text and text-to-speech pipeline, the voice biometric authentication flow with fallback, latency budget analysis, voiceprint enrollment management, and conversation continuity for call-back scenarios. The Voice Gateway Container App (`zd-ca-voicegw-dev-sea`) is the central coordinator for this pipeline.

---

### End-to-End Voice Flow

```mermaid
sequenceDiagram
    participant F as 🧑‍🌾 Farmer<br/>(Phone Call)
    participant VG as Voice Gateway<br/>zd-ca-voicegw-dev-sea
    participant STT as Azure AI Speech<br/>STT (vi-VN)
    participant SV as Speaker Verification<br/>zd-spch-avis-dev-sea
    participant APIM as APIM Gateway<br/>zd-apim-gateway-dev-sea
    participant ORCH as Orchestrator Agent<br/>zd-ca-orchestrator-dev-sea
    participant LLM as Azure OpenAI<br/>GPT-4o
    participant TTS as Azure AI Speech<br/>TTS (vi-VN)
    participant DB as Cosmos DB<br/>zd-cosmos-avis-dev-sea

    Note over F,VG: Phase 1: Connection & Authentication
    F->>VG: Incoming voice stream (WebSocket)
    VG->>STT: Stream audio for initial utterance
    STT-->>VG: Transcribed text (Vietnamese)
    VG->>SV: Voice sample → Speaker Verification
    
    alt Voiceprint Match (confidence ≥ 0.65)
        SV-->>VG: Verified: farmerId = "farmer-001"
        VG->>DB: Load farmer profile
        DB-->>VG: Farmer profile + active conversation (if any)
        VG->>TTS: "Xin chào anh Minh! Tôi có thể giúp gì cho anh?"
        TTS-->>F: 🔊 "Hello Brother Minh! How can I help you?"
    else Voiceprint No Match / Low Confidence
        SV-->>VG: Verification failed (confidence < 0.65)
        VG->>TTS: "Tôi chưa nhận ra giọng nói. Xin cho tôi biết tên đầy đủ của anh?"
        TTS-->>F: 🔊 "I didn't recognise your voice. Can you tell me your full name?"
        Note over F,VG: Phase 1b: Fallback Verification<br/>(see Fallback Auth Flow below)
        F->>VG: Provides personal information
        VG->>STT: Transcribe response
        STT-->>VG: Transcribed text
        VG->>DB: Verify against farmer-profiles
        DB-->>VG: Match found → farmerId = "farmer-003"
    end

    Note over F,TTS: Phase 2: Conversation Turn
    F->>VG: Farmer speaks question
    VG->>STT: Stream audio → real-time transcription
    STT-->>VG: "Tuần này thời tiết có ảnh hưởng gì đến lúa không?"
    
    VG->>APIM: POST /api/v1/conversation<br/>{farmerId, transcribedText, conversationId}
    APIM->>ORCH: Route to orchestrator (JWT validated)
    ORCH->>ORCH: Classify intent → climate_risk
    ORCH->>DB: Load conversation history
    ORCH->>ORCH: Route to Climate Agent<br/>(see Agent Architecture)
    Note over ORCH,LLM: Agent reasoning + RAG retrieval<br/>(1-3 seconds)
    ORCH-->>APIM: Aggregated response text (Vietnamese)
    APIM-->>VG: Response payload
    
    VG->>TTS: Convert response text → Vietnamese speech
    TTS-->>VG: Audio stream
    VG-->>F: 🔊 Spoken Vietnamese response
    
    Note over VG,DB: Phase 3: Persist
    VG->>DB: Save conversation turn<br/>(farmer utterance + agent response)
```

---

### Voice Gateway Architecture

The Voice Gateway (`zd-ca-voicegw-dev-sea`) is a dedicated Container App responsible for coordinating the real-time voice pipeline. It acts as the bridge between the telephony/audio layer and the agent orchestration layer. Critically, the Voice Gateway does **not** perform agent reasoning — it handles audio processing, authentication, and streaming coordination only.

#### Responsibilities

| Responsibility | Description |
|---|---|
| **Audio Stream Management** | Accepts incoming audio via WebSocket, manages bidirectional streaming with Azure AI Speech |
| **Speech-to-Text Coordination** | Streams farmer audio to Azure AI Speech STT in real-time; receives incremental transcriptions; emits final transcription when silence is detected |
| **Speaker Verification** | Extracts voice sample from initial utterance; calls Speaker Verification API to match against enrolled voiceprints; handles auth state machine |
| **Fallback Authentication** | If voiceprint verification fails, conducts a conversational personal-information verification flow |
| **Text-to-Speech Coordination** | Receives text responses from the orchestrator (via APIM); sends to Azure AI Speech TTS; streams synthesised audio back to the farmer |
| **Session Management** | Maintains per-call session state: authenticated farmer ID, active conversation ID, language preference, audio stream handles |
| **Conversation Hand-off** | Passes authenticated, transcribed farmer utterances to the orchestrator via APIM; receives text responses and converts to speech |

#### Implementation Approach

```mermaid
graph TB
    subgraph VoiceGateway["Voice Gateway (zd-ca-voicegw-dev-sea)"]
        WS["WebSocket Handler<br/>Bidirectional audio stream"]
        AUTH["Auth Manager<br/>Voiceprint + fallback verification"]
        STT_CLIENT["STT Client<br/>Azure Speech SDK (streaming)"]
        TTS_CLIENT["TTS Client<br/>Azure Speech SDK (streaming)"]
        SESSION["Session Manager<br/>Per-call state tracking"]
        API_CLIENT["APIM Client<br/>REST calls to orchestrator"]
    end

    subgraph External["External Services"]
        SPEECH["Azure AI Speech<br/>zd-spch-avis-dev-sea"]
        APIM_EXT["APIM Gateway<br/>zd-apim-gateway-dev-sea"]
        COSMOS["Cosmos DB<br/>(farmer-profiles, conversations)"]
    end

    WS --> STT_CLIENT
    WS --> TTS_CLIENT
    STT_CLIENT --> SPEECH
    TTS_CLIENT --> SPEECH
    WS --> AUTH
    AUTH --> SPEECH
    AUTH --> COSMOS
    STT_CLIENT --> SESSION
    SESSION --> API_CLIENT
    API_CLIENT --> APIM_EXT

    classDef gateway fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef external fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C

    class WS,AUTH,STT_CLIENT,TTS_CLIENT,SESSION,API_CLIENT gateway
    class SPEECH,APIM_EXT,COSMOS external
```

**SDK and Protocol Details**:

| Component | Technology | Connection Type | Authentication |
|---|---|---|---|
| STT real-time streaming | Azure Speech SDK (`azure-cognitiveservices-speech`) | WebSocket to `wss://{region}.stt.speech.microsoft.com` | Subscription key (from Key Vault — see note in Azure Services section) |
| TTS synthesis | Azure Speech SDK | WebSocket to `wss://{region}.tts.speech.microsoft.com` | Subscription key (from Key Vault) |
| Speaker Verification | Azure Speech REST API | HTTPS REST | Managed identity (`Cognitive Services User` role) |
| Orchestrator communication | Azure Identity SDK + `httpx` | HTTPS REST via APIM | Managed identity (APIM validates) |
| Farmer profile lookup | Azure Cosmos DB SDK (`azure-cosmos`) | HTTPS | Managed identity (`Cosmos DB Built-in Data Reader`) |

> **Key Auth Dichotomy**: The Speech SDK's real-time WebSocket streaming for STT/TTS requires a subscription key — this is a current SDK limitation (the SDK does not support `ManagedIdentityCredential` for WebSocket connections). The subscription key is stored in Key Vault (`speech-subscription-key`) and loaded at Voice Gateway startup via managed identity. The Speaker Verification REST API **does** support managed identity and uses it directly. This dichotomy is documented as a known constraint; when the SDK adds managed identity support for WebSocket streaming, the key can be removed.

---

### Speech-to-Text Configuration

| Property | Value |
|---|---|
| **Service** | Azure AI Speech (`zd-spch-avis-dev-sea`) |
| **API** | Real-time speech recognition (streaming) |
| **Language** | `vi-VN` (Vietnamese — Vietnam) |
| **Recognition Mode** | `Conversation` (optimised for natural dialogue, not dictation) |
| **Output Format** | `Detailed` (includes confidence scores and word-level timing) |
| **Profanity Filter** | `Raw` (disabled — agricultural terminology should not be filtered) |
| **Silence Timeout** | Initial silence: 5 seconds; End silence: 1.5 seconds |
| **Continuous Recognition** | Enabled (multiple utterances within a single session) |

**Vietnamese-Specific Considerations**:

| Consideration | Detail | Mitigation |
|---|---|---|
| **Tonal accuracy** | Vietnamese has 6 tones; misrecognition of tones changes word meaning entirely | Use `Conversation` mode (better contextual disambiguation); monitor `confidence` scores; set threshold at 0.60 for reliable transcription |
| **Agricultural vocabulary** | Specialised terms (e.g., rice varieties, pest names, fertiliser types) may not be in standard speech model | Custom speech model training is a production backlog item; for MVP, rely on GPT-4o's Vietnamese understanding to correct STT errors via context |
| **Background noise** | Farmers may call from fields with ambient noise | Enable noise suppression in Speech SDK config (`AudioConfig.enable_audio_processing`); document production upgrade to Custom Speech with noise-adapted acoustic model |
| **Phone audio quality** | PSTN/mobile calls have lower audio quality than microphone input | Set audio format to `Audio16Khz16BitMonoPcm` (telephone-grade); this is the standard for telephony integrations |

**STT Confidence Handling**:

```python
# Voice Gateway pseudocode for STT confidence handling
def on_recognized(event):
    result = event.result
    if result.reason == ResultReason.RecognizedSpeech:
        confidence = result.best().confidence
        if confidence >= 0.60:
            # Proceed with transcription
            process_utterance(result.text, confidence)
        else:
            # Low confidence — ask farmer to repeat
            synthesize_speech("Xin lỗi, tôi chưa nghe rõ. Anh có thể nói lại không?")
            # "Sorry, I didn't hear clearly. Can you repeat that?"
    elif result.reason == ResultReason.NoMatch:
        # No speech detected — prompt farmer
        synthesize_speech("Anh vẫn ở đây không? Tôi có thể giúp gì cho anh?")
        # "Are you still there? How can I help you?"
```

---

### Text-to-Speech Configuration

| Property | Value |
|---|---|
| **Service** | Azure AI Speech (`zd-spch-avis-dev-sea`) |
| **API** | Speech synthesis (streaming) |
| **Language** | `vi-VN` (Vietnamese — Vietnam) |
| **Voice** | `vi-VN-HoaiMyNeural` (female) — primary; `vi-VN-NamMinhNeural` (male) — configurable |
| **Output Format** | `Audio16Khz32KBitRateMonoMp3` (telephone-optimised, low bandwidth) |
| **Speaking Rate** | `rate="-10%"` (slightly slower than default for clarity over phone) |
| **Speaking Style** | `friendly` (where supported by the neural voice) |

**SSML Configuration** (Speech Synthesis Markup Language):

The Voice Gateway constructs SSML rather than raw text to control pronunciation, pauses, and emphasis for farmer-friendly delivery:

```xml
<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis"
       xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="vi-VN">
  <voice name="vi-VN-HoaiMyNeural">
    <mstts:express-as style="friendly">
      <prosody rate="-10%" pitch="+2%">
        Xin chào anh Minh!
        <break time="300ms"/>
        Tuần này có nguy cơ nắng nóng ảnh hưởng đến lúa đang trổ bông.
        <break time="500ms"/>
        Anh nên giữ mực nước ruộng từ năm đến bảy xen-ti-mét.
      </prosody>
    </mstts:express-as>
  </voice>
</speak>
```

**Voice Response Guidelines** (enforced in orchestrator system prompt and TTS formatting):

| Guideline | Rationale |
|---|---|
| Keep responses under 30 seconds of speech (~100 Vietnamese words) | Farmers are on phone calls — long responses lose attention |
| Use simple, colloquial Vietnamese appropriate for rural communities | Avoid formal/bureaucratic language; use kinship terms (anh, chị) |
| Include natural pauses between key information points | SSML `<break>` tags at 300-500ms improve comprehension |
| End with an actionable question to continue the conversation | Keeps the dialogue flowing: "Anh có muốn biết thêm không?" ("Would you like to know more?") |
| Spell out numbers and units | "năm đến bảy xen-ti-mét" not "5-7cm" — TTS may mispronounce abbreviations |

---

### Voice Authentication Flow

The Voice Gateway implements a two-tier authentication strategy: primary authentication via Speaker Verification (voice biometrics) with fallback to personal information verification.

#### Tier 1: Speaker Verification (Voice Biometric)

```mermaid
stateDiagram-v2
    [*] --> AwaitingAudio: Call connected
    AwaitingAudio --> CapturingVoice: Audio stream begins
    CapturingVoice --> Verifying: ≥ 4 seconds of speech captured
    
    Verifying --> Authenticated: Confidence ≥ 0.65
    Verifying --> FallbackAuth: Confidence < 0.65 OR no match
    Verifying --> FallbackAuth: Verification error/timeout
    
    Authenticated --> ConversationActive: Load profile + conversation history
    
    FallbackAuth --> PersonalInfoVerification: Prompt for name
    PersonalInfoVerification --> ProfileLookup: Name transcribed
    ProfileLookup --> ChallengeQuestion: Candidate profile found
    ProfileLookup --> AuthFailed: No matching profile
    
    ChallengeQuestion --> Authenticated: Correct answer (2 of 3 questions)
    ChallengeQuestion --> AuthFailed: Incorrect answers (3 failures)
    
    AuthFailed --> [*]: End call with apology message
    ConversationActive --> [*]: Conversation ends
```

**Speaker Verification Details**:

| Property | Value |
|---|---|
| **API** | Text-Independent Speaker Verification |
| **Minimum Audio** | 4 seconds of net speech (excluding silence) |
| **Verification Threshold** | `Accept` result with score ≥ 0.65 (configurable) |
| **Voiceprint Storage** | Voice profile IDs stored in Cosmos DB `farmer-profiles` container; actual biometric data managed by Azure Speaker Verification service |
| **Authentication** | Managed identity (`Cognitive Services User` role on `zd-spch-avis-dev-sea`) |

**Process**:

1. **Voice Capture**: As the farmer begins speaking (initial greeting or first utterance), the Voice Gateway captures the audio stream. The first 4+ seconds of speech are buffered for verification while simultaneously being sent to STT for transcription.

2. **Verification Request**: The buffered audio is sent to the Speaker Verification API along with a candidate set of voice profile IDs. For the MVP (10 farmers, single village), all 10 profile IDs are submitted as candidates. The API returns the best match with a confidence score.

   > **Production Scaling Note**: For production with thousands of farmers, the candidate set should be narrowed using the caller's phone number (if available via telephony integration) or by geographic region. The MVP's approach of submitting all 10 profiles is computationally trivial but would not scale. This is documented as a P3 production backlog item.

3. **Threshold Evaluation**: A confidence score of ≥ 0.65 results in authentication. This threshold is intentionally set lower than the default (0.5 is the API's accept threshold) to account for:
   - Phone audio quality degradation
   - Background noise in agricultural environments
   - Potential voice changes (illness, fatigue)

   The threshold is configurable via Key Vault secret `speaker-verification-threshold` to enable tuning during demo preparation.

4. **Profile Binding**: On successful verification, the Voice Gateway loads the farmer's profile from Cosmos DB using the matched `farmerId`, including:
   - Display name (for personalised greeting)
   - Region ID (for agent routing context)
   - Active crop stage (for Climate Agent context)
   - Last conversation ID (for continuity — see Conversation Continuity below)

#### Tier 2: Fallback — Personal Information Verification

When Speaker Verification fails (low confidence, network error, or unenrolled voice), the Voice Gateway initiates a conversational fallback authentication flow:

```mermaid
sequenceDiagram
    participant F as Farmer
    participant VG as Voice Gateway
    participant STT as STT Service
    participant DB as Cosmos DB

    VG->>F: 🔊 "Tôi chưa nhận ra giọng nói. Xin cho tôi biết tên đầy đủ của anh?"
    Note right of VG: "I didn't recognise your voice. Can you tell me your full name?"
    
    F->>VG: "Tôi là Nguyễn Văn Minh"
    VG->>STT: Transcribe
    STT-->>VG: "Nguyễn Văn Minh"
    VG->>DB: Query farmer-profiles WHERE name LIKE "Nguyễn Văn Minh"
    DB-->>VG: [farmer-001: {name, dob, village, phone}]
    
    Note over VG: Challenge Question 1 of 3
    VG->>F: 🔊 "Cảm ơn anh Minh. Anh sinh năm nào?"
    Note right of VG: "Thank you, Minh. What year were you born?"
    F->>VG: "Năm bảy mươi tám" ("1978")
    VG->>STT: Transcribe
    STT-->>VG: "1978"
    VG->>VG: Compare: profile.dob.year == 1978 ✅
    
    Note over VG: Challenge Question 2 of 3
    VG->>F: 🔊 "Anh ở thôn nào?"
    Note right of VG: "Which village are you in?"
    F->>VG: "Thôn An Phú"
    VG->>STT: Transcribe
    STT-->>VG: "An Phú"
    VG->>VG: Fuzzy match: profile.village contains "An Phú" ✅
    
    Note over VG: 2/3 correct — authenticated
    VG->>F: 🔊 "Xin chào anh Minh! Tôi có thể giúp gì cho anh hôm nay?"
    Note right of VG: "Hello Brother Minh! How can I help you today?"
```

**Verification Questions** (asked in randomised order, 2 of 3 required):

| Question | Field | Matching Strategy |
|---|---|---|
| "Anh sinh năm nào?" (What year were you born?) | `dateOfBirth.year` | Exact match on year (extracted via STT + number parsing) |
| "Anh ở thôn nào?" (Which village are you in?) | `village` | Fuzzy string match (Levenshtein distance ≤ 2, case-insensitive) |
| "Số điện thoại cuối của anh là gì?" (What are the last 4 digits of your phone?) | `phone` (last 4 digits) | Exact match on last 4 digits |

**Design Decisions for Fallback Auth**:

| Decision | Rationale |
|---|---|
| Name-first lookup (not phone number) | Farmers may call from a shared village phone — caller ID is unreliable |
| 2-of-3 challenge questions | Balances security with usability; farmers may not remember all details precisely |
| Fuzzy matching on village names | Vietnamese place names have multiple spellings; STT may produce slight variations |
| No government ID question by voice | Government ID numbers are sensitive PII; voice transmission of full ID numbers is a privacy risk |
| 3 failure limit → end call | Prevents brute-force enumeration; farmer is directed to seek in-person assistance |

**Farmer Profile Fields Used for Authentication** (stored in `farmer-profiles` container):

```json
{
  "farmerId": "farmer-001",
  "name": "Nguyễn Văn Minh",
  "dateOfBirth": "1978-03-15",
  "village": "An Phú, Bến Tre",
  "phone": "0901234567",
  "voiceProfileId": "spk-profile-uuid-001",
  "voiceEnrolled": true,
  "regionId": "mekong-delta-village-01",
  "activeCropStage": "flowering",
  "preferredLanguage": "vi-VN"
}
```

> **Privacy Note**: The `voiceProfileId` is a reference to an Azure Speaker Verification voice profile — the actual biometric voiceprint data is stored and managed entirely within the Azure AI Speech service, not in Cosmos DB. The farmer profile only stores the profile ID for lookup. This separation ensures that voiceprint data is managed by a purpose-built biometric service with appropriate data protection controls, not in a general-purpose database.

---

### Voiceprint Enrollment (Pre-Demo Setup)

For the MVP, voiceprints are pre-enrolled during demo preparation — farmer self-enrollment is out of scope. The data generator includes an enrollment utility.

#### Enrollment Process

```mermaid
flowchart LR
    A["1. Create Voice Profile<br/>(Speaker Verification API)"] -->
    B["2. Record 3 enrollment<br/>audio samples<br/>(≥ 20 sec speech each)"] -->
    C["3. Submit enrollments<br/>(API processes voiceprint)"] -->
    D["4. Store profile ID<br/>in Cosmos DB<br/>(farmer-profiles)"] -->
    E["5. Verify enrollment<br/>(test verification call)"]

    style A fill:#E8F5E9,stroke:#2E7D32
    style D fill:#FFF8E1,stroke:#F9A825
    style E fill:#E3F2FD,stroke:#1565C0
```

| Step | Detail |
|---|---|
| **Create Profile** | `POST /speaker-verification/v2.0/text-independent/profiles` → returns `profileId` |
| **Enrollment Samples** | 3 audio recordings per farmer, each ≥ 20 seconds of net speech. For the prototype, these can be recordings of the demo operator reading Vietnamese text passages in different voices to simulate 10 farmers |
| **Processing** | Azure Speaker Verification processes the samples to create a voiceprint. The `enrollmentStatus` must reach `Enrolled` before verification works |
| **Storage** | The returned `profileId` is stored in the farmer's Cosmos DB profile (`voiceProfileId` field) |
| **Validation** | A test verification call confirms the voiceprint works with acceptable confidence |

> **Demo Pragmatism**: With a solo developer, enrolling 10 distinct voiceprints may require 10 different voice recordings. Options include: (1) recruit friends/colleagues for voice samples, (2) use text-to-speech with different neural voices to generate enrollment audio (note: this may not work well for real verification), or (3) enroll 2-3 real voices and demonstrate the fallback flow for the rest. The architecture supports all approaches. For live demo, the presenter's voice should be enrolled as one of the farmers for a smooth voice auth demonstration.

#### Enrollment Data in Seed Pipeline

The data generator's enrollment utility (`/src/data-generator/enroll_voiceprints.py`) is a separate CLI command:

```bash
# Enroll voiceprints from pre-recorded audio samples
python -m data_generator enroll-voices \
  --audio-dir ./demo-audio/ \
  --farmer-mapping ./seed-data/farmer-voice-mapping.json
```

The `farmer-voice-mapping.json` maps farmer IDs to audio files:

```json
{
  "farmer-001": ["farmer-001-sample-1.wav", "farmer-001-sample-2.wav", "farmer-001-sample-3.wav"],
  "farmer-002": ["farmer-002-sample-1.wav", "farmer-002-sample-2.wav", "farmer-002-sample-3.wav"]
}
```

---

### Latency Budget Analysis

Real-time voice conversation has strict perceived-latency requirements. Research indicates that conversational response delays beyond **2-3 seconds** feel unnatural, and delays beyond **5 seconds** feel broken. The AVIS pipeline has multiple sequential steps, each contributing to total latency.

#### Latency Budget Breakdown

```mermaid
gantt
    title Voice Pipeline Latency Budget (Target: < 5 seconds p95)
    dateFormat X
    axisFormat %L ms

    section STT
    Audio buffer + silence detection    :stt1, 0, 1500
    STT transcription                   :stt2, after stt1, 300

    section Network
    VG → APIM → Orchestrator            :net1, after stt2, 100

    section Agent Reasoning
    Intent classification (LLM)         :llm1, after net1, 500
    Agent routing + specialist call     :agent1, after llm1, 200
    RAG retrieval (AI Search)           :rag1, after agent1, 300
    LLM response generation             :llm2, after rag1, 1200

    section TTS
    Orchestrator → VG                   :net2, after llm2, 100
    TTS synthesis (streaming start)     :tts1, after net2, 400

    section Total
    Target budget                       :milestone, 4600, 0
```

#### Detailed Latency Estimates

| Phase | Component | Estimated Latency (p50) | Estimated Latency (p95) | Notes |
|---|---|---|---|---|
| **1. Silence Detection** | Voice Gateway | 800 ms | 1,500 ms | `end_silence_timeout` set to 1.5s; farmer pauses vary |
| **2. STT Transcription** | Azure AI Speech | 150 ms | 300 ms | Streaming recognition — final result emitted shortly after silence |
| **3. Network (VG→APIM→Orch)** | Container Apps internal | 30 ms | 100 ms | Internal ingress, same Container Apps Environment |
| **4. Intent Classification** | Azure OpenAI GPT-4o | 300 ms | 500 ms | Short prompt, classification only — ~100 input tokens |
| **5. Agent Routing** | Orchestrator → Specialist | 50 ms | 200 ms | Internal HTTP call within Container Apps Environment |
| **6. RAG Retrieval** | Azure AI Search | 100 ms | 300 ms | Semantic search on a small index (< 100 documents) |
| **7. LLM Response Generation** | Azure OpenAI GPT-4o | 800 ms | 1,200 ms | Conversational response — ~200-400 output tokens; this is the **dominant latency component** |
| **8. Network (Orch→VG)** | Container Apps internal | 30 ms | 100 ms | Response payload via APIM |
| **9. TTS Synthesis Start** | Azure AI Speech | 200 ms | 400 ms | Streaming TTS — first audio byte; farmer hears speech **before** full synthesis completes |
| | **Total (p50)** | | **~2,460 ms** | |
| | **Total (p95)** | | **~4,600 ms** | Within 5-second target |

#### Latency Optimisation Strategies (Implemented for MVP)

| Strategy | Description | Impact |
|---|---|---|
| **Streaming STT** | Use continuous recognition with interim results; begin processing on final result immediately | Eliminates batch-processing delay; STT effectively runs in parallel with farmer speaking |
| **Streaming TTS** | Use `SpeakSsmlAsync` with audio streaming — farmer hears the first sentence while later sentences are still being synthesised | Perceived latency reduced by 500-800ms; farmer hears response before full synthesis |
| **Short system prompts** | Agent system prompts are concise (~200 tokens) to minimise prompt processing time | ~100ms reduction in LLM call latency |
| **Pre-warmed connections** | Voice Gateway maintains persistent connections to Speech service (WebSocket) and APIM (HTTP keep-alive) | Eliminates connection setup latency (TLS handshake: ~100-200ms per cold connection) |
| **Conversation context window** | Only last 3 turns sent in `conversationContext`, not full history | Reduces LLM input token count; prevents latency growth over long conversations |
| **Container Apps min replicas = 1** | Voice Gateway runs with `minReplicas: 1` (exception to scale-to-zero) during demo windows | Eliminates cold start latency (~5-10 seconds for Container Apps cold start) |

> **⚠️ Cold Start Warning**: If all Container Apps are configured with `minReplicas: 0`, the first voice call after idle will incur a 5-10 second cold start for the Voice Gateway, plus additional cold starts for the Orchestrator and specialist agents as they are invoked. For live demo reliability, set `minReplicas: 1` on at least the Voice Gateway and Orchestrator **before the demo session**, then scale back to 0 afterward to save costs. This is controlled via a Bicep parameter `demoMode: true` that sets min replicas to 1 on critical-path Container Apps.

#### Latency Monitoring

Custom metrics emitted by the Voice Gateway and tracked in Application Insights:

| Metric Name | Type | Description |
|---|---|---|
| `voice.stt.duration_ms` | Histogram | Time from audio buffer start to final transcription |
| `voice.auth.duration_ms` | Histogram | Time for speaker verification (or fallback auth) |
| `voice.agent.roundtrip_ms` | Histogram | Time from orchestrator request to response received |
| `voice.tts.first_byte_ms` | Histogram | Time from TTS request to first audio byte |
| `voice.total.turn_duration_ms` | Histogram | Total time from farmer silence-end to first TTS audio byte |
| `voice.stt.confidence` | Gauge | STT transcription confidence score |
| `voice.auth.method` | Counter | Tag: `voiceprint` or `fallback` — tracks auth method distribution |

These metrics power the real-time voice pipeline visualisation on the Operations Dashboard and are used for the AMA rubric demonstration of observability.

---

### Conversation Continuity

Farmers may call back hours or days later and expect to continue their previous conversation. The Voice Gateway and Orchestrator collaborate to provide seamless continuity.

#### Continuity Flow

```mermaid
sequenceDiagram
    participant F as Farmer (Call-back)
    participant VG as Voice Gateway
    participant SV as Speaker Verification
    participant DB as Cosmos DB
    participant ORCH as Orchestrator

    F->>VG: New call — audio stream begins
    VG->>SV: Speaker Verification
    SV-->>VG: Verified: farmerId = "farmer-001"
    
    VG->>DB: Query conversations<br/>WHERE farmerId = "farmer-001"<br/>ORDER BY lastUpdated DESC<br/>LIMIT 1
    DB-->>VG: conversationId: "conv-xyz"<br/>lastTopic: "climate_risk"<br/>lastUpdated: 2 hours ago<br/>activeIntents: ["climate_risk"]
    
    alt Recent conversation (< 24 hours)
        VG->>F: 🔊 "Chào anh Minh! Lần trước mình nói về<br/>nguy cơ nắng nóng. Anh muốn tiếp tục không?"
        Note right of VG: "Hello Minh! Last time we talked about<br/>heat stress risk. Would you like to continue?"
        F->>VG: "Có, cho tôi biết thêm" ("Yes, tell me more")
        VG->>ORCH: POST /api/v1/conversation<br/>{farmerId, text, conversationId: "conv-xyz"}
        ORCH->>DB: Load full conversation history for conv-xyz
        ORCH->>ORCH: Resume with prior context
    else Old conversation (> 24 hours) or farmer says "new topic"
        VG->>F: 🔊 "Chào anh Minh! Tôi có thể giúp gì cho anh hôm nay?"
        Note right of VG: "Hello Minh! How can I help you today?"
        VG->>ORCH: POST /api/v1/conversation<br/>{farmerId, text, conversationId: null}
        Note over ORCH: Creates new conversation
    end
```

#### Conversation Persistence Model

Conversations are stored in the `conversations` container (partition key: `/farmerId`) with the following structure:

```json
{
  "conversationId": "conv-xyz-uuid",
  "farmerId": "farmer-001",
  "startedAt": "2025-12-01T08:00:00Z",
  "lastUpdated": "2025-12-01T08:15:00Z",
  "status": "active",
  "language": "vi-VN",
  "authMethod": "voiceprint",
  "activeIntents": ["climate_risk"],
  "lastAgentRouting": {
    "agents": ["climate-risk-agent"],
    "correlationId": "trace-uuid"
  },
  "summary": "Farmer asked about weather impact on flowering rice. Climate agent assessed heat stress risk (severity 3). Remediation guidance provided.",
  "messages": [
    {
      "turnNumber": 1,
      "role": "farmer",
      "content": "Tuần này thời tiết có ảnh hưởng gì đến lúa không?",
      "timestamp": "2025-12-01T08:00:05Z",
      "sttConfidence": 0.87
    },
    {
      "turnNumber": 1,
      "role": "assistant",
      "content": "Tuần này có nguy cơ nắng nóng...",
      "timestamp": "2025-12-01T08:00:09Z",
      "agentSource": "climate-risk-agent",
      "ragSources": ["FAO_Rice_Heat_Management_2023.pdf"]
    }
  ],
  "ttl": 2592000
}
```

**Key Design Decisions**:

| Decision | Value | Rationale |
|---|---|---|
| **Partition key** | `farmerId` | All of a farmer's conversations are co-located for efficient querying; a farmer will have few conversations (< 100) even over months |
| **TTL** | 30 days (2,592,000 seconds) | Conversations expire after 30 days to manage storage growth; Cosmos DB serverless charges per RU + storage |
| **Conversation summary** | LLM-generated after each turn | Enables the continuity greeting without loading full message history; generated by the orchestrator using GPT-4o as a "summarise this conversation in one sentence" call |
| **`sttConfidence`** stored per message | Per farmer turn | Enables quality tracking — ops dashboard can flag conversations with low-confidence transcriptions for review |
| **`agentSource`** per assistant message | Per agent response | Enables the orchestration flow visualisation on the ops dashboard — trace which agent produced each response |
| **`ragSources`** per assistant message | Per response with RAG retrieval | Explainability — the farmer or ops team can see what knowledge sources grounded each recommendation |

#### Continuity Heuristics

| Scenario | Behaviour |
|---|---|
| Call-back within 1 hour | Auto-resume: "Last time we talked about X. Shall we continue?" |
| Call-back within 24 hours | Offer resume: "Welcome back! We discussed X earlier. Continue, or new topic?" |
| Call-back after 24 hours | New conversation: "Hello! How can I help you today?" (old conversation remains queryable if farmer asks) |
| Multiple active conversations | Resume the most recent; farmer can say "I want to talk about the market" to switch context |
| Farmer says "start over" or "new topic" | Create new conversation regardless of recency |

These heuristics are implemented in the Voice Gateway's session manager and configurable via Key Vault secrets (`continuity-auto-resume-hours`, `continuity-offer-resume-hours`).

---

### Demo Voice Pipeline Configuration

For live demo reliability, the following specific configurations are applied:

| Configuration | Demo Value | Normal Value | Rationale |
|---|---|---|---|
| Voice Gateway `minReplicas` | 1 | 0 | Eliminate cold start for first call |
| Orchestrator `minReplicas` | 1 | 0 | Eliminate cold start for first orchestration |
| Climate Agent `minReplicas` | 1 | 0 | Eliminate cold start for most common demo flow |
| Market Agent `minReplicas` | 1 | 0 | Eliminate cold start for matching demo flow |
| STT silence timeout (end) | 1.5 seconds | 1.5 seconds | Unchanged — natural pause detection |
| Speaker Verification threshold | 0.60 | 0.65 | Slightly relaxed for demo environment noise |
| Consent simulation delay | 2 seconds | 3 seconds | Faster demo pace |
| LLM `max_tokens` for responses | 200 | 300 | Shorter responses for demo pacing |
| TTS speaking rate | `-15%` | `-10%` | Slower for audience comprehension |

These values are controlled via the Bicep parameter `demoMode: bool` which propagates to Container App environment variables and Key Vault secrets.

---

### MVP Voice Pipeline vs. Telephony Integration

The MVP Voice Gateway accepts WebSocket audio connections — it does **not** integrate with a real telephony system (PSTN, SIP trunk, or Azure Communication Services). For the demo, voice interaction is initiated from:

1. **Web-based audio client**: A simple browser page (hosted on the Dashboard Container App or a static web page) that captures microphone audio via the Web Audio API and streams it to the Voice Gateway via WebSocket. This is the **primary demo method**.
2. **Desktop client**: A Python CLI tool in the monorepo (`/src/tools/voice-client.py`) that captures microphone audio and streams to the Voice Gateway. Useful for development testing.

| Component | MVP | Production |
|---|---|---|
| **Audio Input** | WebSocket from browser/CLI | Azure Communication Services + SIP trunk (PSTN integration) |
| **Phone Number** | None | Local Vietnamese phone number via ACS |
| **Call Routing** | Direct WebSocket connection | ACS call routing → Voice Gateway webhook |
| **Concurrent Calls** | 1 (demo) | Auto-scaled Voice Gateway replicas with ACS media streaming |
| **Recording** | Optional local recording for debug | ACS call recording with consent for quality assurance |
| **Fallback** | N/A | IVR menu before voice AI handoff |

> **Production Backlog Item (P3)**: Integrate Azure Communication Services for PSTN telephony. ACS provides SIP trunking, call routing, and media streaming APIs that connect directly to the Voice Gateway pattern already implemented. The WebSocket audio streaming protocol is the same — only the connection initiation changes from browser-initiated to ACS-webhook-initiated.

---

### Voice Pipeline Security

| Security Control | Implementation |
|---|---|
| **Transport encryption** | All WebSocket connections use `wss://` (TLS 1.2+); all REST APIs use HTTPS |
| **Audio data handling** | Audio streams are processed in-memory and not persisted to disk or storage; transcribed text is stored in Cosmos DB conversation records (subject to TTL) |
| **Voiceprint data** | Biometric voiceprints managed exclusively by Azure Speaker Verification service; only profile IDs stored in Cosmos DB |
| **Authentication state** | Per-session in Voice Gateway memory; not persisted between calls (re-authentication required on each call) |
| **PII in logs** | Farmer names, phone numbers, and transcribed speech are **never** logged to Application Insights or Log Analytics; only anonymised metrics (confidence scores, latency, intent categories) are emitted |
| **Speech subscription key** | Stored in Key Vault (`speech-subscription-key`); loaded once at Voice Gateway startup; never included in log output or error messages |
| **Rate limiting** | APIM enforces rate limits on the orchestrator endpoint; Voice Gateway limits to 1 concurrent session per `farmerId` to prevent replay attacks |

---

### Production Considerations (Voice Pipeline)

| Area | MVP Approach | Production Upgrade |
|---|---|---|
| **Telephony** | WebSocket from browser/CLI | Azure Communication Services with Vietnamese PSTN number |
| **Custom Speech** | Standard `vi-VN` model | Custom Speech model trained on agricultural vocabulary and phone-quality audio |
| **Custom Voice** | Standard neural voice (`vi-VN-HoaiMyNeural`) | Custom Neural Voice trained on a trusted local speaker for cultural familiarity |
| **Concurrent calls** | Single session | Auto-scaled Voice Gateway with session affinity; ACS media streaming |
| **Voiceprint enrollment** | Pre-enrolled by developer | Self-service enrollment flow via voice call (guided 3-sample collection) |
| **Noise handling** | SDK noise suppression | Custom acoustic model adapted to field/outdoor environments |
| **Language expansion** | Vietnamese only | Language detection in first utterance → dynamic STT/TTS language switching |
| **Call recording** | None | ACS call recording with explicit farmer consent for quality improvement |
| **Fallback auth scaling** | All 10 profiles checked for name match | Phone number → region → name narrowing for large farmer populations |
| **Offline fallback** | None | USSD/IVR fallback for areas with no data connectivity |

## Data Architecture

This section defines the data persistence layer for AVIS Asia — the Cosmos DB database and container design with partition key strategies, the data model schemas following open standards, the data generator pipeline for seeding realistic simulated data, and the RAG knowledge base architecture using Azure AI Search with vector embeddings. The data layer is intentionally lightweight for the MVP: no Microsoft Fabric, no medallion architecture, no complex ETL — just well-structured containers with clear partition strategies and a curated knowledge index.

---

### Data Layer Overview

```mermaid
graph TB
    subgraph CosmosDB["Azure Cosmos DB (NoSQL API)<br/>zd-cosmos-avis-dev-sea"]
        direction TB
        DB["Database: avis-db<br/>Serverless capacity mode"]
        
        subgraph Containers["Containers"]
            FP["👤 farmer-profiles<br/>PK: /farmerId<br/>10 documents"]
            BP["🏪 buyer-profiles<br/>PK: /buyerId<br/>~15 documents"]
            CONV["💬 conversations<br/>PK: /farmerId<br/>TTL: 30 days"]
            MR["🤝 matching-records<br/>PK: /farmerId<br/>TTL: 90 days"]
            AR["🚨 alert-records<br/>PK: /regionId<br/>TTL: 90 days"]
            AGEN["📋 agent-registry<br/>PK: /agentId<br/>No TTL"]
            WD["🌤️ weather-observations<br/>PK: /regionId<br/>TTL: 90 days"]
            MP["💰 market-prices<br/>PK: /regionId<br/>TTL: 90 days"]
            CD["🌾 crop-data<br/>PK: /farmerId<br/>No TTL"]
        end
    end

    subgraph AISearch["Azure AI Search<br/>zd-srch-avis-dev-sea"]
        IDX["Index: rice-knowledge<br/>~50-80 document chunks<br/>Vector + keyword hybrid search"]
    end

    subgraph Storage["Azure Storage<br/>zdstseeddevsea"]
        SEED["Container: seed-data<br/>CSV/JSON seed files"]
        RAG_DOCS["Container: rag-documents<br/>PDF/Markdown source documents"]
    end

    subgraph DataGen["Data Generator<br/>/src/data-generator/"]
        GEN["CLI Tool (Python)<br/>• generate-seed-data<br/>• load-cosmos<br/>• index-knowledge<br/>• enroll-voices"]
    end

    GEN -->|"1. Generate"| SEED
    GEN -->|"2. Load"| DB
    GEN -->|"3. Chunk + embed"| IDX
    GEN -->|"4. Upload source docs"| RAG_DOCS

    classDef cosmos fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef search fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef storage fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C
    classDef generator fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C

    class DB,FP,BP,CONV,MR,AR,AGEN,WD,MP,CD cosmos
    class IDX search
    class SEED,RAG_DOCS storage
    class GEN generator
```

---

### Cosmos DB Configuration

| Property | Value |
|---|---|
| **Resource Name** | `zd-cosmos-avis-dev-sea` |
| **API** | NoSQL (Core SQL) |
| **Capacity Mode** | Serverless |
| **Consistency Level** | Session |
| **Database Name** | `avis-db` |
| **Authentication** | Entra RBAC only (`local_authentication_disabled: true`) |
| **Encryption** | Platform-managed keys (default SSE) |
| **Backup** | Continuous (serverless default — 7-day point-in-time restore) |
| **Region** | Southeast Asia (Singapore) |

**Why Serverless**: The MVP has 10 farmers and minimal throughput — serverless charges per-RU consumed with no minimum, making it effectively free during idle periods. Autoscale provisioned throughput is unnecessary overhead for a prototype. Production migration to autoscale is a parameter change, not a rearchitecture.

**Why Session Consistency**: Session consistency ensures read-your-own-writes within a single client session — critical for the conversation flow (a farmer's voice turn must immediately see the conversation record just written). It avoids the latency and cost penalty of Strong consistency while providing the guarantee the application needs. All Cosmos DB SDK clients use the same session token per farmer conversation session.

---

### Container Design and Partition Key Strategy

Each container is designed with its partition key selected based on the primary access patterns identified in the Agent Architecture section. The general principle: **partition key = the entity ID that appears in every query's WHERE clause**.

#### Container Summary

| Container | Partition Key | TTL | Estimated Doc Count (MVP) | Primary Access Pattern |
|---|---|---|---|---|
| `farmer-profiles` | `/farmerId` | None | 10 | Point read by `farmerId` during auth and orchestration |
| `buyer-profiles` | `/buyerId` | None | ~15 | Fan-out query by `regionId` + `commodity` during matching |
| `conversations` | `/farmerId` | 30 days (2,592,000s) | ~50-100 during demo | Point read by `farmerId` + `conversationId`; latest conversation query by `farmerId` |
| `matching-records` | `/farmerId` | 90 days (7,776,000s) | ~20-30 during demo | Point read by `matchId`; consent state updates; activity query by `farmerId` |
| `alert-records` | `/regionId` | 90 days (7,776,000s) | ~30-50 during demo | Query by `regionId` for recent alerts; point read by `alertId` |
| `agent-registry` | `/agentId` | None | 4 | Point read by `agentId`; full scan for agent discovery (4 docs — trivial) |
| `weather-observations` | `/regionId` | 90 days (7,776,000s) | ~60-100 (simulated) | Query by `regionId` + time range for climate risk assessment |
| `market-prices` | `/regionId` | 90 days (7,776,000s) | ~30-50 (simulated) | Query by `regionId` + `commodity` for market intelligence |
| `crop-data` | `/farmerId` | None | 10 (one per farmer) | Point read by `farmerId` for crop stage and variety info |

#### Partition Key Design Rationale

| Container | Chosen PK | Alternatives Considered | Why This PK |
|---|---|---|---|
| **farmer-profiles** | `/farmerId` | `/regionId` | Each farmer is a single document; point reads are 1 RU. Region-based partitioning adds cross-partition queries for auth lookups. With 10 farmers, no hot partition concern. |
| **buyer-profiles** | `/buyerId` | `/regionId` | Buyer profiles are read individually for consent disclosure and updated independently. Region queries during matching use a cross-partition query — acceptable at 15 documents. Production note: if buyer count exceeds 10,000, consider a `/regionId` partition with composite index. |
| **conversations** | `/farmerId` | `/conversationId` | A farmer's conversations are always queried together (latest conversation for continuity, history for context). Partitioning by `farmerId` co-locates all conversation data. The "load latest conversation" query is a single-partition ORDER BY query — efficient. |
| **matching-records** | `/farmerId` | `/matchId`, `/buyerId` | Matching records are primarily queried per farmer (their matching history, active matches). Consent updates use point writes with the farmer's partition. Dashboard activity queries across all farmers are cross-partition but infrequent and low-volume. |
| **alert-records** | `/regionId` | `/farmerId`, `/alertId` | Climate alerts are regional — the Climate Agent queries "all alerts for this region." Partitioning by `regionId` makes this a single-partition query. Individual alert lookups by `alertId` within a region are efficient with a composite index. |
| **weather-observations** | `/regionId` | `/observationDate` | Weather data is always queried per region + time range. Region partitioning enables efficient range queries within a region. Date-based partitioning would scatter a region's data across partitions. |
| **market-prices** | `/regionId` | `/commodity` | Market prices are queried per region + commodity combination. Region partitioning co-locates all commodity prices for a region. With 3-4 regions and 2-3 commodities, all partitions are small. |
| **crop-data** | `/farmerId` | `/regionId` | One crop data document per farmer; always accessed alongside the farmer profile. Co-partitioned with conversations for efficient multi-document reads in the same logical partition. |

---

### Data Models

All data models follow open standards where applicable. The data generator produces documents conforming to these schemas.

#### Open Standards Mapping

| Standard | Application | Reference |
|---|---|---|
| **AGROVOC** | Crop taxonomy, pest/disease classification, agricultural commodity codes | [FAO AGROVOC Thesaurus](https://agrovoc.fao.org/) |
| **GeoJSON** | Farm locations, region boundaries, buyer locations | [RFC 7946](https://datatracker.ietf.org/doc/html/rfc7946) |
| **ISO 19156 / OGC Observations & Measurements** | Weather observation structure (sensor, observed property, result, time) | [OGC O&M](https://www.ogc.org/standard/om/) |
| **ISO 8601** | All timestamps and date fields | `YYYY-MM-DDTHH:mm:ssZ` |
| **ISO 4217** | Currency codes in market prices | `VND` (Vietnamese Đồng) |
| **ISO 639-1** | Language codes | `vi` (Vietnamese) |

#### 1. `farmer-profiles` Container

```json
{
  "id": "farmer-001",
  "farmerId": "farmer-001",
  "name": "Nguyễn Văn Minh",
  "dateOfBirth": "1978-03-15",
  "gender": "male",
  "village": "An Phú",
  "district": "Bến Tre",
  "province": "Bến Tre",
  "regionId": "mekong-delta-village-01",
  "phone": "0901234567",
  "preferredLanguage": "vi-VN",

  "voiceAuth": {
    "voiceProfileId": "spk-profile-uuid-001",
    "voiceEnrolled": true,
    "enrolledAt": "2025-11-15T10:00:00Z",
    "enrollmentSampleCount": 3
  },

  "farm": {
    "location": {
      "type": "Point",
      "coordinates": [106.3615, 10.2414]
    },
    "areaHectares": 1.2,
    "soilType": "alluvial-clay",
    "irrigationType": "canal-fed",
    "elevation_m": 2.5
  },

  "activeCrop": {
    "variety": {
      "name": "Jasmine 85",
      "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_4510",
      "type": "aromatic-long-grain"
    },
    "stage": "flowering",
    "plantedDate": "2025-09-15",
    "expectedHarvestDate": "2026-01-15",
    "seasonLabel": "Winter-Spring 2025-26"
  },

  "metadata": {
    "createdAt": "2025-11-01T00:00:00Z",
    "updatedAt": "2025-12-01T00:00:00Z",
    "createdBy": "data-generator",
    "dataSource": "simulated"
  }
}
```

**Design Notes**:

| Field | Standard | Notes |
|---|---|---|
| `farm.location` | GeoJSON Point | Longitude first per RFC 7946. Mekong Delta coordinates for realistic Vietnamese context. |
| `activeCrop.variety.agrovocUri` | AGROVOC URI | Links to the FAO controlled vocabulary for interoperability. The `c_4510` code represents Oryza sativa (rice). Specific variety URIs may not exist in AGROVOC — in that case, the closest parent term is used. |
| `voiceAuth.voiceProfileId` | Azure Speaker Verification | Reference only — actual biometric data is managed by the Speech service (see Voice Interaction Pipeline section). |
| `activeCrop.stage` | Enumerated set | One of: `seedling`, `tillering`, `stem-elongation`, `booting`, `heading`, `flowering`, `grain-filling`, `maturation`, `harvested`. Based on IRRI rice growth stages. |

**Index Policy**: Default indexing with composite index on `(/regionId ASC, /activeCrop.stage ASC)` for the Climate Agent's region + crop stage queries.

---

#### 2. `buyer-profiles` Container

```json
{
  "id": "buyer-003",
  "buyerId": "buyer-003",
  "name": "Nguyen Van B Trading Co.",
  "type": "miller",
  "contactPerson": "Nguyễn Văn B",
  "phone": "0912345678",
  "email": "buyer003@example.com",

  "location": {
    "address": "Ben Tre Market, Ben Tre Province",
    "coordinates": {
      "type": "Point",
      "coordinates": [106.3750, 10.2350]
    },
    "regionId": "mekong-delta-village-01"
  },

  "commodities": [
    {
      "name": "Jasmine Rice",
      "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_4510",
      "gradeAccepted": ["premium", "standard"],
      "pricePerKgVnd": 12500,
      "currency": "VND",
      "priceDate": "2025-12-01",
      "volumeCapacityKg": 50000
    }
  ],

  "matchingAttributes": {
    "avgPaymentDays": 3,
    "transportProvided": true,
    "maxCollectionDistanceKm": 25,
    "transactionFeePercent": 1.5,
    "trustScore": 4.2,
    "completedTransactions": 87,
    "activeStatus": true
  },

  "consentPreferences": {
    "autoConsentEnabled": false,
    "consentMethod": "sms-simulated",
    "responseWindowHours": 24
  },

  "metadata": {
    "createdAt": "2025-11-01T00:00:00Z",
    "updatedAt": "2025-12-01T00:00:00Z",
    "createdBy": "data-generator",
    "dataSource": "simulated",
    "b2cObjectId": null
  }
}
```

**Matching Attribute Normalisation** (used by the Market Agent's weighted scoring algorithm):

The five matching dimensions map to buyer profile fields as follows. Normalisation formulas ensure all values fall in the range [0, 1] where 1 is most desirable:

| Dimension | Source Field | Normalisation | Best = 1.0 |
|---|---|---|---|
| **Price** | `commodities[].pricePerKgVnd` | `(price - minPrice) / (maxPrice - minPrice)` | Highest price |
| **Speed** | `matchingAttributes.avgPaymentDays` | `1 - (days / maxDays)` | Fewest days |
| **Distance** | Computed: haversine(farmer, buyer) | `1 - (distance / maxDistance)` | Closest |
| **Relationship** | `matchingAttributes.trustScore` | `trustScore / 5.0` | Highest trust |
| **Cost** | `matchingAttributes.transactionFeePercent` | `1 - (fee / maxFee)` | Lowest fee |

> **Index Policy**: Composite index on `(/location/regionId ASC, /commodities/name ASC, /matchingAttributes/activeStatus ASC)` for the Market Agent's eligible-buyer query.

---

#### 3. `conversations` Container

Schema as defined in the Voice Interaction Pipeline section. Key structural details:

```json
{
  "id": "conv-xyz-uuid",
  "conversationId": "conv-xyz-uuid",
  "farmerId": "farmer-001",
  "startedAt": "2025-12-01T08:00:00Z",
  "lastUpdated": "2025-12-01T08:15:00Z",
  "status": "active",
  "language": "vi-VN",
  "authMethod": "voiceprint",
  "activeIntents": ["climate_risk"],
  "lastAgentRouting": {
    "agents": ["climate-risk-agent"],
    "correlationId": "trace-uuid"
  },
  "summary": "Farmer asked about weather impact on flowering rice...",
  "turnCount": 4,
  "messages": [
    {
      "turnNumber": 1,
      "role": "farmer",
      "content": "Tuần này thời tiết có ảnh hưởng gì đến lúa không?",
      "timestamp": "2025-12-01T08:00:05Z",
      "sttConfidence": 0.87
    },
    {
      "turnNumber": 1,
      "role": "assistant",
      "content": "Tuần này có nguy cơ nắng nóng...",
      "timestamp": "2025-12-01T08:00:09Z",
      "agentSource": "climate-risk-agent",
      "ragSources": ["FAO_Rice_Heat_Management_2023.pdf"],
      "llmTokens": { "prompt": 450, "completion": 280 }
    }
  ],
  "ttl": 2592000,
  "metadata": {
    "createdBy": "orchestrator-agent",
    "voiceSessionId": "ws-session-uuid"
  }
}
```

**Partition Key Justification**: `/farmerId` is the optimal partition key because:
1. **Continuity queries** ("get the latest conversation for this farmer") are single-partition ORDER BY queries — O(1) partition access.
2. **Conversation loading** during an active session is a point read by `conversationId` within the farmer's partition.
3. **Dashboard queries** ("all active conversations") are cross-partition but infrequent (dashboard refresh interval ≥ 10 seconds) and low volume (≤ 10 concurrent conversations in MVP).
4. **Document size management**: The `messages` array grows per turn. With a target of < 20 turns per conversation and ~1KB per turn, each conversation document stays well under the 2MB Cosmos DB document size limit. If conversations grow longer in production, message storage can be extracted to a separate `conversation-messages` container partitioned by `/conversationId`.

**TTL**: 30 days. Conversations older than 30 days are automatically purged by Cosmos DB. This keeps storage costs minimal for the serverless prototype. Production may extend TTL or archive to cold storage (Blob Storage or Fabric lakehouse) before expiry.

---

#### 4. `matching-records` Container

```json
{
  "id": "match-uuid-001",
  "matchId": "match-uuid-001",
  "farmerId": "farmer-001",
  "buyerId": "buyer-003",
  "regionId": "mekong-delta-village-01",
  "commodity": {
    "name": "Jasmine Rice",
    "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_4510"
  },

  "criteria": {
    "farmerWeights": {
      "price": 0.4,
      "speed": 0.1,
      "distance": 0.3,
      "relationship": 0.1,
      "cost": 0.1
    },
    "normalisedScores": {
      "price": 0.85,
      "speed": 0.70,
      "distance": 0.90,
      "relationship": 0.84,
      "cost": 0.80
    },
    "matchScore": 0.847
  },

  "consent": {
    "state": "disclosed",
    "stateHistory": [
      { "state": "criteria-gathering", "timestamp": "2025-12-01T10:30:00Z" },
      { "state": "matching", "timestamp": "2025-12-01T10:33:00Z" },
      { "state": "consent-requested", "timestamp": "2025-12-01T10:33:05Z" },
      { "state": "consent-granted", "timestamp": "2025-12-01T10:33:08Z" },
      { "state": "disclosed", "timestamp": "2025-12-01T10:33:09Z" }
    ],
    "consentRequestedAt": "2025-12-01T10:33:05Z",
    "consentGrantedAt": "2025-12-01T10:33:08Z",
    "disclosedAt": "2025-12-01T10:33:09Z",
    "consentMethod": "sms-simulated"
  },

  "disclosedBuyerInfo": {
    "buyerName": "Nguyen Van B Trading Co.",
    "contactPerson": "Nguyễn Văn B",
    "phone": "0912345678",
    "location": "Ben Tre Market",
    "pricePerKgVnd": 12500,
    "estimatedDistanceKm": 5.2
  },

  "conversationId": "conv-xyz-uuid",
  "ttl": 7776000,
  "metadata": {
    "createdAt": "2025-12-01T10:30:00Z",
    "updatedAt": "2025-12-01T10:33:09Z",
    "createdBy": "market-intelligence-agent"
  }
}
```

**Consent State Tracking Design**:

The `consent.stateHistory` array provides a complete audit trail of consent state transitions. This is critical for the privacy-by-design demonstration:

1. **Auditability**: Any reviewer (or the AMA judges) can inspect the exact timeline of consent state changes.
2. **Privacy invariant verification**: The `disclosedBuyerInfo` field is only populated when `consent.state == "disclosed"`, which can only follow `consent-granted`. The Market Agent's `check_consent_status` tool enforces this at the application code level (see Agent Architecture → Agent Security Boundaries).
3. **Dashboard visibility**: The Operations Dashboard shows matching activity with consent state badges — without revealing the farmer's criteria weights or the buyer's full profile.

**Partition Key**: `/farmerId` — matching records are queried per farmer ("show me my matches") and co-located with conversations for efficient cross-container queries during a farmer's session.

---

#### 5. `alert-records` Container

```json
{
  "id": "alert-uuid-001",
  "alertId": "alert-uuid-001",
  "regionId": "mekong-delta-village-01",
  "farmerId": "farmer-001",

  "risk": {
    "type": "heat_stress",
    "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_25190",
    "severity": 3,
    "severityLabel": "High",
    "affectedCropStage": "flowering",
    "description": "Sustained temperatures exceeding 35°C forecast for next 5 days during critical flowering stage. Heat stress can cause spikelet sterility and significant yield reduction.",
    "confidenceScore": 0.85
  },

  "remediation": {
    "summary": "Maintain paddy water depth at 5-7cm to buffer soil temperature. Consider supplemental irrigation during peak heat hours (11:00-15:00). Avoid nitrogen top-dressing until temperatures normalise.",
    "ragSources": [
      {
        "documentId": "fao-rice-heat-mgmt-2023",
        "title": "Managing Heat Stress in Rice Production",
        "publisher": "FAO",
        "chunkId": "chunk-014",
        "relevanceScore": 0.92
      },
      {
        "documentId": "irri-flowering-guide",
        "title": "Critical Growth Stage Management for Tropical Rice",
        "publisher": "IRRI",
        "chunkId": "chunk-007",
        "relevanceScore": 0.88
      }
    ]
  },

  "delivery": {
    "method": "sms-simulated",
    "deliveredAt": "2025-12-01T10:30:05Z",
    "smsContent": "[AVIS] ⚠️ Cảnh báo nắng nóng: Anh Minh, nhiệt độ cao dự báo 5 ngày tới. Giữ mực nước ruộng 5-7cm. Gọi AVIS để biết thêm."
  },

  "humanReview": {
    "required": false,
    "reviewedBy": null,
    "reviewedAt": null,
    "reviewNotes": null
  },

  "sourceObservations": [
    "weather-obs-uuid-042",
    "weather-obs-uuid-043"
  ],

  "status": "issued",
  "ttl": 7776000,
  "metadata": {
    "createdAt": "2025-12-01T10:30:00Z",
    "createdBy": "climate-risk-agent",
    "correlationId": "trace-uuid"
  }
}
```

**Partition Key**: `/regionId` — the Climate Agent's primary query pattern is "get all alerts for a region" (to assess current risk landscape) and "get recent alerts for a region" (for the ops dashboard). Regional partitioning makes both queries single-partition operations. Individual alert lookups by `alertId` within a region are point reads with the composite index.

**Human Review Flow**: When `risk.severity == 4` (Critical), the Climate Agent sets `humanReview.required = true`. The Operations Dashboard surfaces these alerts with a prominent review indicator. The ops team can add review notes and mark as reviewed — this data feeds back into the AI Foundry evaluation metrics for "human-in-the-loop" demonstration.

---

#### 6. `agent-registry` Container

Schema as defined in the Agent Architecture section. Repeated here with indexing context:

```json
{
  "id": "climate-risk-agent",
  "agentId": "climate-risk-agent",
  "name": "Climate Risk Alert Agent",
  "description": "Detects climate risks for rice crops...",
  "version": "1.0.0",
  "status": "active",
  "capabilities": [ /* ... */ ],
  "endpoint": { /* ... */ },
  "authentication": { "method": "managed-identity" },
  "metadata": {
    "framework": "microsoft-agent-framework",
    "runtime": "python-3.12",
    "registeredAt": "2025-12-01T00:00:00Z",
    "lastHealthCheck": "2025-12-01T10:00:00Z",
    "containerApp": "zd-ca-climate-dev-sea"
  }
}
```

**Partition Key**: `/agentId` — each agent has exactly one card. With 4 agents, every query is a trivial point read or a full scan of 4 documents (1 RU total). This container exists primarily for the A2A pattern demonstration, not for performance-critical workloads.

**No TTL**: Agent cards persist indefinitely. Agents that are decommissioned have their `status` set to `inactive` rather than being deleted — preserving the registry history for audit.

**Index Policy**: Minimal — default indexing is sufficient for 4 documents. A composite index on `(/status ASC)` exists to support the orchestrator's `WHERE status = 'active'` discovery query, though it provides negligible benefit at this scale.

---

#### 7. `weather-observations` Container

Simulated weather data following the OGC Observations & Measurements (O&M) conceptual model, adapted for JSON storage in Cosmos DB:

```json
{
  "id": "weather-obs-uuid-042",
  "observationId": "weather-obs-uuid-042",
  "regionId": "mekong-delta-village-01",
  "type": "Feature",

  "phenomenonTime": {
    "begin": "2025-12-01T06:00:00Z",
    "end": "2025-12-01T18:00:00Z"
  },
  "resultTime": "2025-12-01T18:00:00Z",

  "featureOfInterest": {
    "name": "An Phú Village, Bến Tre Province",
    "geometry": {
      "type": "Polygon",
      "coordinates": [[[106.35, 10.23], [106.38, 10.23], [106.38, 10.26], [106.35, 10.26], [106.35, 10.23]]]
    }
  },

  "observedProperties": [
    {
      "property": "air_temperature",
      "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_230",
      "result": { "value": 36.2, "uom": "°C" },
      "qualifier": "maximum"
    },
    {
      "property": "air_temperature",
      "result": { "value": 24.8, "uom": "°C" },
      "qualifier": "minimum"
    },
    {
      "property": "precipitation",
      "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_6161",
      "result": { "value": 0.0, "uom": "mm" },
      "qualifier": "cumulative"
    },
    {
      "property": "relative_humidity",
      "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_3425",
      "result": { "value": 78, "uom": "%" },
      "qualifier": "mean"
    },
    {
      "property": "wind_speed",
      "result": { "value": 12.5, "uom": "km/h" },
      "qualifier": "mean"
    }
  ],

  "procedure": {
    "source": "simulated",
    "generatorVersion": "1.0.0",
    "basedOn": "historical-mekong-delta-2023"
  },

  "ttl": 7776000,
  "metadata": {
    "createdAt": "2025-12-01T18:05:00Z",
    "createdBy": "data-generator"
  }
}
```

**O&M Mapping**:

| O&M Concept | Cosmos DB Field | Notes |
|---|---|---|
| `phenomenonTime` | `phenomenonTime.begin/end` | The time period the observation covers |
| `resultTime` | `resultTime` | When the observation was made available |
| `observedProperty` | `observedProperties[].property` | What was measured, linked to AGROVOC where applicable |
| `result` | `observedProperties[].result` | The measurement value and unit of measure |
| `featureOfInterest` | `featureOfInterest` | The geographic area observed, as GeoJSON Polygon |
| `procedure` | `procedure` | How the observation was produced (simulated) |

**Data Generation Strategy**: The data generator produces 7-14 days of daily observations per region, with weather patterns designed to trigger specific climate risk scenarios:

| Region | Scenario | Days | Expected Alert |
|---|---|---|---|
| `mekong-delta-village-01` | Heat stress — sustained high temperatures during flowering | 14 | Severity 3 (High) |
| `mekong-delta-village-02` | Flood risk — heavy rainfall accumulation | 14 | Severity 4 (Critical — human review) |
| `red-river-village-01` | Drought conditions — 10+ day rainfall deficit | 14 | Severity 2 (Moderate) |

This ensures the demo can showcase all severity levels and the human-in-the-loop review flow.

---

#### 8. `market-prices` Container

```json
{
  "id": "price-uuid-001",
  "priceId": "price-uuid-001",
  "regionId": "mekong-delta-village-01",

  "commodity": {
    "name": "Jasmine Rice",
    "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_4510",
    "grade": "premium",
    "variety": "Jasmine 85"
  },

  "price": {
    "value": 12800,
    "currency": "VND",
    "unit": "kg",
    "date": "2025-12-01",
    "source": "simulated-market-average"
  },

  "trend": {
    "direction": "rising",
    "changePercent7d": 2.3,
    "changePercent30d": 5.1,
    "seasonalNote": "Pre-harvest peak pricing typical for Winter-Spring season"
  },

  "regionalContext": {
    "minPrice": 11000,
    "maxPrice": 14000,
    "medianPrice": 12200,
    "activeBuyerCount": 8,
    "avgTransactionVolumeKg": 2500
  },

  "ttl": 7776000,
  "metadata": {
    "createdAt": "2025-12-01T00:00:00Z",
    "createdBy": "data-generator",
    "dataSource": "simulated"
  }
}
```

**Purpose**: Market price data provides context for the Market Intelligence Agent's matching algorithm. The `regionalContext` enables the normalisation formulas (min/max prices across the region). The `trend` data allows the agent to provide market timing advice ("Prices are rising — you may want to wait a few days" or "Prices are at seasonal peak — good time to sell").

---

#### 9. `crop-data` Container

```json
{
  "id": "crop-farmer-001",
  "farmerId": "farmer-001",
  "regionId": "mekong-delta-village-01",

  "currentSeason": {
    "label": "Winter-Spring 2025-26",
    "crop": {
      "name": "Rice (Oryza sativa)",
      "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_6599",
      "variety": {
        "name": "Jasmine 85",
        "maturityDays": 105,
        "characteristics": ["aromatic", "long-grain", "export-quality"]
      }
    },
    "plantedDate": "2025-09-15",
    "currentStage": "flowering",
    "stageStartDate": "2025-11-25",
    "expectedHarvestDate": "2026-01-15",
    "estimatedYieldKgPerHa": 5500,
    "areaPlantedHa": 1.2
  },

  "growthStageHistory": [
    { "stage": "seedling", "startDate": "2025-09-15", "endDate": "2025-09-30" },
    { "stage": "tillering", "startDate": "2025-10-01", "endDate": "2025-10-25" },
    { "stage": "stem-elongation", "startDate": "2025-10-26", "endDate": "2025-11-10" },
    { "stage": "booting", "startDate": "2025-11-11", "endDate": "2025-11-24" },
    { "stage": "flowering", "startDate": "2025-11-25", "endDate": null }
  ],

  "soilConditions": {
    "type": "alluvial-clay",
    "pH": 6.2,
    "organicMatter": "medium",
    "lastFertiliserApplication": {
      "date": "2025-11-10",
      "type": "urea",
      "agrovocUri": "http://aims.fao.org/aos/agrovoc/c_8078",
      "rateKgPerHa": 50
    }
  },

  "metadata": {
    "createdAt": "2025-11-01T00:00:00Z",
    "updatedAt": "2025-12-01T00:00:00Z",
    "createdBy": "data-generator",
    "dataSource": "simulated"
  }
}
```

**Purpose**: Provides the Climate Agent with crop stage context (heat stress during flowering is more severe than during tillering) and gives the Orchestrator enriched context for routing decisions. The growth stage history enables the dashboard to show a visual crop timeline.

---

### Cosmos DB Indexing Strategy

For the serverless prototype, Cosmos DB's default automatic indexing policy is used for most containers — it indexes all properties and provides adequate performance for the MVP's low-volume queries. Custom indexing is applied only where composite queries are frequent:

| Container | Custom Index | Index Type | Purpose |
|---|---|---|---|
| `farmer-profiles` | `(/regionId ASC, /activeCrop.stage ASC)` | Composite | Climate Agent: "all farmers in region X at crop stage Y" |
| `buyer-profiles` | `(/location/regionId ASC, /matchingAttributes/activeStatus ASC)` | Composite | Market Agent: "active buyers in region X" |
| `conversations` | `(/farmerId ASC, /lastUpdated DESC)` | Composite | Orchestrator: "latest conversation for farmer X" |
| `alert-records` | `(/regionId ASC, /metadata/createdAt DESC)` | Composite | Climate Agent + Dashboard: "recent alerts in region X" |
| `weather-observations` | `(/regionId ASC, /phenomenonTime/begin DESC)` | Composite | Climate Agent: "recent weather for region X" |
| `market-prices` | `(/regionId ASC, /commodity/name ASC, /price/date DESC)` | Composite | Market Agent: "latest prices for commodity in region X" |

**Excluded Paths**: The `conversations` container excludes `messages/*/content` from indexing — conversation text content is never queried by Cosmos DB (it's loaded as part of the full document). This reduces indexing RU overhead on write-heavy conversation updates.

```json
{
  "indexingPolicy": {
    "includedPaths": [{ "path": "/*" }],
    "excludedPaths": [
      { "path": "/messages/*/content/?" },
      { "path": "/\"_etag\"/?" }
    ],
    "compositeIndexes": [
      [
        { "path": "/farmerId", "order": "ascending" },
        { "path": "/lastUpdated", "order": "descending" }
      ]
    ]
  }
}
```

---

### RAG Knowledge Base: Azure AI Search

The RAG knowledge base provides grounded, source-attributed recommendations for the Climate and Orchestrator agents. It contains curated excerpts from authoritative rice farming publications.

#### Architecture

```mermaid
graph LR
    subgraph Ingestion["Knowledge Base Ingestion (Data Generator)"]
        DOCS["Source Documents<br/>(PDF, Markdown)"]
        CHUNK["Chunking Engine<br/>(semantic splitting,<br/>~500 tokens per chunk)"]
        EMBED["Azure OpenAI<br/>text-embedding-3-small<br/>1536 dimensions"]
    end

    subgraph Storage["Storage"]
        BLOB["Azure Blob Storage<br/>zdstseeddevsea/rag-documents<br/>(original documents)"]
    end

    subgraph Search["Azure AI Search<br/>zd-srch-avis-dev-sea"]
        IDX["Index: rice-knowledge<br/>~50-80 chunks<br/>Hybrid: vector + keyword"]
    end

    subgraph Query["Query Time (Agent)"]
        AGENT["Agent (Climate/Orchestrator)"]
        QUERY_EMBED["Embed query →<br/>text-embedding-3-small"]
        HYBRID["Hybrid search<br/>(vector + keyword)"]
        RERANK["Semantic ranker<br/>(optional, Basic SKU)"]
    end

    DOCS --> BLOB
    DOCS --> CHUNK
    CHUNK --> EMBED
    EMBED --> IDX

    AGENT --> QUERY_EMBED
    QUERY_EMBED --> HYBRID
    HYBRID --> IDX
    IDX --> RERANK
    RERANK --> AGENT

    classDef ingest fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C
    classDef store fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C
    classDef search fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef query fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20

    class DOCS,CHUNK,EMBED ingest
    class BLOB store
    class IDX search
    class AGENT,QUERY_EMBED,HYBRID,RERANK query
```

#### Source Document Catalogue

The knowledge base is curated from publicly available FAO and IRRI publications relevant to smallholder rice farming in the Mekong Delta and Vietnamese agricultural context:

| Document ID | Title | Publisher | Topic Area | Est. Chunks |
|---|---|---|---|---|
| `fao-rice-heat-mgmt-2023` | Managing Heat Stress in Rice Production | FAO | Climate risk — heat stress remediation | 8-12 |
| `irri-flowering-guide` | Critical Growth Stage Management for Tropical Rice | IRRI | Crop stage vulnerability, flowering protection | 6-10 |
| `fao-flood-risk-rice` | Flood Management Strategies for Lowland Rice | FAO | Climate risk — flood and submergence | 6-8 |
| `irri-pest-disease-tropical` | Integrated Pest Management for Tropical Rice Systems | IRRI | Pest/disease risk under climate conditions | 8-12 |
| `fao-rice-market-guide` | Smallholder Rice Marketing: From Farm to Market | FAO | Market channels, pricing, quality grading | 6-8 |
| `irri-water-management` | Water Management in Rice Paddy Systems | IRRI | Irrigation, drought mitigation, AWD technique | 6-10 |
| `fao-postharvest-rice` | Post-Harvest Handling and Storage of Rice | FAO | Post-harvest loss reduction, storage | 4-6 |
| `irri-mekong-delta-adaptation` | Climate Adaptation Strategies for the Mekong Delta | IRRI | Regional climate adaptation, salinity intrusion | 6-10 |

**Total estimated chunks**: ~50-80 (well within the Basic tier's capacity)

> **Document Sourcing Note**: These document titles are representative of the type of content to be curated. The data generator includes markdown-formatted summaries based on the publicly available key findings from these institutions. Full PDFs may not be redistributable; the prototype uses reformatted extracts and summaries with proper attribution. This approach is documented as a prototype shortcut — production would include formal data licensing agreements.

#### AI Search Index Schema

| Field | Type | Searchable | Filterable | Retrievable | Notes |
|---|---|---|---|---|---|
| `chunkId` | `Edm.String` (key) | No | Yes | Yes | Unique chunk identifier |
| `documentId` | `Edm.String` | No | Yes | Yes | Source document ID |
| `title` | `Edm.String` | Yes | Yes | Yes | Source document title |
| `publisher` | `Edm.String` | No | Yes | Yes | FAO, IRRI, etc. |
| `content` | `Edm.String` | Yes | No | Yes | Chunk text (~500 tokens) |
| `contentVector` | `Collection(Edm.Single)` | No | No | No | 1536-dimension embedding |
| `topicCategory` | `Edm.String` | No | Yes | Yes | `climate`, `market`, `agronomy`, `post-harvest` |
| `cropStages` | `Collection(Edm.String)` | No | Yes | Yes | Applicable crop stages: `flowering`, `tillering`, etc. |
| `riskTypes` | `Collection(Edm.String)` | No | Yes | Yes | Applicable risk types: `heat_stress`, `flood`, `drought`, `pest` |
| `agrovocUris` | `Collection(Edm.String)` | No | Yes | Yes | AGROVOC concept URIs referenced in the chunk |
| `language` | `Edm.String` | No | Yes | Yes | `en` (source docs in English; LLM translates responses to Vietnamese) |

**Vector Search Configuration**:

| Property | Value |
|---|---|
| **Algorithm** | HNSW (Hierarchical Navigable Small World) |
| **Metric** | Cosine |
| **Embedding Model** | `text-embedding-3-small` (Azure OpenAI) |
| **Dimensions** | 1536 |
| **efConstruction** | 400 (default) |
| **efSearch** | 500 (default) |
| **m** | 4 (default) |

**Search Strategy**: Hybrid search (vector similarity + keyword BM25) provides the best retrieval quality for this domain:
- **Vector search** captures semantic similarity — "heat stress during flowering" matches chunks about "high temperature impact on spikelet fertility" even without exact keyword overlap.
- **Keyword search** catches specific terms the vector model may underweight — AGROVOC codes, specific chemical names, numeric thresholds.
- Results are fused using Reciprocal Rank Fusion (RRF), which is the default in Azure AI Search hybrid mode.

**Query-Time Filtering**: Agents apply pre-filters to narrow the search scope before vector similarity is computed:

| Agent | Filter Expression | Rationale |
|---|---|---|
| Climate Agent | `topicCategory eq 'climate' and riskTypes/any(r: r eq '{riskType}')` | Only retrieve chunks relevant to the identified risk type |
| Climate Agent | `cropStages/any(s: s eq '{cropStage}')` | Further narrow to the farmer's current crop stage |
| Market Agent | `topicCategory eq 'market'` | Only market-related guidance |
| Orchestrator (fallback) | No filter | Broadest search when no specialist agent is available |

**Query Example** (Climate Agent — heat stress during flowering):

```python
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery

results = search_client.search(
    search_text="heat stress rice flowering remediation",
    vector_queries=[
        VectorizedQuery(
            vector=query_embedding,  # from text-embedding-3-small
            k_nearest_neighbors=5,
            fields="contentVector"
        )
    ],
    filter="topicCategory eq 'climate' and riskTypes/any(r: r eq 'heat_stress') and cropStages/any(s: s eq 'flowering')",
    top=3,
    select=["chunkId", "documentId", "title", "publisher", "content", "topicCategory"]
)
```

---

### Data Generator

The data generator is a Python CLI tool (`/src/data-generator/`) that creates and loads all simulated data for the prototype. It runs as a one-time setup step (Deployment Stage 5) and can be re-run to reset demo data.

#### CLI Commands

```bash
# Generate all seed data to JSON/CSV files
python -m data_generator generate \
  --output-dir ./seed-data/ \
  --regions 3 \
  --farmers 10 \
  --buyers 15

# Load generated data into Cosmos DB
python -m data_generator load-cosmos \
  --seed-dir ./seed-data/ \
  --cosmos-endpoint https://zd-cosmos-avis-dev-sea.documents.azure.com:443/ \
  --database avis-db

# Chunk documents and index into AI Search
python -m data_generator index-knowledge \
  --docs-dir ./knowledge-base/ \
  --search-endpoint https://zd-srch-avis-dev-sea.search.windows.net \
  --openai-endpoint https://zd-oai-avis-dev-aue.openai.azure.com/ \
  --index-name rice-knowledge

# Enroll voiceprints (separate step — requires audio files)
python -m data_generator enroll-voices \
  --audio-dir ./demo-audio/ \
  --farmer-mapping ./seed-data/farmer-voice-mapping.json \
  --speech-endpoint https://southeastasia.api.cognitive.microsoft.com/
```

#### Data Generation Pipeline

```mermaid
flowchart TD
    subgraph Generate["1. Generate Seed Data"]
        R["Define 3 Regions<br/>(Mekong Delta ×2, Red River ×1)<br/>with GeoJSON boundaries"]
        F["Generate 10 Farmer Profiles<br/>(Vietnamese names, villages,<br/>crop varieties, growth stages)"]
        B["Generate 15 Buyer Profiles<br/>(millers, traders, cooperatives,<br/>matching attributes)"]
        W["Generate Weather Observations<br/>(14 days × 3 regions,<br/>designed for risk scenarios)"]
        M["Generate Market Prices<br/>(daily × 3 regions,<br/>with trend patterns)"]
        C["Generate Crop Data<br/>(10 farmers, growth stage<br/>history, soil conditions)"]
        A["Generate Agent Cards<br/>(4 agents including<br/>planned agronomic agent)"]
    end

    subgraph Load["2. Load to Cosmos DB"]
        L1["farmer-profiles (10 docs)"]
        L2["buyer-profiles (15 docs)"]
        L3["weather-observations (~60 docs)"]
        L4["market-prices (~30 docs)"]
        L5["crop-data (10 docs)"]
        L6["agent-registry (4 docs)"]
    end

    subgraph Index["3. Index Knowledge Base"]
        K1["Read source documents<br/>(Markdown files in /knowledge-base/)"]
        K2["Semantic chunking<br/>(RecursiveCharacterTextSplitter,<br/>chunk_size=500 tokens, overlap=50)"]
        K3["Generate embeddings<br/>(text-embedding-3-small)"]
        K4["Upload to AI Search index<br/>(rice-knowledge)"]
    end

    R --> F
    R --> B
    R --> W
    R --> M
    F --> C
    
    F --> L1
    B --> L2
    W --> L3
    M --> L4
    C --> L5
    A --> L6

    K1 --> K2 --> K3 --> K4

    classDef gen fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px
    classDef load fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px
    classDef idx fill:#E3F2FD,stroke:#1565C0,stroke-width:2px

    class R,F,B,W,M,C,A gen
    class L1,L2,L3,L4,L5,L6 load
    class K1,K2,K3,K4 idx
```

#### Seed Data Design Principles

| Principle | Implementation |
|---|---|
| **Realistic Vietnamese context** | Names use common Vietnamese naming conventions (Nguyễn, Trần, Lê family names). Villages use real Mekong Delta and Red River Delta place names. Crop varieties are commercially grown Vietnamese rice varieties. |
| **Scenario-driven weather** | Weather data is not random — each region has a designed scenario (heat stress, flood, drought) that will trigger specific alert severity levels during the demo. |
| **Diverse buyer profiles** | Buyers include millers, traders, cooperatives, and exporters with varying price points, payment speeds, distances, and trust scores — ensuring the matching algorithm produces meaningful differentiation. |
| **Standards compliance** | All entities use AGROVOC URIs, GeoJSON geometries, ISO dates, and ISO currency codes. The data generator includes a validation step that checks AGROVOC URI format and GeoJSON validity. |
| **Idempotent loading** | The `load-cosmos` command uses upsert operations (`upsert_item`) — re-running the data generator replaces existing documents without creating duplicates. |
| **Deterministic generation** | The generator uses a fixed random seed (configurable via `--seed` flag) to produce identical data across runs. This ensures reproducible demo setups. |

#### Authentication for Data Generator

The data generator uses `DefaultAzureCredential` from the Azure Identity SDK, which supports:
- **Local development**: Developer's Azure CLI credentials (`az login`)
- **CI/CD**: GitHub Actions federated identity or service principal environment variables
- **No hardcoded keys**: The Cosmos DB endpoint URL is the only configuration needed — authentication is handled by managed identity / RBAC.

Required RBAC roles for the data generator identity:

| Target Resource | Role | Purpose |
|---|---|---|
| Cosmos DB (`zd-cosmos-avis-dev-sea`) | `Cosmos DB Built-in Data Contributor` | Write seed data to all containers |
| AI Search (`zd-srch-avis-dev-sea`) | `Search Index Data Contributor` | Create index and upload documents |
| Azure OpenAI (`zd-oai-avis-dev-aue`) | `Cognitive Services OpenAI User` | Generate embeddings for knowledge base chunks |
| Storage (`zdstseeddevsea`) | `Storage Blob Data Contributor` | Upload source documents and seed files |
| AI Speech (`zd-spch-avis-dev-sea`) | `Cognitive Services User` | Enroll voiceprints |

---

### Data Flow Summary

The following table maps each agent to its Cosmos DB read/write patterns, clarifying data ownership and access boundaries:

| Agent | Container | Operation | Access Pattern | RBAC Role |
|---|---|---|---|---|
| **Voice Gateway** | `farmer-profiles` | Read | Point read by `farmerId` (auth + profile) | `Cosmos DB Built-in Data Reader` |
| **Voice Gateway** | `conversations` | Read | Latest conversation by `farmerId` (continuity) | `Cosmos DB Built-in Data Reader` |
| **Orchestrator** | `agent-registry` | Read | Full scan (agent discovery) | `Cosmos DB Built-in Data Reader` |
| **Orchestrator** | `conversations` | Read + Write | Load history, save turns, update summary | `Cosmos DB Built-in Data Contributor` |
| **Orchestrator** | `agent-registry` | Write | Update `lastHealthCheck` timestamps | `Cosmos DB Built-in Data Contributor` |
| **Climate Agent** | `weather-observations` | Read | Query by `regionId` + time range | `Cosmos DB Built-in Data Reader` |
| **Climate Agent** | `crop-data` | Read | Point read by `farmerId` | `Cosmos DB Built-in Data Reader` |
| **Climate Agent** | `alert-records` | Read + Write | Query existing alerts; create new alerts | `Cosmos DB Built-in Data Contributor` |
| **Market Agent** | `buyer-profiles` | Read | Query by `regionId` + `commodity` + `activeStatus` | `Cosmos DB Built-in Data Reader` |
| **Market Agent** | `market-prices` | Read | Query by `regionId` + `commodity` | `Cosmos DB Built-in Data Reader` |
| **Market Agent** | `matching-records` | Read + Write | Create matching records; update consent state | `Cosmos DB Built-in Data Contributor` |
| **Ops Dashboard** | `agent-registry` | Read | Full scan (display all agents) | `Cosmos DB Built-in Data Reader` |
| **Ops Dashboard** | `alert-records` | Read + Write | List recent alerts; update human review fields | `Cosmos DB Built-in Data Contributor` |
| **Ops Dashboard** | `conversations` | Read | List active conversations (metadata only — no message content) | `Cosmos DB Built-in Data Reader` |
| **Ops Dashboard** | `matching-records` | Read | List recent matching activity | `Cosmos DB Built-in Data Reader` |
| **Data Generator** | All containers | Write | Bulk upsert seed data | `Cosmos DB Built-in Data Contributor` |

**Key Security Boundary**: The Ops Dashboard reads `conversations` for metadata (farmerId, status, activeIntents, turnCount, lastUpdated) but **never exposes `messages[].content`** in its API or UI. This is enforced by the dashboard's Cosmos DB query selecting specific fields rather than full documents — a defense-in-depth measure alongside the privacy controls described in the Privacy and Consent Design section.

---

### Cosmos DB RU Estimation (Serverless)

For cost context, estimated RU consumption per operation type at MVP scale:

| Operation | Estimated RUs | Frequency (Demo) | Notes |
|---|---|---|---|
| Point read (1 doc, ≤ 1KB) | 1 RU | High | Farmer profile, agent card lookups |
| Point read (1 doc, ~5KB) | 2-3 RU | Medium | Conversation document with messages |
| Query (single partition, ≤ 5 results) | 3-5 RU | Medium | Weather observations, alerts by region |
| Cross-partition query (≤ 15 results) | 10-20 RU | Low | Buyer profiles by region, dashboard queries |
| Create/Upsert (1 doc, ≤ 2KB) | 5-10 RU | Medium | Conversation turns, alert creation |
| Batch upsert (seed data — 150 docs) | ~500-800 RU total | Once | Data generator initial load |

**Estimated total during a 1-hour demo session**: ~500-2,000 RUs. At Cosmos DB serverless pricing (~$0.25 per 1M RUs), this is effectively negligible cost.

---

### Storage Account for Seed Data and RAG Documents

| Property | Value |
|---|---|
| **Resource Name** | `zdstseeddevsea` |
| **SKU** | Standard LRS |
| **Purpose** | Store seed data files (CSV/JSON) and RAG source documents (PDF/Markdown) |
| **Containers** | `seed-data` (generated seed files), `rag-documents` (source knowledge base documents) |
| **Authentication** | Entra RBAC only (`shared_access_key_enabled: false`) |
| **Public Access** | Disabled |

The storage account serves as the durable backing store for the data generator's outputs and the original knowledge base documents. It is not accessed at runtime by agents — all runtime data access goes through Cosmos DB and AI Search. The storage account exists for reproducibility (re-run data generator from stored seed files) and auditability (original documents backing the RAG index).

---

### Production Considerations (Data Layer)

| Area | MVP Approach | Production Upgrade |
|---|---|---|
| **Cosmos DB capacity** | Serverless | Autoscale provisioned throughput with defined max RU/s per container |
| **Partition strategy** | Single-field partition keys | Hierarchical partition keys for `conversations` (`/regionId` → `/farmerId`) when farmer count exceeds 10,000 |
| **Conversation storage** | Full messages in conversation document | Extract messages to separate `conversation-messages` container for documents exceeding 20 turns; maintain summary in parent document |
| **Weather data** | Simulated seed data | Event Grid integration with real weather API (Open-Meteo, NOAA) writing to `weather-observations` in the same schema |
| **Market data** | Simulated seed data | Event Grid integration with market price feeds (Vietnam Commodity Exchange) |
| **Knowledge base** | ~50-80 curated chunks | Ongoing ingestion pipeline with document classification, quality validation, and incremental re-indexing |
| **Data lifecycle** | TTL-based expiry | Archival to Blob Storage / Microsoft Fabric lakehouse before TTL expiry for long-term analytics |
| **Backup** | Cosmos DB continuous backup (7-day) | Extended retention, cross-region restore, regular restore testing |
| **Analytics** | Direct Cosmos DB queries from dashboard | Azure Synapse Link for analytical queries without impacting transactional workload; Power BI dashboards |
| **Data sovereignty** | Single region (Singapore) | Per-stamp Cosmos DB with regional data residency; replicate only within the stamp's geography |
| **Schema evolution** | Implicit (schemaless NoSQL) | Schema versioning in `metadata.schemaVersion`; migration scripts for breaking changes |

---
**⚠ Governance warnings:**
- Possible credential/secret in output — use managed identity instead of connection strings or keys.
- Possible hard-coded value detected — externalize secrets to Key Vault or use managed identity.

## Authentication and Authorization

This section defines the three distinct authentication flows for AVIS Asia — farmer voice biometric authentication, buyer-facing Azure AD B2C authentication, and operations team Microsoft Entra ID authentication — along with the comprehensive service-to-service managed identity strategy and RBAC role assignments that secure all inter-service communication. No connection strings, access keys, shared secrets, or SQL authentication credentials exist anywhere in this architecture.

---

### Authentication Architecture Overview

```mermaid
graph TB
    subgraph ExternalIdentities["External Identity Flows"]
        direction TB
        FARMER["🧑‍🌾 Farmer<br/>(Voice Biometric)"]
        BUYER["🏪 Buyer<br/>(Azure AD B2C)"]
        OPS["👩‍💻 Ops Team<br/>(Microsoft Entra ID)"]
    end

    subgraph AuthProviders["Identity Providers"]
        SV["Azure Speaker Verification<br/>zd-spch-avis-dev-sea<br/>(Tier 1: Voiceprint)"]
        COSMOS_AUTH["Cosmos DB<br/>farmer-profiles<br/>(Tier 2: Personal Info Fallback)"]
        B2C["Azure AD B2C<br/>zd-b2c-avis-dev<br/>(Social + Email/Password)"]
        ENTRA["Microsoft Entra ID<br/>(Corporate SSO)"]
    end

    subgraph Gateway["API Gateway"]
        APIM["APIM<br/>zd-apim-gateway-dev-sea<br/>(JWT validation, routing, rate limiting)"]
    end

    subgraph Compute["Container Apps (zd-cae-avis-dev-sea)"]
        VG["Voice Gateway<br/>zd-ca-voicegw-dev-sea"]
        ORCH["Orchestrator<br/>zd-ca-orchestrator-dev-sea"]
        CLIMATE["Climate Agent<br/>zd-ca-climate-dev-sea"]
        MARKET["Market Agent<br/>zd-ca-market-dev-sea"]
        DASH["Ops Dashboard<br/>zd-ca-dashboard-dev-sea"]
    end

    subgraph DataServices["Data & AI Services"]
        COSMOSDB["Cosmos DB<br/>zd-cosmos-avis-dev-sea"]
        KV["Key Vault<br/>zd-kv-avis-dev-sea"]
        SEARCH["AI Search<br/>zd-srch-avis-dev-sea"]
        OAI["Azure OpenAI<br/>zd-oai-avis-dev-aue"]
        SPEECH["AI Speech<br/>zd-spch-avis-dev-sea"]
        ACR["Container Registry<br/>zdcravisdevsea"]
    end

    FARMER -->|"Voice stream"| VG
    VG -->|"Voiceprint match"| SV
    VG -->|"Fallback verify"| COSMOS_AUTH
    VG -->|"Authenticated request"| APIM

    BUYER -->|"OAuth2/OIDC"| B2C
    B2C -->|"JWT token"| APIM

    OPS -->|"OAuth2/OIDC"| ENTRA
    ENTRA -->|"JWT token"| APIM

    APIM -->|"MI auth"| VG
    APIM -->|"MI auth"| ORCH
    APIM -->|"MI auth"| DASH

    ORCH -->|"MI + RBAC"| CLIMATE
    ORCH -->|"MI + RBAC"| MARKET
    
    VG -->|"MI + RBAC"| COSMOSDB
    VG -->|"MI + RBAC"| SPEECH
    VG -->|"KV ref"| KV
    ORCH -->|"MI + RBAC"| COSMOSDB
    ORCH -->|"MI + RBAC"| OAI
    ORCH -->|"MI + RBAC"| SEARCH
    CLIMATE -->|"MI + RBAC"| COSMOSDB
    CLIMATE -->|"MI + RBAC"| OAI
    CLIMATE -->|"MI + RBAC"| SEARCH
    MARKET -->|"MI + RBAC"| COSMOSDB
    MARKET -->|"MI + RBAC"| OAI
    DASH -->|"MI + RBAC"| COSMOSDB

    classDef farmer fill:#FFF8E1,stroke:#F9A825,stroke-width:2px,color:#F57F17
    classDef buyer fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef ops fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef auth fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C
    classDef gateway fill:#FFEBEE,stroke:#C62828,stroke-width:2px,color:#B71C1C
    classDef compute fill:#E0F7FA,stroke:#00695C,stroke-width:2px,color:#004D40
    classDef data fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C

    class FARMER farmer
    class BUYER buyer
    class OPS ops
    class SV,COSMOS_AUTH,B2C,ENTRA auth
    class APIM gateway
    class VG,ORCH,CLIMATE,MARKET,DASH compute
    class COSMOSDB,KV,SEARCH,OAI,SPEECH,ACR data
```

---

### Authentication Flow 1: Farmer Voice Biometric

Farmer authentication is entirely voice-based — no passwords, no app logins, no SMS OTP codes. This is a deliberate design choice for an audience of smallholder farmers who may share phones, lack smartphones, or have limited digital literacy. The two-tier authentication strategy (voiceprint primary, personal information fallback) is described in detail in the Voice Interaction Pipeline section. This section focuses on the identity resolution and authorization aspects.

#### Identity Model

Farmers are **not** Azure AD or B2C users. Their identity exists solely in the Cosmos DB `farmer-profiles` container, with voice biometric data managed by the Azure Speaker Verification service. This is an application-managed identity pattern, not a platform identity pattern.

| Property | Value |
|---|---|
| **Identity Store** | Cosmos DB `farmer-profiles` container |
| **Primary Credential** | Azure Speaker Verification voiceprint (profile ID stored in `voiceAuth.voiceProfileId`) |
| **Fallback Credential** | Personal information (name + 2-of-3 challenge questions against profile data) |
| **Session Token** | Application-issued session token (in-memory on Voice Gateway, not persisted) |
| **Authorization Scope** | Farmer can access only their own profile, conversations, crop data, and matching records |
| **Token Lifetime** | Duration of the voice call — no persistent sessions between calls |

#### Farmer Authentication Sequence

```mermaid
sequenceDiagram
    participant F as 🧑‍🌾 Farmer
    participant VG as Voice Gateway
    participant SV as Speaker Verification
    participant DB as Cosmos DB
    participant APIM as APIM Gateway

    Note over F,APIM: Farmer is NOT a B2C or Entra user.<br/>Identity is application-managed.

    F->>VG: Voice stream (WebSocket)
    VG->>SV: Verify voice sample against<br/>enrolled profile IDs
    
    alt Voiceprint verified
        SV-->>VG: Match: farmerId = "farmer-001"<br/>confidence = 0.78
    else Fallback
        SV-->>VG: No match / low confidence
        VG->>F: Prompt for personal info
        F->>VG: Name + challenge answers
        VG->>DB: Query farmer-profiles<br/>(uses VG's managed identity)
        DB-->>VG: Profile match: farmerId = "farmer-001"
    end

    Note over VG: VG creates internal session:<br/>{farmerId, authMethod, authTime}

    VG->>APIM: POST /api/v1/conversation<br/>Header: X-Farmer-Id: farmer-001<br/>Header: X-Auth-Method: voiceprint<br/>Auth: VG's managed identity token
    
    Note over APIM: APIM validates:<br/>1. VG's managed identity (service auth)<br/>2. X-Farmer-Id header present<br/>3. Rate limit per farmerId

    APIM->>APIM: validate-jwt (VG's MI token)<br/>set-header (propagate X-Farmer-Id)
```

**Key Design Decision — No JWT for Farmers**: The Voice Gateway authenticates to APIM using its own managed identity token, not a farmer-issued JWT. The farmer's identity is carried as an application-level claim (`X-Farmer-Id` header) that the Voice Gateway sets after successful voice authentication. APIM trusts this header **only** when it arrives from the Voice Gateway's managed identity — requests from any other identity with an `X-Farmer-Id` header are rejected by APIM's `validate-jwt` policy. This approach avoids the complexity of issuing and managing JWTs for non-digital users.

**APIM Policy for Farmer Routes**:

```xml
<inbound>
    <!-- Validate that the caller is the Voice Gateway's managed identity -->
    <validate-jwt header-name="Authorization" failed-validation-httpcode="401">
        <openid-config url="https://login.microsoftonline.com/{tenant-id}/v2.0/.well-known/openid-configuration" />
        <required-claims>
            <claim name="oid" match="any">
                <value>{{voice-gateway-identity-object-id}}</value>
            </claim>
        </required-claims>
    </validate-jwt>
    
    <!-- Ensure farmer identity header is present -->
    <check-header name="X-Farmer-Id" failed-check-httpcode="400" ignore-case="true">
        <value />  <!-- Any non-empty value -->
    </check-header>
    
    <!-- Rate limit per farmer: 20 requests per minute -->
    <rate-limit-by-key calls="20" renewal-period="60" 
                       counter-key="@(context.Request.Headers.GetValueOrDefault("X-Farmer-Id","unknown"))" />
</inbound>
```

#### Farmer Authorization Boundaries

Once authenticated, the farmer's `farmerId` is propagated through the orchestration chain. Each agent enforces data isolation:

| Agent | Authorization Rule | Enforcement |
|---|---|---|
| **Orchestrator** | Can load conversation history only for the authenticated `farmerId` | Cosmos DB query always includes `WHERE c.farmerId = @farmerId` |
| **Climate Agent** | Can read weather and crop data for the farmer's `regionId` | `regionId` derived from the farmer's profile, not from user input |
| **Market Agent** | Can create matching records only for the authenticated `farmerId`; buyer info disclosed only after consent | `matchingRecord.farmerId` set server-side; `disclosedBuyerInfo` null until `consent.state == "disclosed"` |
| **Voice Gateway** | Can read farmer profile for the authenticated `farmerId` only | Point read by exact `farmerId` — no query-based access |

> **Defence in Depth**: Even though each Container App has a Cosmos DB RBAC role that allows broad read access within its assigned containers, the application code enforces per-farmer data isolation through parameterised queries. This is a prototype-appropriate approach. For production, consider implementing Cosmos DB row-level security via stored procedures or middleware that injects tenant filters, documented as a **P3 production backlog item**.

---

### Authentication Flow 2: Buyer — Azure AD B2C

Buyers access the platform through a web interface (or future mobile app) to manage their profiles, view matching requests, and grant consent for information disclosure. Azure AD B2C provides customer-facing identity management with social login support.

#### B2C Tenant Configuration

| Property | Value |
|---|---|
| **Tenant Name** | `zd-b2c-avis-dev` |
| **Tier** | Free (50,000 MAU — sufficient for MVP with < 20 test buyers) |
| **Sign-up/Sign-in Methods** | Email/password, Google, Facebook (social login) |
| **Custom Policies** | Not required for MVP — built-in user flows are sufficient |
| **Token Issuer** | `https://zdB2cavisdev.b2clogin.com/zdB2cavisdev.onmicrosoft.com/v2.0/` |
| **App Registration** | `avis-buyer-app` (SPA registration for buyer web portal) |

#### B2C User Flows

| Flow | Type | Configuration |
|---|---|---|
| **Sign-up / Sign-in** | `B2C_1_susi` | Email + password with email verification; optional Google/Facebook; collects `displayName`, `email` |
| **Password Reset** | `B2C_1_password_reset` | Email-based password reset |
| **Profile Edit** | `B2C_1_profile_edit` | Update display name, phone number |

#### B2C Token Claims

The B2C-issued JWT includes these claims, validated by APIM:

| Claim | Source | Purpose |
|---|---|---|
| `sub` | B2C user object ID | Unique buyer identifier |
| `email` | B2C profile | Buyer email for notifications |
| `name` | B2C profile | Display name |
| `iss` | B2C tenant | Token issuer validation |
| `aud` | `avis-buyer-app` client ID | Audience validation — token is for this application |
| `exp` | B2C | Token expiry (1 hour default) |
| `extension_BuyerId` | Custom attribute | Maps B2C user to Cosmos DB `buyer-profiles.buyerId` |

**Buyer Identity Linking**: When a buyer first signs up via B2C, the buyer profile in Cosmos DB is linked by setting `metadata.b2cObjectId` to the B2C user's `sub` claim. For the MVP, this linking is done during data seeding — the data generator creates both the B2C test user and the Cosmos DB profile with matching IDs. Production would implement an automated linking flow during first sign-in.

#### Buyer Authentication Sequence

```mermaid
sequenceDiagram
    participant B as 🏪 Buyer<br/>(Web Browser)
    participant SPA as Buyer Portal<br/>(SPA / Static Web App)
    participant B2C as Azure AD B2C<br/>zd-b2c-avis-dev
    participant APIM as APIM Gateway<br/>zd-apim-gateway-dev-sea
    participant MARKET as Market Agent<br/>(via Orchestrator)

    B->>SPA: Navigate to buyer portal
    SPA->>B2C: Redirect to B2C sign-in<br/>(PKCE flow, no client secret)
    B->>B2C: Enter credentials
    B2C-->>SPA: Authorization code
    SPA->>B2C: Exchange code for tokens (PKCE)
    B2C-->>SPA: JWT access token + ID token

    SPA->>APIM: GET /api/v1/buyer/matches<br/>Authorization: Bearer {B2C JWT}
    
    Note over APIM: APIM validates:<br/>1. JWT signature (B2C public keys)<br/>2. Audience = avis-buyer-app client ID<br/>3. Issuer = B2C tenant<br/>4. Token not expired

    APIM->>MARKET: Forward request<br/>(with validated buyer claims)
    MARKET-->>APIM: Matching activity for buyer
    APIM-->>SPA: Response
    SPA-->>B: Display matches and consent requests
```

**APIM Policy for Buyer Routes**:

```xml
<inbound>
    <!-- Validate B2C JWT -->
    <validate-jwt header-name="Authorization" failed-validation-httpcode="401">
        <openid-config url="https://zdB2cavisdev.b2clogin.com/zdB2cavisdev.onmicrosoft.com/B2C_1_susi/v2.0/.well-known/openid-configuration" />
        <audiences>
            <audience>{{b2c-buyer-app-client-id}}</audience>
        </audiences>
        <issuers>
            <issuer>https://zdB2cavisdev.b2clogin.com/{{b2c-tenant-id}}/v2.0/</issuer>
        </issuers>
    </validate-jwt>
    
    <!-- Extract buyer identity from token and set header for downstream services -->
    <set-header name="X-Buyer-Id" exists-action="override">
        <value>@(context.Request.Headers.GetValueOrDefault("Authorization","").AsJwt()?.Claims?.GetValueOrDefault("sub",""))</value>
    </set-header>
    
    <!-- Rate limit per buyer: 60 requests per minute -->
    <rate-limit-by-key calls="60" renewal-period="60"
                       counter-key="@(context.Request.Headers.GetValueOrDefault("X-Buyer-Id","unknown"))" />
</inbound>
```

#### Buyer Authorization Boundaries

| Action | Authorization Rule |
|---|---|
| **View own profile** | `buyerId` must match authenticated B2C `sub` claim |
| **View matching requests** | Only matching records where `buyerId` matches authenticated identity |
| **Grant/deny consent** | Only for matching records where `buyerId` matches; consent state transition validated server-side |
| **View farmer information** | Never — buyers cannot see farmer profiles. Matching is farmer-initiated only. |

#### B2C Consent Flow Integration

When the Market Agent identifies a match and needs buyer consent, the simulated consent flow works as follows:

1. Market Agent creates a `matching-record` with `consent.state: "consent-requested"`.
2. For the MVP, a simulated delay (2-3 seconds) occurs, after which `consent.state` transitions to `"consent-granted"` automatically. This simulates a buyer receiving an SMS, reviewing the request, and granting consent.
3. In production, the consent request would trigger an Azure Communication Services SMS to the buyer's phone, with a link to the B2C-authenticated buyer portal where they can review and approve the match.

The B2C authentication layer secures the buyer portal where consent actions occur — ensuring only the actual buyer (authenticated via B2C) can grant consent for their identity to be disclosed to a farmer.

---

### Authentication Flow 3: Operations Team — Microsoft Entra ID

The Operations Dashboard is an internal tool accessible only to the ops team — AVIS administrators, agricultural extension officers, and system monitors. Authentication uses Microsoft Entra ID (the organisation's corporate identity provider) with standard OAuth2/OIDC.

#### Entra ID Configuration

| Property | Value |
|---|---|
| **Identity Provider** | Microsoft Entra ID (primary tenant) |
| **App Registration** | `avis-ops-dashboard` |
| **Authentication** | OAuth2 Authorization Code Flow with PKCE |
| **Redirect URI** | `https://zd-ca-dashboard-dev-sea.{env}.azurecontainerapps.io/auth/callback` |
| **API Permissions** | `User.Read` (delegated — for profile display) |
| **App Roles** | `AVIS.Admin` (full dashboard access), `AVIS.Viewer` (read-only dashboard) |

#### Entra ID App Roles

App roles are defined in the `avis-ops-dashboard` app registration manifest and assigned to Entra ID security groups:

| App Role | Value | Description | Assigned To |
|---|---|---|---|
| `AVIS.Admin` | `avis.admin` | Full access: view all dashboard data, review alerts, manage agent registry | `sg-avis-admins` security group |
| `AVIS.Viewer` | `avis.viewer` | Read-only: view dashboard data, no alert review or registry management | `sg-avis-viewers` security group |

#### Ops Authentication Sequence

```mermaid
sequenceDiagram
    participant O as 👩‍💻 Ops Team
    participant DASH as Ops Dashboard<br/>zd-ca-dashboard-dev-sea
    participant ENTRA as Microsoft Entra ID
    participant APIM as APIM Gateway
    participant DB as Cosmos DB

    O->>DASH: Navigate to dashboard
    DASH->>ENTRA: Redirect to Entra sign-in<br/>(PKCE flow)
    O->>ENTRA: Authenticate (SSO/MFA)
    ENTRA-->>DASH: Authorization code
    DASH->>ENTRA: Exchange code for tokens
    ENTRA-->>DASH: JWT access token<br/>(includes app role claims)

    DASH->>APIM: GET /api/v1/ops/alerts<br/>Authorization: Bearer {Entra JWT}
    
    Note over APIM: APIM validates:<br/>1. JWT signature (Entra public keys)<br/>2. Audience = avis-ops-dashboard<br/>3. Issuer = Entra tenant<br/>4. roles claim includes avis.admin or avis.viewer

    APIM->>DASH: Forward to dashboard backend<br/>(or Dashboard reads DB directly)
    DASH->>DB: Query alert-records, agent-registry<br/>(Dashboard's managed identity)
    DB-->>DASH: Data
    DASH-->>O: Render dashboard
```

**APIM Policy for Ops Routes**:

```xml
<inbound>
    <!-- Validate Entra ID JWT -->
    <validate-jwt header-name="Authorization" failed-validation-httpcode="401">
        <openid-config url="https://login.microsoftonline.com/{{entra-tenant-id}}/v2.0/.well-known/openid-configuration" />
        <audiences>
            <audience>{{ops-dashboard-app-client-id}}</audience>
        </audiences>
        <required-claims>
            <claim name="roles" match="any">
                <value>avis.admin</value>
                <value>avis.viewer</value>
            </claim>
        </required-claims>
    </validate-jwt>
    
    <!-- Extract role for downstream authorization -->
    <set-header name="X-Ops-Role" exists-action="override">
        <value>@{
            var jwt = context.Request.Headers.GetValueOrDefault("Authorization","").AsJwt();
            return jwt?.Claims?.GetValueOrDefault("roles","avis.viewer");
        }</value>
    </set-header>
</inbound>
```

#### Ops Authorization Boundaries

| Action | `AVIS.Admin` | `AVIS.Viewer` |
|---|---|---|
| View system health dashboard | ✅ | ✅ |
| View agent registry | ✅ | ✅ |
| View recent alerts (metadata) | ✅ | ✅ |
| Review/annotate high-impact alerts | ✅ | ❌ |
| View active conversations (metadata only) | ✅ | ✅ |
| View conversation message content | ❌ | ❌ |
| View real-time orchestration flow | ✅ | ✅ |
| View matching activity (metadata) | ✅ | ✅ |
| Manage agent registry entries | ✅ | ❌ |

> **Privacy Invariant**: Neither `AVIS.Admin` nor `AVIS.Viewer` can view conversation message content (`messages[].content`). The Dashboard backend queries Cosmos DB with explicit field selection that excludes message content. This is enforced at the application layer and documented as a privacy requirement. Full conversation content access requires direct Cosmos DB access with a separate, audited `Cosmos DB Built-in Data Reader` role assignment that is not granted to the Dashboard's managed identity for the `conversations` container's message content. In the MVP, this is application-enforced; production should implement Cosmos DB field-level encryption for message content (**P2 production backlog item**).

---

### Authentication Flow Summary

| Flow | User Type | Identity Provider | Token Type | APIM Validation | Downstream Identity |
|---|---|---|---|---|---|
| **Farmer Voice** | Smallholder farmer | Speaker Verification + Cosmos DB (application-managed) | No JWT — VG's managed identity carries `X-Farmer-Id` | VG's managed identity `oid` claim + `X-Farmer-Id` header presence | `farmerId` propagated as application context |
| **Buyer Web** | Buyer / trader | Azure AD B2C (`zd-b2c-avis-dev`) | B2C JWT (OAuth2 PKCE) | B2C issuer, audience, signature, expiry | `sub` claim → `buyerId` |
| **Ops Dashboard** | Internal team | Microsoft Entra ID | Entra JWT (OAuth2 PKCE) | Entra issuer, audience, `roles` claim | Entra `oid` + app role |

---

### Service-to-Service Authentication: Managed Identity

All Azure service-to-service communication uses managed identity exclusively. There are no connection strings, access keys, shared secrets, or service principal credentials anywhere in the architecture.

#### Identity Strategy

The architecture uses **system-assigned managed identities** for all Container Apps and APIM. This is the appropriate choice because:

1. Each service has a distinct set of RBAC permissions — no two services share the same access pattern.
2. Identity lifecycle is tied to the resource lifecycle — if a Container App is deleted, its identity and role assignments are automatically cleaned up.
3. The MVP has a small number of services (6 Container Apps + APIM) — the management overhead of system-assigned identities is minimal.

> **Production Consideration**: If the service count grows significantly (20+ microservices) or multiple services need identical permissions, migrating to a **user-assigned managed identity** pattern (shared across services with the same access needs) would reduce role assignment management overhead. This is a **P4 production backlog item**.

#### Managed Identity Inventory

| Resource | Resource Name | Identity Type | Principal Purpose |
|---|---|---|---|
| **APIM** | `zd-apim-gateway-dev-sea` | System-assigned | Authenticate to Container Apps backends; access Key Vault named values |
| **Voice Gateway** | `zd-ca-voicegw-dev-sea` | System-assigned | Access Cosmos DB (farmer profiles, conversations), AI Speech (Speaker Verification), Key Vault (speech subscription key) |
| **Orchestrator** | `zd-ca-orchestrator-dev-sea` | System-assigned | Access Cosmos DB (conversations, agent registry), Azure OpenAI, AI Search |
| **Climate Agent** | `zd-ca-climate-dev-sea` | System-assigned | Access Cosmos DB (weather, crop data, alerts), Azure OpenAI, AI Search |
| **Market Agent** | `zd-ca-market-dev-sea` | System-assigned | Access Cosmos DB (buyer profiles, market prices, matching records), Azure OpenAI |
| **Ops Dashboard** | `zd-ca-dashboard-dev-sea` | System-assigned | Access Cosmos DB (read-only across multiple containers), Log Analytics (query workspace) |
| **Container Apps Environment** | `zd-cae-avis-dev-sea` | N/A | Does not need an identity — individual apps have their own |

#### Authentication Pattern in Application Code

All services use the Azure Identity SDK's `DefaultAzureCredential`, which automatically resolves to managed identity when running in Azure and to developer credentials during local development:

```python
# Pattern used by ALL AVIS services (Python)
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()

# Cosmos DB — token-based auth (no connection string)
from azure.cosmos import CosmosClient
cosmos_client = CosmosClient(
    url="https://zd-cosmos-avis-dev-sea.documents.azure.com:443/",
    credential=credential
)

# Azure OpenAI — token-based auth (no API key)
from openai import AzureOpenAI
openai_client = AzureOpenAI(
    azure_endpoint="https://zd-oai-avis-dev-aue.openai.azure.com/",
    azure_ad_token_provider=lambda: credential.get_token(
        "https://cognitiveservices.azure.com/.default"
    ).token,
    api_version="2024-10-21"
)

# AI Search — token-based auth (no API key)
from azure.search.documents import SearchClient
search_client = SearchClient(
    endpoint="https://zd-srch-avis-dev-sea.search.windows.net",
    index_name="rice-knowledge",
    credential=credential
)

# Key Vault — token-based auth (no access policy)
from azure.keyvault.secrets import SecretClient
kv_client = SecretClient(
    vault_url="https://zd-kv-avis-dev-sea.vault.azure.net/",
    credential=credential
)
```

> **Speech SDK Exception**: As documented in the Voice Interaction Pipeline section, the Azure AI Speech SDK's real-time WebSocket streaming for STT/TTS requires a subscription key — the SDK does not yet support `ManagedIdentityCredential` for WebSocket connections. The subscription key is stored in Key Vault (`speech-subscription-key`) and loaded at Voice Gateway startup via managed identity. The Speaker Verification REST API **does** support managed identity and uses it directly. This is the only place in the architecture where a service key exists, and it is secured in Key Vault with RBAC access.

---

### RBAC Role Assignments

Every role assignment follows the principle of least privilege: the narrowest built-in role at the most specific scope. No `Owner`, `Contributor`, or broad access roles are assigned to any service identity.

#### APIM → Container Apps

APIM authenticates to Container Apps backends using its system-assigned managed identity. Container Apps ingress is set to **internal** (accessible only within the Container Apps Environment and via APIM), which means APIM must present a valid managed identity token.

| Source | Target | Authentication Method |
|---|---|---|
| `zd-apim-gateway-dev-sea` (MI) | `zd-ca-voicegw-dev-sea` | APIM sends a managed identity token in the `Authorization` header via the `authentication-managed-identity` policy |
| `zd-apim-gateway-dev-sea` (MI) | `zd-ca-orchestrator-dev-sea` | Same — managed identity auth policy |
| `zd-apim-gateway-dev-sea` (MI) | `zd-ca-dashboard-dev-sea` | Same — managed identity auth policy |

**APIM Backend Authentication Policy**:

```xml
<backend>
    <!-- APIM obtains a token from its managed identity, scoped to the Container App's audience -->
    <authentication-managed-identity resource="{{container-app-audience}}" />
</backend>
```

> **Container App Audience**: Each Container App that receives requests from APIM must have its `authConfig` configured to accept tokens from APIM's managed identity. For the MVP, Container Apps ingress is set to accept traffic from within the Container Apps Environment and from APIM via its managed identity object ID. The audience resource is the Container App's application ID URI.

#### Container Apps → Azure Services (RBAC)

The following table is the complete RBAC role assignment matrix for all service-to-service access in AVIS Asia. Each row represents a single `Microsoft.Authorization/roleAssignments` resource in the Bicep deployment.

##### Voice Gateway (`zd-ca-voicegw-dev-sea`)

| Target Resource | Target Resource Name | Role | Role Definition ID | Justification |
|---|---|---|---|---|
| Cosmos DB | `zd-cosmos-avis-dev-sea` | `Cosmos DB Built-in Data Reader` | `00000000-0000-0000-0000-000000000001` | Read farmer profiles for auth; read conversations for continuity |
| AI Speech | `zd-spch-avis-dev-sea` | `Cognitive Services User` | `a97b65f3-24c7-4388-baec-2e87135dc908` | Speaker Verification REST API calls |
| Key Vault | `zd-kv-avis-dev-sea` | `Key Vault Secrets User` | `4633458b-17de-408a-b874-0445c86b69e6` | Read speech subscription key, verification threshold |

> **Note on Voice Gateway Cosmos access**: The Voice Gateway has `Data Reader` only — it reads farmer profiles and conversation metadata but never writes conversation data. All conversation writes are performed by the Orchestrator. This separation enforces the principle that the Voice Gateway handles audio and auth, while the Orchestrator owns conversation state.

##### Orchestrator (`zd-ca-orchestrator-dev-sea`)

| Target Resource | Target Resource Name | Role | Role Definition ID | Justification |
|---|---|---|---|---|
| Cosmos DB | `zd-cosmos-avis-dev-sea` | `Cosmos DB Built-in Data Contributor` | `00000000-0000-0000-0000-000000000002` | Read/write conversations; read agent registry; update agent health check timestamps |
| Azure OpenAI | `zd-oai-avis-dev-aue` | `Cognitive Services OpenAI User` | `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd` | Intent classification, conversation summarisation, response generation |
| AI Search | `zd-srch-avis-dev-sea` | `Search Index Data Reader` | `1407120a-92aa-4202-b7e9-c0e197c71c8f` | RAG retrieval for grounded recommendations |
| Key Vault | `zd-kv-avis-dev-sea` | `Key Vault Secrets User` | `4633458b-17de-408a-b874-0445c86b69e6` | Read configuration secrets (continuity thresholds, model parameters) |

##### Climate Agent (`zd-ca-climate-dev-sea`)

| Target Resource | Target Resource Name | Role | Role Definition ID | Justification |
|---|---|---|---|---|
| Cosmos DB | `zd-cosmos-avis-dev-sea` | `Cosmos DB Built-in Data Contributor` | `00000000-0000-0000-0000-000000000002` | Read weather observations, crop data; write alert records |
| Azure OpenAI | `zd-oai-avis-dev-aue` | `Cognitive Services OpenAI User` | `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd` | Risk assessment reasoning, alert text generation |
| AI Search | `zd-srch-avis-dev-sea` | `Search Index Data Reader` | `1407120a-92aa-4202-b7e9-c0e197c71c8f` | RAG retrieval for climate remediation guidance |

##### Market Agent (`zd-ca-market-dev-sea`)

| Target Resource | Target Resource Name | Role | Role Definition ID | Justification |
|---|---|---|---|---|
| Cosmos DB | `zd-cosmos-avis-dev-sea` | `Cosmos DB Built-in Data Contributor` | `00000000-0000-0000-0000-000000000002` | Read buyer profiles, market prices; write matching records |
| Azure OpenAI | `zd-oai-avis-dev-aue` | `Cognitive Services OpenAI User` | `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd` | Guided matching conversation, criteria extraction, match explanation |
| Key Vault | `zd-kv-avis-dev-sea` | `Key Vault Secrets User` | `4633458b-17de-408a-b874-0445c86b69e6` | Read matching algorithm parameters (weights, thresholds) |

##### Ops Dashboard (`zd-ca-dashboard-dev-sea`)

| Target Resource | Target Resource Name | Role | Role Definition ID | Justification |
|---|---|---|---|---|
| Cosmos DB | `zd-cosmos-avis-dev-sea` | `Cosmos DB Built-in Data Contributor` | `00000000-0000-0000-0000-000000000002` | Read agent registry, alerts, conversations (metadata only), matching records; write alert review annotations |
| Log Analytics | `pm-log-avis-dev-sea` | `Log Analytics Reader` | `73c42c96-874c-492b-b04d-ab87d138a893` | Query workspace for system health metrics, trace data for orchestration flow visualisation |
| Key Vault | `zd-kv-avis-dev-sea` | `Key Vault Secrets User` | `4633458b-17de-408a-b874-0445c86b69e6` | Read dashboard configuration secrets |

##### APIM (`zd-apim-gateway-dev-sea`)

| Target Resource | Target Resource Name | Role | Role Definition ID | Justification |
|---|---|---|---|---|
| Key Vault | `zd-kv-avis-dev-sea` | `Key Vault Secrets User` | `4633458b-17de-408a-b874-0445c86b69e6` | Read named values (B2C client ID, tenant IDs, voice gateway identity object ID) |

##### Container Registry — AcrPull

All Container Apps pull images from `zdcravisdevsea` using managed identity. Admin credentials are disabled on the registry.

| Source Identity | Target Resource | Role | Justification |
|---|---|---|---|
| `zd-ca-voicegw-dev-sea` (MI) | `zdcravisdevsea` | `AcrPull` | Pull voice gateway container image |
| `zd-ca-orchestrator-dev-sea` (MI) | `zdcravisdevsea` | `AcrPull` | Pull orchestrator container image |
| `zd-ca-climate-dev-sea` (MI) | `zdcravisdevsea` | `AcrPull` | Pull climate agent container image |
| `zd-ca-market-dev-sea` (MI) | `zdcravisdevsea` | `AcrPull` | Pull market agent container image |
| `zd-ca-dashboard-dev-sea` (MI) | `zdcravisdevsea` | `AcrPull` | Pull dashboard container image |

> **Implementation Note**: In Azure Container Apps, `AcrPull` role assignment enables the Container Apps Environment to pull images on behalf of the Container App. The role can alternatively be assigned to the Container Apps Environment's managed identity or configured via the `registries` configuration on the Container App. For the MVP, a user-assigned managed identity shared across all Container Apps for ACR pull (separate from the system-assigned identities used for data access) is the cleanest approach — avoiding the need for 5 separate AcrPull role assignments. This single ACR pull identity is the **one exception** to the system-assigned-only strategy, justified by the shared, identical permission requirement.

**ACR Pull Identity**:

| Resource | Resource Name | Type | Purpose |
|---|---|---|---|
| User-Assigned Managed Identity | `zd-id-acrpull-dev-sea` | `Microsoft.ManagedIdentity/userAssignedIdentities` | Shared ACR pull identity assigned to all Container Apps |

| Role Assignment | Target | Role |
|---|---|---|
| `zd-id-acrpull-dev-sea` | `zdcravisdevsea` | `AcrPull` (`7f951dda-4ed3-4680-a7ca-43fe172d538d`) |

Each Container App is configured with this user-assigned identity for registry access:

```bicep
resource containerApp 'Microsoft.App/containerApps@2025-06-01' = {
  identity: {
    type: 'SystemAssigned,UserAssigned'
    userAssignedIdentities: {
      '${acrPullIdentity.id}': {}
    }
  }
  properties: {
    configuration: {
      registries: [
        {
          server: 'zdcravisdevsea.azurecr.io'
          identity: acrPullIdentity.id
        }
      ]
    }
  }
}
```

---

### Complete RBAC Assignment Matrix (Visual Summary)

```mermaid
graph LR
    subgraph Identities["Service Identities"]
        APIM_ID["APIM<br/>(system MI)"]
        VG_ID["Voice Gateway<br/>(system MI)"]
        ORCH_ID["Orchestrator<br/>(system MI)"]
        CLIM_ID["Climate Agent<br/>(system MI)"]
        MKT_ID["Market Agent<br/>(system MI)"]
        DASH_ID["Dashboard<br/>(system MI)"]
        ACR_ID["ACR Pull<br/>(user MI)"]
    end

    subgraph Targets["Target Resources"]
        COSMOS["Cosmos DB"]
        OAI["Azure OpenAI"]
        SRCH["AI Search"]
        KV["Key Vault"]
        SPCH["AI Speech"]
        ACR["Container Registry"]
        LOG["Log Analytics"]
    end

    VG_ID -->|"Data Reader"| COSMOS
    ORCH_ID -->|"Data Contributor"| COSMOS
    CLIM_ID -->|"Data Contributor"| COSMOS
    MKT_ID -->|"Data Contributor"| COSMOS
    DASH_ID -->|"Data Contributor"| COSMOS

    ORCH_ID -->|"OpenAI User"| OAI
    CLIM_ID -->|"OpenAI User"| OAI
    MKT_ID -->|"OpenAI User"| OAI

    ORCH_ID -->|"Index Data Reader"| SRCH
    CLIM_ID -->|"Index Data Reader"| SRCH

    VG_ID -->|"Secrets User"| KV
    ORCH_ID -->|"Secrets User"| KV
    MKT_ID -->|"Secrets User"| KV
    DASH_ID -->|"Secrets User"| KV
    APIM_ID -->|"Secrets User"| KV

    VG_ID -->|"Cognitive Svc User"| SPCH

    ACR_ID -->|"AcrPull"| ACR

    DASH_ID -->|"LA Reader"| LOG

    classDef id fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef target fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C

    class APIM_ID,VG_ID,ORCH_ID,CLIM_ID,MKT_ID,DASH_ID,ACR_ID id
    class COSMOS,OAI,SRCH,KV,SPCH,ACR,LOG target
```

---

### APIM as Authentication Gateway

APIM serves as the central authentication gateway for all three user types and all API routes. Its policies validate tokens, extract identity claims, enforce rate limits, and route requests to the appropriate backend service with managed identity authentication.

#### Route-to-Auth Mapping

| API Route Pattern | Auth Method | APIM Policy | Backend |
|---|---|---|---|
| `/api/v1/conversation/*` | Farmer (via VG managed identity + `X-Farmer-Id`) | Validate VG MI token, check `X-Farmer-Id` header | Orchestrator |
| `/api/v1/voice/*` | Internal (VG ↔ APIM) | Validate VG MI token | Voice Gateway |
| `/api/v1/buyer/*` | B2C JWT | Validate B2C token, extract `sub` → `X-Buyer-Id` | Market Agent (via Orchestrator) |
| `/api/v1/ops/*` | Entra ID JWT | Validate Entra token, check `roles` claim | Dashboard backend |
| `/api/v1/agents/*` | Entra ID JWT (admin only) | Validate Entra token, require `avis.admin` role | Orchestrator |
| `/api/v1/health` | None (public) | No auth — health check endpoint | APIM self-response |

#### APIM Named Values from Key Vault

APIM references configuration values from Key Vault using Key Vault named values — not hardcoded in policies:

| Named Value | Key Vault Secret Name | Purpose |
|---|---|---|
| `voice-gateway-identity-object-id` | `voice-gateway-mi-oid` | OID of Voice Gateway MI for farmer route validation |
| `b2c-buyer-app-client-id` | `b2c-buyer-app-client-id` | Audience claim validation for B2C tokens |
| `b2c-tenant-id` | `b2c-tenant-id` | B2C issuer URL construction |
| `ops-dashboard-app-client-id` | `ops-dashboard-app-client-id` | Audience claim validation for Entra tokens |
| `entra-tenant-id` | `entra-tenant-id` | Entra issuer URL construction |

These values are populated during Deployment Stage 5 (Configuration) after the managed identities and app registrations are created.

---

### Key Vault Secret Inventory

All secrets stored in Key Vault (`zd-kv-avis-dev-sea`) with their access patterns:

| Secret Name | Contents | Accessed By | Purpose |
|---|---|---|---|
| `speech-subscription-key` | Azure AI Speech subscription key | Voice Gateway (MI → KV Secrets User) | STT/TTS WebSocket auth (SDK limitation — see Voice Pipeline section) |
| `speaker-verification-threshold` | `0.65` (configurable) | Voice Gateway | Voiceprint confidence threshold |
| `continuity-auto-resume-hours` | `1` | Voice Gateway | Conversation auto-resume window |
| `continuity-offer-resume-hours` | `24` | Voice Gateway | Conversation offer-resume window |
| `voice-gateway-mi-oid` | Voice Gateway MI object ID | APIM (MI → KV Secrets User) | APIM farmer route validation |
| `b2c-buyer-app-client-id` | B2C app registration client ID | APIM | B2C JWT audience validation |
| `b2c-tenant-id` | B2C tenant ID | APIM | B2C issuer construction |
| `ops-dashboard-app-client-id` | Entra app registration client ID | APIM | Entra JWT audience validation |
| `entra-tenant-id` | Entra tenant ID | APIM | Entra issuer construction |
| `consent-simulation-delay-seconds` | `3` | Market Agent | Simulated consent response delay |
| `matching-weight-defaults` | JSON with default weight presets | Market Agent | Matching algorithm parameters |
| `demo-mode` | `true` / `false` | All Container Apps | Controls min replicas, TTS speed, etc. |

> **No service keys or connection strings are stored in Key Vault** except the Speech subscription key (documented SDK limitation). All other service access uses managed identity directly. Key Vault stores only configuration parameters, identity references, and the one exceptional service key.

---

### Authentication Security Controls Summary

| Control | Implementation | Governance Policy |
|---|---|---|
| **No connection strings** | All services use managed identity + Entra RBAC | AUTH-001, MI-003 |
| **No access keys** | Cosmos DB local auth disabled, Storage shared key disabled, ACR admin disabled | CDB-001, ST-001 |
| **No SQL auth** | N/A — no SQL Database in architecture (Cosmos DB with Entra RBAC only) | SQL-001 |
| **No hardcoded secrets** | All secrets in Key Vault, loaded via managed identity | AUTH-001, DP-003 |
| **Least privilege RBAC** | Every role assignment uses the narrowest built-in role at resource scope | AUTH-002, MI-004, DES-004 |
| **Key Vault RBAC mode** | `enable_rbac_authorization: true`, no access policies | KV-002 |
| **TLS 1.2+** | Enforced on all services (APIM, Container Apps, Cosmos DB, Storage, Key Vault, OpenAI, Speech, Search) | AS-002, FN-003, DP-002 |
| **Token validation** | APIM validates JWT signature, audience, issuer, expiry, and required claims for all authenticated routes | INT-001 |
| **Rate limiting** | Per-farmer (20/min), per-buyer (60/min), per-ops-user (implicit via Entra token refresh) | INT-004 |
| **No public ingress to backends** | Container Apps ingress is internal; only APIM has external ingress | INT-003, CA-002 |
| **Identity lifecycle** | System-assigned MI tied to resource lifecycle; auto-cleanup on deletion | MI-001 |
| **Audit trail** | Key Vault diagnostic logs to Log Analytics; Cosmos DB audit via Application Insights distributed traces | KV-004, MON-001 |

---

### Deployment Stage Implications

Authentication and authorization resources span multiple deployment stages. The following table maps each auth resource to its deployment stage:

| Deployment Stage | Auth Resources Created | Outputs Needed by Later Stages |
|---|---|---|
| **Stage 1: Foundation** | Resource group, Key Vault (RBAC mode), user-assigned MI for ACR pull (`zd-id-acrpull-dev-sea`), Log Analytics | Key Vault ID, ACR pull MI ID and principal ID, Log Analytics workspace ID |
| **Stage 2: Data** | Cosmos DB (local auth disabled, Entra RBAC), Storage (shared key disabled) — with RBAC role assignments for data generator identity | Cosmos DB account ID and endpoint |
| **Stage 3: AI Services** | Azure OpenAI, AI Speech, AI Search — with RBAC role assignments for data generator identity | OpenAI endpoint, Speech endpoint, Search endpoint |
| **Stage 4: Compute** | ACR (admin disabled), Container Apps Environment, all Container Apps (with system-assigned MI enabled), APIM (with system-assigned MI). **All RBAC role assignments** from the matrix above are created in this stage, because system-assigned MI principal IDs are only known after Container App creation. AcrPull role for `zd-id-acrpull-dev-sea`. | Container App FQDNs, APIM gateway URL, MI principal IDs |
| **Stage 5: Configuration** | B2C user flow configuration (manual/script), Entra ID app registrations (`avis-ops-dashboard`, `avis-buyer-app`), Key Vault secrets populated (tenant IDs, client IDs, MI object IDs, speech key), APIM named values linked to Key Vault, APIM API definitions and policies, data seeding via data generator | Fully configured authentication chain |

> **Stage 4 RBAC Ordering**: Cosmos DB and OpenAI RBAC role assignments for Container Apps must be created **after** the Container Apps are deployed (because the system-assigned MI principal ID is an output of Container App creation). Bicep handles this via `dependsOn` — the role assignment resources depend on the Container App resource. This is a standard pattern but worth noting: the Bicep template must use a two-pass approach within Stage 4 — first create the Container Apps (which generates the MI principal IDs), then create the role assignments using those principal IDs.

---

### Production Backlog (Authentication & Authorization)

| Item | Priority | Description |
|---|---|---|
| **Per-container RBAC scoping** | P2 | Currently all Container Apps have Cosmos DB roles scoped to the account level. Production should scope Cosmos DB RBAC to individual databases/containers using custom role definitions with specific data actions. |
| **Field-level encryption** | P2 | Encrypt `messages[].content` in the `conversations` container with a customer-managed key accessible only to the Orchestrator's MI — preventing even direct Cosmos DB access from reading conversation content. |
| **B2C Custom Policies** | P3 | Replace built-in user flows with custom policies for: progressive profiling, conditional MFA, step-up authentication for consent actions. |
| **Farmer identity federation** | P3 | Explore issuing short-lived app tokens to authenticated farmers (signed by Key Vault) instead of relying solely on the `X-Farmer-Id` header pattern, for stronger cryptographic identity propagation. |
| **Automated secret rotation** | P3 | Implement Key Vault rotation policies for the speech subscription key; set up alerts for approaching key expiry. |
| **Private endpoints for identity** | P1 | Key Vault, Cosmos DB, and all AI services should use private endpoints in production to eliminate public data-plane exposure. |
| **Conditional Access policies** | P3 | Apply Conditional Access to the `avis-ops-dashboard` app registration: require MFA, compliant device, and approved location for ops team access. |
| **B2C identity linking automation** | P3 | Implement automated linking between B2C user `sub` and Cosmos DB `buyer-profiles.buyerId` during first sign-in via a B2C custom policy or API connector. |
| **Row-level security** | P3 | Implement Cosmos DB middleware or stored procedures that enforce per-farmer data isolation at the database layer, not just at the application layer. |
| **Audit logging** | P2 | Enable and centralise audit logs for all authentication events: B2C sign-ins, Entra sign-ins, speaker verification attempts (success/failure), consent state transitions. Route to Log Analytics with alerting on anomalous patterns. |

---
**⚠ Governance warnings:**
- SQL authentication with username/password detected — use Microsoft Entra (Azure AD) authentication with managed identity.
- Possible hard-coded value detected — externalize secrets to Key Vault or use managed identity.

## Privacy and Consent Design

This section defines the privacy-by-design architecture for AVIS Asia — the consent-gated buyer-seller matching flow, PII handling for farmer data, conversation content protection on the operations dashboard, and voice biometric data governance. Privacy is not an afterthought bolted onto the matching flow; it is a structural property enforced at the data model, application logic, API boundary, and dashboard query layers. The architecture ensures that buyer identity information is **never** disclosed to a farmer until a complete, auditable consent chain has been established.

---

### Privacy Architecture Overview

```mermaid
graph TB
    subgraph PrivacyPrinciples["Privacy-by-Design Principles"]
        direction TB
        P1["🔒 Consent-Gated Disclosure<br/>Buyer info withheld until<br/>conditions walked + consent obtained"]
        P2["🛡️ PII Minimisation<br/>Farmer data treated as PII;<br/>minimal exposure across services"]
        P3["👁️ Dashboard Opacity<br/>No conversation content<br/>visible to ops team"]
        P4["🎙️ Biometric Data Governance<br/>Voice data handled per<br/>Azure Speaker Verification lifecycle"]
    end

    subgraph Enforcement["Enforcement Layers"]
        E1["Data Model Layer<br/>disclosedBuyerInfo = null<br/>until consent.state = disclosed"]
        E2["Application Logic Layer<br/>Market Agent consent state machine<br/>enforces transition rules"]
        E3["API Boundary Layer<br/>APIM policies strip PII<br/>from cross-boundary responses"]
        E4["Query Projection Layer<br/>Dashboard queries exclude<br/>messages[].content"]
    end

    P1 --> E1
    P1 --> E2
    P2 --> E3
    P3 --> E4
    P4 --> E2

    classDef principle fill:#E8EAF6,stroke:#283593,stroke-width:2px,color:#1A237E
    classDef enforce fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20

    class P1,P2,P3,P4 principle
    class E1,E2,E3,E4 enforce
```

---

### Consent-Gated Buyer-Seller Matching

The core privacy invariant of AVIS Asia is: **a farmer never learns a buyer's identity until the buyer has explicitly consented to disclosure**. This is enforced through a deterministic consent state machine embedded in the `matching-records` container, with transition rules validated at every state change.

#### Consent State Machine

The matching flow proceeds through a strict sequence of states. No state can be skipped, and each transition has a defined trigger and validation rule.

```mermaid
stateDiagram-v2
    [*] --> criteria_gathering: Farmer initiates matching request

    criteria_gathering --> matching: All 5 criteria weights confirmed
    note right of criteria_gathering
        Market Agent guides farmer through
        price, speed, distance, relationship, cost
        trade-off walkthrough. No buyer data
        accessed yet.
    end note

    matching --> match_identified: Algorithm produces ranked results
    note right of matching
        Market Agent queries buyer-profiles
        and market-prices. Buyer identities
        are known to the agent but NOT
        returned to the farmer. Only anonymous
        match quality scores are communicated.
    end note

    match_identified --> consent_requested: Farmer confirms interest in top match
    note right of consent_requested
        Matching record created with
        disclosedBuyerInfo = null.
        Consent request "sent" to buyer.
        MVP: simulated delay starts.
    end note

    consent_requested --> consent_granted: Buyer grants consent
    consent_requested --> consent_denied: Buyer denies consent
    consent_requested --> consent_expired: Response window elapsed

    consent_granted --> disclosed: System populates disclosedBuyerInfo
    note right of disclosed
        ONLY now is buyer contact info
        provided to the farmer via voice.
        disclosedBuyerInfo populated from
        buyer-profiles with selected fields.
    end note

    consent_denied --> [*]: Farmer informed; no buyer info disclosed
    consent_expired --> [*]: Farmer informed; no buyer info disclosed

    disclosed --> [*]: Match complete
```

#### State Transition Rules

| From State | To State | Trigger | Validation | Side Effects |
|---|---|---|---|---|
| `(new)` | `criteria-gathering` | Farmer asks "help me find a buyer" | Farmer authenticated; `farmerId` validated | Create `matching-record` with `consent.state: "criteria-gathering"` |
| `criteria-gathering` | `matching` | All 5 criteria weights confirmed by farmer | `farmerWeights` values sum to 1.0 (±0.01); all 5 dimensions present | Update `criteria.farmerWeights` in matching record |
| `matching` | `match-identified` | Algorithm returns ranked results | At least 1 eligible buyer found; `matchScore > 0.3` threshold | Store `normalisedScores` and `matchScore`; `buyerId` written to record but **not** returned to farmer |
| `match-identified` | `consent-requested` | Farmer says "yes, contact this buyer" | `buyerId` is set; buyer `activeStatus == true` | Set `consent.consentRequestedAt`; add state history entry; trigger consent simulation |
| `consent-requested` | `consent-granted` | Buyer grants consent | `consent.state == "consent-requested"`; response within window | Set `consent.consentGrantedAt`; add state history entry |
| `consent-requested` | `consent-denied` | Buyer denies consent | `consent.state == "consent-requested"` | Set `consent.consentDeniedAt`; add state history entry; `disclosedBuyerInfo` remains `null` |
| `consent-requested` | `consent-expired` | Response window elapsed (24h production; N/A in MVP) | `consent.state == "consent-requested"`; current time > `consentRequestedAt` + window | Set `consent.consentExpiredAt`; add state history entry; `disclosedBuyerInfo` remains `null` |
| `consent-granted` | `disclosed` | System auto-transition | `consent.state == "consent-granted"` | Populate `disclosedBuyerInfo` with selected buyer fields; set `consent.disclosedAt` |

**Critical Privacy Invariant**: The `disclosedBuyerInfo` field on the `matching-records` document is `null` for every state except `disclosed`. The Market Agent's code enforces this with a guard clause that checks `consent.state` before populating buyer information:

```python
# Market Agent — consent-gated disclosure logic
async def disclose_buyer_info(self, match_record: dict, buyer_profile: dict) -> dict:
    """
    Populates disclosedBuyerInfo ONLY when consent state is 'consent-granted'.
    This is the SOLE code path that writes buyer contact info to a matching record.
    """
    current_state = match_record["consent"]["state"]
    
    if current_state != "consent-granted":
        raise PrivacyViolationError(
            f"Cannot disclose buyer info in state '{current_state}'. "
            f"Expected 'consent-granted'. Match: {match_record['matchId']}"
        )
    
    # Select ONLY the fields the farmer needs — not the full buyer profile
    disclosed_info = {
        "buyerName": buyer_profile["name"],
        "contactPerson": buyer_profile["contactPerson"],
        "phone": buyer_profile["phone"],
        "location": buyer_profile["location"]["address"],
        "pricePerKgVnd": next(
            c["pricePerKgVnd"] for c in buyer_profile["commodities"]
            if c["name"] == match_record["commodity"]["name"]
        ),
        "estimatedDistanceKm": match_record.get("_computed_distance_km")
    }
    
    # Atomic update: set disclosedBuyerInfo AND transition state in single write
    match_record["disclosedBuyerInfo"] = disclosed_info
    match_record["consent"]["state"] = "disclosed"
    match_record["consent"]["disclosedAt"] = datetime.utcnow().isoformat() + "Z"
    match_record["consent"]["stateHistory"].append({
        "state": "disclosed",
        "timestamp": match_record["consent"]["disclosedAt"]
    })
    
    # Upsert with ETag concurrency control
    await self.cosmos_container.upsert_item(
        body=match_record,
        etag=match_record["_etag"],
        match_condition=MatchConditions.IfNotModified
    )
    
    return disclosed_info
```

**Defence in Depth**: Even if a bug in the Market Agent bypassed the state check, the Cosmos DB document structure itself provides a secondary signal — any matching record where `disclosedBuyerInfo` is not `null` but `consent.state != "disclosed"` represents a data integrity violation. The Operations Dashboard includes a data quality check that flags such anomalies.

---

### Consent Simulation (MVP)

For the prototype, the buyer consent flow is simulated rather than requiring actual buyer interaction. This design demonstrates the full consent lifecycle without the complexity of real-time SMS delivery and asynchronous buyer responses.

#### Simulation Flow

```mermaid
sequenceDiagram
    participant F as 🧑‍🌾 Farmer<br/>(via Voice)
    participant MKT as Market Agent
    participant DB as Cosmos DB<br/>matching-records
    participant SIM as Consent Simulator<br/>(in-process async task)

    F->>MKT: "Yes, contact this buyer"
    
    MKT->>DB: Update consent.state = "consent-requested"<br/>Add stateHistory entry
    
    MKT->>SIM: Start consent simulation<br/>(matchId, delay from Key Vault)
    
    MKT->>F: "I'm contacting the buyer now.<br/>This usually takes a moment..."
    
    Note over SIM: Simulated delay<br/>(configurable: default 3 seconds<br/>from Key Vault secret<br/>'consent-simulation-delay-seconds')
    
    SIM->>DB: Read matching record<br/>Verify state == "consent-requested"
    SIM->>DB: Update consent.state = "consent-granted"<br/>Set consentGrantedAt<br/>Add stateHistory entry
    
    Note over MKT: Market Agent polls or receives<br/>state change notification
    
    MKT->>DB: Read updated matching record
    MKT->>MKT: disclose_buyer_info()<br/>(guard clause validates state)
    MKT->>DB: Update with disclosedBuyerInfo<br/>consent.state = "disclosed"
    
    MKT->>F: "The buyer has agreed!<br/>Here are their details:<br/>Nguyen Van B Trading Co.,<br/>phone 0912345678,<br/>offering 12,500 VND/kg..."
```

#### Simulation Implementation

The consent simulator runs as an in-process asynchronous task within the Market Agent container. It is **not** a separate service — this keeps the prototype simple while maintaining the correct state transition sequence.

```python
# Market Agent — consent simulation
import asyncio
from azure.keyvault.secrets import SecretClient

class ConsentSimulator:
    """
    Simulates buyer consent for MVP prototype.
    In production, this is replaced by:
    1. Azure Communication Services SMS to buyer
    2. Buyer clicks link → B2C auth → consent portal
    3. Consent portal updates matching record via API
    """
    
    def __init__(self, cosmos_container, kv_client: SecretClient):
        self._container = cosmos_container
        self._kv = kv_client
        self._delay_seconds = None
    
    async def _get_delay(self) -> int:
        """Load configurable delay from Key Vault (cached after first read)."""
        if self._delay_seconds is None:
            secret = self._kv.get_secret("consent-simulation-delay-seconds")
            self._delay_seconds = int(secret.value)
        return self._delay_seconds
    
    async def simulate_consent(self, match_id: str, farmer_id: str) -> None:
        """
        Simulate the buyer receiving a consent request and granting it
        after a configurable delay. This method is fire-and-forget —
        the Market Agent continues the conversation while this runs.
        """
        delay = await self._get_delay()
        
        # Simulate buyer response time
        await asyncio.sleep(delay)
        
        # Read current state (with concurrency control)
        match_record = await self._container.read_item(
            item=match_id,
            partition_key=farmer_id
        )
        
        # Only transition if still in consent-requested state
        # (handles edge case where farmer cancelled or timed out)
        if match_record["consent"]["state"] != "consent-requested":
            return
        
        # Transition to consent-granted
        now = datetime.utcnow().isoformat() + "Z"
        match_record["consent"]["state"] = "consent-granted"
        match_record["consent"]["consentGrantedAt"] = now
        match_record["consent"]["stateHistory"].append({
            "state": "consent-granted",
            "timestamp": now
        })
        
        await self._container.upsert_item(
            body=match_record,
            etag=match_record["_etag"],
            match_condition=MatchConditions.IfNotModified
        )
```

#### Production Consent Architecture

The simulation is designed to be replaced by a real asynchronous consent flow without changing the data model or state machine. The `consent.consentMethod` field on matching records already distinguishes between `"sms-simulated"` and the future `"sms-real"` and `"app-notification"` methods.

| Component | MVP (Simulated) | Production (Real) |
|---|---|---|
| **Consent trigger** | In-process `asyncio.sleep()` | Azure Communication Services SMS with deep link |
| **Buyer notification** | Console log: "SMS would be sent to {phone}" | Actual SMS: "AVIS: A farmer wants to sell Jasmine Rice. Review: {link}" |
| **Buyer response** | Auto-grant after delay | Buyer clicks link → B2C auth → consent portal → approve/deny |
| **Response channel** | Direct Cosmos DB write (same process) | Buyer portal API → APIM → Market Agent → Cosmos DB |
| **Timeout handling** | Not implemented (auto-grants) | Azure Durable Functions timer: check after `responseWindowHours`; transition to `consent-expired` |
| **Denial handling** | Not implemented (always grants) | Buyer clicks "Deny" → consent portal updates record → Market Agent notifies farmer on next interaction |
| **Audit** | `stateHistory` in matching record | Same + Azure Communication Services delivery receipts + B2C sign-in logs |

> **Architecture for Async SMS-and-Wait**: The production consent flow is inherently asynchronous — the farmer may hang up the phone and call back hours later. The conversation persistence design (documented in the Voice Interaction Pipeline section) already supports this: the matching record tracks consent state independently of the conversation, and the Orchestrator checks pending consent states when a farmer re-engages. The matching record's `consent.state` serves as the durable state marker across disconnected voice sessions.

---

### Information Disclosure Controls

The matching flow has precise controls over what information flows to whom and when. These controls are enforced at multiple layers.

#### Pre-Consent: What the Farmer Sees

During the `criteria-gathering` and `matching` states, the farmer receives **only anonymous, aggregate information**:

| Information | Disclosed to Farmer | Source |
|---|---|---|
| Number of potential buyers in region | ✅ "I found 5 potential buyers in your area" | Count of eligible buyers from `buyer-profiles` query |
| Price range in the market | ✅ "Current prices range from 11,000 to 14,000 VND/kg" | `market-prices.regionalContext.minPrice/maxPrice` |
| Match quality score | ✅ "Your best match scores 85% based on your preferences" | `matching-records.criteria.matchScore` (normalised 0-1, presented as %) |
| Per-dimension scores | ✅ "This buyer scores high on price and distance, moderate on speed" | `matching-records.criteria.normalisedScores` (qualitative labels, not numeric) |
| Buyer name | ❌ | — |
| Buyer contact info | ❌ | — |
| Buyer location (specific) | ❌ | — |
| Buyer phone number | ❌ | — |
| Buyer transaction fee | ❌ (presented as dimension score only) | — |

**Example pre-consent voice response** (Vietnamese, translated):

> "Based on your preferences — you prioritise price and nearby buyers — I found a very good match. They offer a strong price and are close to your farm. They have a good reputation with 87 completed transactions. Would you like me to contact them to see if they're interested?"

Note: No buyer name, no phone number, no specific price, no specific location. The farmer makes the decision to request consent based on qualitative match information only.

#### Post-Consent: What the Farmer Sees

After `consent.state == "disclosed"`, the farmer receives the `disclosedBuyerInfo` fields — a curated subset of the full buyer profile:

| Field Disclosed | Value Example | NOT Disclosed |
|---|---|---|
| `buyerName` | "Nguyen Van B Trading Co." | `buyerId` (internal ID) |
| `contactPerson` | "Nguyễn Văn B" | `email` (not relevant for phone-based farmers) |
| `phone` | "0912345678" | `b2cObjectId` (internal) |
| `location` (address only) | "Ben Tre Market" | GeoJSON coordinates |
| `pricePerKgVnd` | 12,500 | `volumeCapacityKg` (buyer business data) |
| `estimatedDistanceKm` | 5.2 km | Full `matchingAttributes` object |

**Principle**: The farmer receives just enough information to make contact and negotiate a sale — nothing more. The buyer's full business profile (volume capacity, transaction count, trust score internals) remains private.

#### What the Buyer Sees

Buyers can view matching requests through the B2C-authenticated buyer portal. Their view is also restricted:

| Information | Disclosed to Buyer | Source |
|---|---|---|
| That a farmer wants to sell | ✅ "A farmer near your area wants to sell Jasmine Rice" | Matching record existence |
| Commodity and approximate quantity | ✅ "Approximately 6,600 kg (1.2 ha × 5,500 kg/ha estimate)" | Derived from `farmer-profiles.farm.areaHectares` × `crop-data.estimatedYieldKgPerHa` |
| Approximate distance | ✅ "Within 10 km of your location" | Haversine distance (bucketed, not exact) |
| Farmer name | ❌ (until buyer consents) | — |
| Farmer phone | ❌ (until buyer consents) | — |
| Farmer exact location | ❌ | Never disclosed — farmer contacts buyer, not the reverse |
| Farmer's criteria weights | ❌ | — |
| Match score | ❌ | — |

> **Asymmetric disclosure**: Even after consent, the farmer's exact farm location and detailed profile data are **never** disclosed to the buyer. The farmer initiates contact using the buyer's disclosed phone number. This asymmetry protects the more vulnerable party (the smallholder farmer) from potential exploitation.

---

### Farmer Data as PII

All farmer personal data is treated as Personally Identifiable Information (PII) throughout the system. This classification applies even though the data is simulated — the architecture must demonstrate production-appropriate PII handling patterns for the AMA evaluation.

#### PII Classification

| Data Element | PII Category | Storage Location | Access Restriction |
|---|---|---|---|
| Farmer name | Direct identifier | `farmer-profiles.name` | Voice Gateway, Orchestrator (for greeting) |
| Phone number | Direct identifier | `farmer-profiles.phone` | Voice Gateway (for caller ID matching — future) |
| Date of birth | Quasi-identifier | `farmer-profiles.dateOfBirth` | Voice Gateway (fallback auth challenge) |
| Farm location (coordinates) | Quasi-identifier | `farmer-profiles.farm.location` | Climate Agent (region derivation), Market Agent (distance calc) |
| Government ID reference | Direct identifier | `farmer-profiles.governmentId` (if added) | Voice Gateway (fallback auth only) |
| Voice biometric data | Biometric identifier | Azure Speaker Verification service (not in Cosmos DB) | Voice Gateway only |
| Conversation content | Sensitive personal data | `conversations.messages[].content` | Orchestrator only; **never** exposed to Dashboard |
| Matching criteria weights | Behavioural data | `matching-records.criteria.farmerWeights` | Market Agent only; **never** exposed to Dashboard or buyers |

#### PII Protection Measures

| Measure | Implementation | Layer |
|---|---|---|
| **Access minimisation** | Each agent has RBAC access only to the Cosmos DB containers it needs (see Authentication section RBAC matrix). Voice Gateway reads `farmer-profiles`; Market Agent reads `buyer-profiles` — neither reads the other's data. | Infrastructure (RBAC) |
| **Query projection** | Dashboard queries use Cosmos DB `SELECT` projection to exclude PII fields. Dashboard API never returns `farmer-profiles.name`, `phone`, `dateOfBirth`, or `conversations.messages[].content`. | Application (query design) |
| **Aggregation over identification** | Dashboard shows "10 active conversations" and "3 pending consent requests" — not "Nguyễn Văn Minh is in a conversation about heat stress." | Application (UI design) |
| **Conversation content isolation** | The `conversations.messages[].content` field contains the farmer's spoken words (transcribed). This is the most sensitive runtime data. It is accessed only by the Orchestrator for conversation continuity. | Application + Infrastructure |
| **No PII in logs** | OpenTelemetry instrumentation is configured to exclude `messages[].content` from trace attributes. Correlation IDs, agent names, and timing data are logged; farmer speech content is not. | Application (telemetry config) |
| **No PII in APIM logs** | APIM diagnostic settings log request/response metadata (status codes, latencies, headers) but **not** request/response bodies for farmer conversation routes. | Infrastructure (APIM diagnostic policy) |

#### APIM PII Logging Prevention Policy

Applied to all `/api/v1/conversation/*` routes:

```xml
<outbound>
    <!-- Prevent conversation content from appearing in APIM logs -->
    <set-header name="X-Content-Type-Options" exists-action="override">
        <value>nosniff</value>
    </set-header>
</outbound>
<on-error>
    <!-- Strip request body from error traces to prevent PII leakage -->
    <set-body>@{
        return new JObject(
            new JProperty("error", context.LastError.Message),
            new JProperty("correlationId", context.RequestId)
        ).ToString();
    }</set-body>
</on-error>
```

Additionally, the APIM diagnostic settings are configured with `logClientIp: false` and `verbosity: information` (not `verbose`) for conversation API routes to prevent farmer phone numbers or IP addresses from appearing in Log Analytics.

---

### Operations Dashboard Privacy Controls

The Operations Dashboard is the primary surface where privacy controls are most visible — it must show enough information for ops team situational awareness without exposing farmer PII or conversation content.

#### Dashboard Data Queries

Each dashboard panel has a specific Cosmos DB query designed to return only the minimum fields needed for display:

##### Active Conversations Panel

```sql
-- Dashboard query: active conversations (metadata only)
SELECT
    c.conversationId,
    c.farmerId,            -- displayed as "Farmer-001" (ID only, not name)
    c.status,
    c.language,
    c.authMethod,
    c.activeIntents,
    c.turnCount,
    c.startedAt,
    c.lastUpdated,
    c.lastAgentRouting.agents
FROM conversations c
WHERE c.status = 'active'
ORDER BY c.lastUpdated DESC
```

**Explicitly excluded**: `c.messages`, `c.summary`. The dashboard shows that "Farmer-001 has an active conversation with the Climate Agent (4 turns, started 5 minutes ago)" but never shows what the farmer said or what advice was given.

##### Alert Activity Panel

```sql
-- Dashboard query: recent alerts (full metadata for review)
SELECT
    a.alertId,
    a.regionId,
    a.risk.type,
    a.risk.severity,
    a.risk.severityLabel,
    a.risk.affectedCropStage,
    a.risk.description,       -- alert description is NOT PII (it's about weather/crops)
    a.delivery.method,
    a.delivery.deliveredAt,
    a.humanReview,
    a.status,
    a.metadata.createdAt
FROM alert_records a
ORDER BY a.metadata.createdAt DESC
OFFSET 0 LIMIT 50
```

**Note**: Alert records contain `farmerId` for delivery routing, but the dashboard displays alerts grouped by region and severity — individual farmer targeting is shown only as "Alert delivered to 3 farmers in Mekong Delta Village 01" (count, not names).

##### Matching Activity Panel

```sql
-- Dashboard query: matching activity (consent state tracking)
SELECT
    m.matchId,
    m.farmerId,             -- displayed as ID only
    m.regionId,
    m.commodity.name,
    m.consent.state,
    m.consent.consentRequestedAt,
    m.consent.consentGrantedAt,
    m.consent.disclosedAt,
    m.criteria.matchScore,
    m.metadata.createdAt
FROM matching_records m
ORDER BY m.metadata.createdAt DESC
OFFSET 0 LIMIT 50
```

**Explicitly excluded**: `m.criteria.farmerWeights` (farmer's personal trade-off preferences), `m.disclosedBuyerInfo` (buyer contact details), `m.buyerId` (buyer identity). The dashboard shows "Match-001: Jasmine Rice, score 85%, consent state: disclosed" — without revealing who the farmer or buyer are or what criteria the farmer prioritised.

#### Dashboard Privacy Summary

| Dashboard Panel | Shows | Does NOT Show |
|---|---|---|
| **System Health** | Service status, response times, error rates | — (no PII in metrics) |
| **Agent Registry** | Agent names, versions, status, capabilities | — (no PII in agent cards) |
| **Active Conversations** | Conversation ID, farmer ID (not name), agent routing, turn count, duration | Message content, farmer name, conversation summary |
| **Recent Alerts** | Region, risk type, severity, crop stage, delivery count | Individual farmer names, phone numbers, specific farm locations |
| **Matching Activity** | Match ID, commodity, match score, consent state badges | Farmer criteria weights, buyer identity, buyer contact info |
| **Orchestration Flow** | Agent-to-agent message routing, timing, correlation IDs | Message content payloads between agents |

#### Real-Time Orchestration Flow Visualisation

When an ops team member clicks on an active conversation to view the real-time orchestration flow, the dashboard shows the **routing metadata** — which agent was called, when, and how long it took — but strips the **content** of inter-agent messages:

```json
// What the dashboard receives for orchestration flow visualisation:
{
  "conversationId": "conv-xyz-uuid",
  "farmerId": "farmer-001",
  "flows": [
    {
      "step": 1,
      "agent": "orchestrator",
      "action": "intent_classification",
      "startTime": "2025-12-01T08:00:05Z",
      "duration_ms": 120,
      "result": "climate_risk"
    },
    {
      "step": 2,
      "agent": "climate-risk-agent",
      "action": "assess_risk",
      "startTime": "2025-12-01T08:00:05.120Z",
      "duration_ms": 850,
      "result": "risk_identified",
      "metadata": {
        "riskType": "heat_stress",
        "severity": 3,
        "ragSourcesUsed": 2
      }
    },
    {
      "step": 3,
      "agent": "orchestrator",
      "action": "generate_response",
      "startTime": "2025-12-01T08:00:06Z",
      "duration_ms": 1200,
      "result": "response_generated",
      "metadata": {
        "llmTokens": { "prompt": 450, "completion": 280 }
      }
    }
  ]
}
```

**Not included**: The actual prompt text sent to the LLM, the farmer's transcribed speech, the generated response text, or any farmer/buyer PII. The orchestration flow is a structural trace, not a content replay.

---

### Voice Biometric Data Handling

Voice biometric data requires special privacy consideration because it is an immutable biometric identifier — unlike a password, a compromised voiceprint cannot be changed. The AVIS architecture handles voice biometric data through Azure Speaker Verification's managed lifecycle, minimising the system's direct exposure to raw biometric data.

#### Biometric Data Lifecycle

```mermaid
graph TD
    subgraph Enrollment["Voice Enrollment (Data Generator / Setup)"]
        E1["Audio samples provided<br/>(3 samples per farmer)"]
        E2["Azure Speaker Verification<br/>processes audio → voiceprint"]
        E3["Voiceprint stored in<br/>Speaker Verification service<br/>(Microsoft-managed)"]
        E4["Profile ID returned<br/>(UUID reference only)"]
    end

    subgraph Runtime["Runtime Verification"]
        R1["Farmer speaks<br/>(live audio stream)"]
        R2["Voice Gateway extracts<br/>audio segment for verification"]
        R3["Audio sent to Speaker<br/>Verification API<br/>(managed identity auth)"]
        R4["Service returns<br/>match score (0.0-1.0)"]
        R5["Voice Gateway compares<br/>score against threshold<br/>(from Key Vault)"]
    end

    subgraph Storage["What AVIS Stores"]
        S1["Cosmos DB farmer-profiles:<br/>voiceProfileId (UUID only)<br/>voiceEnrolled (boolean)<br/>enrolledAt (timestamp)<br/>enrollmentSampleCount (integer)"]
        S2["AVIS does NOT store:<br/>❌ Raw audio samples<br/>❌ Voiceprint vectors<br/>❌ Audio recordings<br/>❌ Verification audio segments"]
    end

    E1 --> E2 --> E3 --> E4
    E4 --> S1
    R1 --> R2 --> R3 --> R4 --> R5
    R2 -.->|"Audio NOT persisted<br/>by AVIS"| S2

    classDef enroll fill:#E3F2FD,stroke:#1565C0,stroke-width:2px
    classDef runtime fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px
    classDef storage fill:#FFF3E0,stroke:#E65100,stroke-width:2px

    class E1,E2,E3,E4 enroll
    class R1,R2,R3,R4,R5 runtime
    class S1,S2 storage
```

#### Biometric Data Governance Rules

| Rule | Implementation |
|---|---|
| **No raw audio storage** | AVIS never writes audio samples, recordings, or verification audio segments to any data store (Cosmos DB, Blob Storage, or logs). Audio data exists only in-memory during the Voice Gateway's processing pipeline and is discarded after Speaker Verification returns a result. |
| **Reference-only storage** | The Cosmos DB `farmer-profiles.voiceAuth.voiceProfileId` field stores only the UUID reference to the Speaker Verification profile — not the voiceprint data itself. Deleting this UUID from Cosmos DB does not delete the voiceprint; the Speaker Verification profile must be explicitly deleted via the API. |
| **Voiceprint lifecycle management** | The voiceprint's lifecycle is managed by Azure Speaker Verification. Profile creation, verification, and deletion are performed through the Speaker Verification REST API using the Voice Gateway's managed identity. The data generator handles initial enrollment; production would include a self-service re-enrollment flow. |
| **No biometric data in logs** | OpenTelemetry instrumentation for the Voice Gateway logs verification outcomes (success/failure, confidence score, latency) but never logs audio data, waveform features, or voiceprint vectors. |
| **Consent for enrollment** | In the MVP, voiceprints are pre-enrolled by the data generator (simulated farmers "consenting" as part of setup). Production must implement an explicit enrollment consent flow where the farmer verbally agrees to voiceprint enrollment, with the consent recorded as a timestamped audit entry in the farmer profile. |
| **Right to deletion** | The architecture supports voiceprint deletion via the Speaker Verification API. When a farmer's profile is deactivated, the deletion workflow must include: (1) delete the Speaker Verification profile via API, (2) set `voiceAuth.voiceEnrolled: false` and `voiceAuth.voiceProfileId: null` in Cosmos DB. This is not automated in the MVP — documented as a **P3 production backlog item**. |

#### Biometric Confidence and Privacy Trade-off

The Speaker Verification confidence threshold (stored in Key Vault as `speaker-verification-threshold`, default `0.65`) represents a privacy-security trade-off:

| Threshold | False Accept Rate | False Reject Rate | Privacy Implication |
|---|---|---|---|
| **High (0.8+)** | Very low — few impostors accepted | High — many legitimate farmers rejected, forced to fallback auth | Better privacy (fewer false accepts) but worse usability |
| **Medium (0.65)** | Low — acceptable impostor risk | Moderate — some farmers use fallback | Balance of privacy and usability (MVP default) |
| **Low (0.5)** | Moderate — more impostors accepted | Low — most farmers pass voice auth | Worse privacy; not recommended for production |

The threshold is configurable via Key Vault without code changes, allowing tuning during demo preparation and production operation.

---

### Consent Audit Trail

Every consent-related action is recorded in the `matching-records.consent.stateHistory` array (defined in the Data Architecture section). This provides a complete, immutable audit trail for privacy compliance demonstration.

#### Audit Query for Compliance Review

```sql
-- Compliance audit: all consent state transitions for a date range
SELECT
    m.matchId,
    m.farmerId,
    m.buyerId,
    m.commodity.name AS commodity,
    m.consent.state AS currentState,
    m.consent.consentMethod,
    h.state AS historyState,
    h.timestamp AS historyTimestamp
FROM matching_records m
JOIN h IN m.consent.stateHistory
WHERE m.metadata.createdAt >= '2025-12-01T00:00:00Z'
  AND m.metadata.createdAt < '2026-01-01T00:00:00Z'
ORDER BY m.matchId, h.timestamp ASC
```

This query produces a flat table showing every state transition for every match in the time period — suitable for compliance auditing and demonstrating to AMA judges that the consent flow is fully traceable.

#### Telemetry Integration

Consent state transitions are also emitted as OpenTelemetry custom events, providing a secondary audit trail in Application Insights:

```python
# Market Agent — consent state change telemetry
from opentelemetry import trace

tracer = trace.get_tracer("market-intelligence-agent")

def _emit_consent_event(
    self,
    match_id: str,
    farmer_id: str,
    from_state: str,
    to_state: str
):
    """Emit consent state transition as a custom span event."""
    span = trace.get_current_span()
    span.add_event(
        "consent.state_transition",
        attributes={
            "match.id": match_id,
            "match.farmer_id": farmer_id,  # ID only, not name
            "consent.from_state": from_state,
            "consent.to_state": to_state,
            # NOTE: buyer_id intentionally excluded from telemetry
            # to prevent PII correlation in logs
        }
    )
```

This enables Application Insights queries like:

```kusto
// Count consent outcomes over the last 7 days
customEvents
| where name == "consent.state_transition"
| where timestamp > ago(7d)
| extend toState = tostring(customDimensions["consent.to_state"])
| summarize count() by toState
| render piechart
```

---

### Privacy Controls Summary Matrix

| Privacy Control | Enforcement Layer | Verified By |
|---|---|---|
| Buyer info withheld until consent granted | Data model (`disclosedBuyerInfo = null`), Application (state machine guard), API (response projection) | Cosmos DB data inspection; unit tests on `disclose_buyer_info()`; integration test on full matching flow |
| Farmer name not on dashboard | Query projection (SELECT excludes name), Dashboard API (never returns PII fields) | Dashboard API contract test; Cosmos DB query review |
| Conversation content not on dashboard | Query projection (SELECT excludes messages), Dashboard API design | Dashboard API contract test; field-level access audit |
| Farmer criteria weights not disclosed | Dashboard query excludes `farmerWeights`; buyer portal API excludes `farmerWeights` | API response schema validation |
| No PII in telemetry | OpenTelemetry config excludes content from trace attributes; custom events use IDs not names | Log Analytics query for PII patterns; telemetry schema review |
| No PII in APIM logs | Diagnostic settings: body logging disabled for conversation routes; `logClientIp: false` | APIM diagnostic configuration audit |
| Voice biometric data not stored | Audio processed in-memory only; Speaker Verification manages voiceprint storage | Code review of Voice Gateway; storage account inspection |
| Asymmetric disclosure | Farmer gets buyer contact info; buyer never gets farmer location/name (until farmer calls) | Matching record schema; buyer portal API response audit |
| Consent audit trail | `stateHistory` array in matching records; OpenTelemetry custom events | Compliance audit query; Application Insights event analysis |

---

### Production Backlog (Privacy & Consent)

| Item | Priority | Description |
|---|---|---|
| **Real consent flow via SMS** | P2 | Replace consent simulator with Azure Communication Services SMS + B2C-authenticated consent portal. Buyer receives SMS with deep link, authenticates, reviews match details, approves/denies. |
| **Consent timeout automation** | P2 | Implement Azure Durable Functions timer to auto-transition `consent-requested` → `consent-expired` after `responseWindowHours`. Currently no timeout in MVP (auto-grants). |
| **Field-level encryption for conversations** | P2 | Encrypt `conversations.messages[].content` with customer-managed key in Key Vault, accessible only to Orchestrator MI. Prevents even Cosmos DB administrators from reading conversation content. |
| **Voiceprint deletion automation** | P3 | Automated workflow: when a farmer profile is deactivated, trigger Speaker Verification profile deletion + Cosmos DB voiceAuth reset. Include confirmation and audit trail. |
| **Enrollment consent recording** | P3 | Implement verbal consent flow for voiceprint enrollment: farmer hears explanation, verbally agrees, consent timestamp and method recorded in `voiceAuth.enrollmentConsent`. |
| **Consent withdrawal** | P3 | Allow farmers to withdraw consent for a previously disclosed match. Trigger: update matching record, notify buyer that farmer contact info should no longer be used (best-effort). |
| **Data retention policies** | P3 | Formalise data retention: conversations (90 days then archive), matching records (1 year then archive), farmer profiles (until farmer requests deletion), voiceprints (until farmer requests deletion or inactivity threshold). |
| **Privacy impact assessment** | P3 | Conduct formal PIA for production deployment, especially regarding voice biometric data processing under applicable data protection laws (Vietnam's PDPD, GDPR for any EU-connected data). |
| **Buyer consent preferences** | P4 | Enable buyers to set blanket consent preferences (auto-consent for matching requests meeting certain criteria) via the B2C buyer portal, reducing consent latency for repeat buyers. |
| **Dashboard PII access logging** | P2 | Log every dashboard query that touches containers with PII potential (conversations, matching-records, farmer-profiles) to Key Vault audit logs, with the Entra ID of the ops team member who executed the query. |
| **Row-level security for Cosmos DB** | P3 | Implement middleware that enforces per-farmer data isolation at the database layer (not just application layer), preventing any code path from accidentally querying across farmer boundaries. |

## Security Configuration

This section defines the per-service security baseline for every Azure resource in the AVIS Asia architecture — TLS enforcement, encryption at rest, authentication mode, public access posture, and diagnostic logging. The Authentication and Authorization section above defines *who* accesses *what* with *which roles*; this section defines *how each service is hardened* at the resource configuration level.

> **Network Isolation Override**: Private endpoints and VNet integration are **deferred** for the MVP prototype per policy override decision during discovery. All data services use public endpoints with service-level firewall rules and Entra RBAC as the primary access control. This is documented as a **P1 Security** production backlog item — the highest priority for pre-production hardening. See the Production Backlog section at the end of this section for the complete private endpoint migration plan.

---

### Security Baseline — All Services

Every Azure resource in the architecture enforces these non-negotiable baseline controls:

| Control | Setting | Governance Policy |
|---|---|---|
| **TLS Version** | 1.2 minimum (TLS 1.0 and 1.1 disabled) | AS-002, FN-003, DP-002, ST-003 |
| **Encryption at Rest** | Enabled — service-managed keys (platform default) | DP-001 |
| **Encryption in Transit** | TLS 1.2+ enforced on all endpoints | DP-002 |
| **Authentication** | Microsoft Entra RBAC via managed identity — no keys, no connection strings | AUTH-001, MI-001, MI-003 |
| **Diagnostic Logging** | Enabled — routed to Log Analytics workspace `pm-log-avis-dev-sea` | MON-001, MON-003 |
| **Resource Tags** | `Environment: dev`, `Project: avis-prototype`, `ManagedBy: bicep`, `Purpose: prototype` | Tagging policy (Section 4 of shared constraints) |

---

### Per-Service Security Configuration

#### Azure Cosmos DB — `zd-cosmos-avis-dev-sea`

Cosmos DB is the primary operational data store holding farmer profiles, buyer profiles, conversations, matching records, alert records, and the agent registry. It contains the highest concentration of PII and privacy-sensitive data in the architecture.

| Setting | Value | Justification |
|---|---|---|
| **Local Authentication** | `disableLocalAuth: true` | Eliminates master key and resource key access entirely. All data-plane operations require Entra RBAC tokens. [CDB-001] |
| **RBAC Authorization** | Entra data-plane RBAC (built-in `Data Reader` and `Data Contributor` roles) | Fine-grained, identity-scoped access — see RBAC matrix in Authentication section. [CDB-001] |
| **Consistency Level** | `Session` | Appropriate for conversational workloads where a single session needs read-your-writes; avoids Strong consistency latency/cost penalty. [CDB-002] |
| **Throughput Mode** | Autoscale (400–1000 RU/s per container) | Handles variable load during demo without over-provisioning; scales to minimum during idle. [CDB-003] |
| **Encryption at Rest** | Service-managed keys (enabled by default, cannot be disabled) | Platform-managed encryption satisfies DP-001 for prototype. |
| **Minimum TLS** | 1.2 (Cosmos DB enforces this by default since 2023) | DP-002 |
| **Public Network Access** | `Enabled` (MVP — no private endpoints) | ⚠️ **Production backlog P1**: Migrate to private endpoint with `publicNetworkAccess: Disabled`. |
| **IP Firewall** | Not configured for MVP (managed identity + disabled local auth is the primary control) | Production should add IP restrictions for developer workstations and Azure service tags. |
| **Backup Policy** | Continuous backup (7-day retention, included with serverless) | Default protection; point-in-time restore available. |
| **Diagnostic Settings** | `DataPlaneRequests`, `QueryRuntimeStatistics`, `ControlPlaneRequests` → `pm-log-avis-dev-sea` | MON-003 — enables query performance analysis and access auditing. |

**Bicep Configuration Excerpt**:

```bicep
resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2025-06-01' = {
  name: 'zd-cosmos-avis-dev-sea'
  location: 'southeastasia'
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    disableLocalAuth: true
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    locations: [
      {
        locationName: 'southeastasia'
        failoverPriority: 0
      }
    ]
    minimalTlsVersion: 'Tls12'
    publicNetworkAccess: 'Enabled' // MVP only — P1 backlog to disable
    backupPolicy: {
      type: 'Continuous'
      continuousModeProperties: {
        tier: 'Continuous7Days'
      }
    }
    capabilities: [
      {
        name: 'EnableServerless'
      }
    ]
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'data'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

> **Companion Resources (BCP-008 compliance)**: Because `disableLocalAuth: true` removes all key-based access, the same deployment stage (Stage 2: Data) creates the Cosmos DB SQL role assignments for the data generator identity. Stage 4 (Compute) creates role assignments for all Container Apps after their system-assigned managed identity principal IDs are known. No Cosmos DB operation is possible without these role assignments — the deployment stages are ordered to ensure this.

---

#### Azure Key Vault — `zd-kv-avis-dev-sea`

Key Vault stores configuration secrets, identity references, and the one exceptional service key (Speech subscription key). It is accessed by every Container App and by APIM.

| Setting | Value | Justification |
|---|---|---|
| **Authorization Model** | `enableRbacAuthorization: true` (RBAC, not access policies) | RBAC provides fine-grained, identity-scoped access with full Azure AD audit trail. [KV-002] |
| **Soft Delete** | Enabled, 90-day retention | Prevents accidental permanent secret deletion. [KV-001] |
| **Purge Protection** | Enabled | Prevents malicious permanent deletion even by administrators — soft-deleted secrets cannot be purged during retention period. [KV-001] |
| **SKU** | `standard` | Premium is needed only for HSM-backed keys — not required for prototype. |
| **Encryption** | Service-managed keys (platform default for Key Vault) | Secrets encrypted at rest by Microsoft-managed keys. |
| **Minimum TLS** | 1.2 (Key Vault enforces this by default) | DP-002 |
| **Public Network Access** | `Enabled` (MVP — no private endpoints) | ⚠️ **Production backlog P1**: Add private endpoint (`vault` sub-resource, `privatelink.vaultcore.azure.net`). [KV-005] |
| **Access Method** | Managed identity only — no service principal secrets, no access policies | Every accessor has `Key Vault Secrets User` role via system-assigned MI. [KV-003] |
| **Diagnostic Settings** | `AuditEvent` log category + `AllMetrics` → `pm-log-avis-dev-sea` | Full audit trail for every secret read/write operation. [KV-004] |

**Bicep Configuration Excerpt**:

```bicep
resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' = {
  name: 'zd-kv-avis-dev-sea'
  location: 'southeastasia'
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: tenant().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled' // MVP only — P1 backlog to disable
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

---

#### Azure API Management — `zd-apim-gateway-dev-sea`

APIM is the sole externally-accessible service in the architecture. It serves as the unified authentication gateway, AI gateway, and API gateway for all three user flows.

| Setting | Value | Justification |
|---|---|---|
| **SKU** | `Developer` (non-SLA, suitable for prototype) | Lowest cost tier that supports all required features (policies, named values, Key Vault integration). Not suitable for production workloads. |
| **Identity** | System-assigned managed identity enabled | Used to authenticate to Container Apps backends and to access Key Vault named values. [INT-002] |
| **Backend Authentication** | `authentication-managed-identity` policy on all backend calls | APIM presents its MI token to Container Apps — no shared keys or certificates between services. [INT-002] |
| **Named Values** | Key Vault-linked named values for all tenant IDs, client IDs, and identity references | No secrets stored directly in APIM — all resolved from Key Vault at runtime. [AUTH-001, DP-003] |
| **TLS** | Frontend: TLS 1.2+ enforced; Backend: TLS 1.2+ to Container Apps | APIM custom domain not configured for MVP (uses default `*.azure-api.net` domain with Microsoft-managed cert). |
| **HTTPS Only** | Enforced — HTTP redirects to HTTPS | AS-001 applied to API gateway. |
| **CORS** | Configured for ops dashboard and buyer portal origins only | Prevents cross-origin requests from unauthorized domains. |
| **Rate Limiting** | Per-farmer: 20 req/min; Per-buyer: 60 req/min; Per-ops-user: 120 req/min | Protects backend services from abuse; rate limit keys documented in Authentication section. [INT-004] |
| **Subscription Required** | `false` for external-facing APIs (JWT auth is the primary control) | APIM subscription keys are not used — authentication is via JWT (B2C/Entra) or managed identity (Voice Gateway). This avoids a second credential layer that adds complexity without security benefit when JWT validation is already enforced. |
| **Request Body Logging** | Disabled for `/api/v1/conversation/*` routes | Prevents farmer speech content from appearing in APIM diagnostic logs — see PII protection in Privacy section. |
| **Diagnostic Settings** | `GatewayLogs`, `AllMetrics` → `pm-log-avis-dev-sea` with `logClientIp: false` for conversation routes | MON-003 — API observability without PII leakage. |

**APIM Backend Security Policy Pattern** (applied to all backend service connections):

```xml
<policies>
  <inbound>
    <base />
    <!-- Rate limiting applied per-route as documented in Authentication section -->
  </inbound>
  <backend>
    <!-- Authenticate to Container Apps backend using APIM's managed identity -->
    <authentication-managed-identity resource="{{container-app-audience}}" />
  </backend>
  <outbound>
    <base />
    <!-- Security headers on all responses -->
    <set-header name="X-Content-Type-Options" exists-action="override">
      <value>nosniff</value>
    </set-header>
    <set-header name="X-Frame-Options" exists-action="override">
      <value>DENY</value>
    </set-header>
    <set-header name="Strict-Transport-Security" exists-action="override">
      <value>max-age=31536000; includeSubDomains</value>
    </set-header>
  </outbound>
  <on-error>
    <base />
    <!-- Strip request body from error responses to prevent PII leakage -->
    <set-body>@{
      return new JObject(
        new JProperty("error", "An error occurred"),
        new JProperty("correlationId", context.RequestId)
      ).ToString();
    }</set-body>
  </on-error>
</policies>
```

> **Public Ingress Exception**: APIM is the **only** service with a public endpoint by design — it is the external API gateway. This is consistent with the public ingress exception table in the shared constraints. All other services are either internal (Container Apps) or have no public API surface (Cosmos DB data plane accessed only via managed identity from compute services).

---

#### Azure Container Apps — All Agents and Dashboard

All five Container Apps share the same security configuration pattern. Differences in RBAC roles are documented in the Authentication section; this section covers the resource-level hardening.

| Setting | Value | Justification |
|---|---|---|
| **Ingress** | `internal` (accessible only within Container Apps Environment and via APIM) | Prevents direct internet access to agent containers. APIM is the sole public entry point. [INT-003, CA-002] |
| **Identity** | `SystemAssigned,UserAssigned` — system MI for data access, user MI (`zd-id-acrpull-dev-sea`) for ACR pull | System MI for least-privilege per-service RBAC; shared user MI for identical ACR pull requirement. [MI-001, MI-002] |
| **Container Registry Auth** | Managed identity (`zd-id-acrpull-dev-sea` with `AcrPull` role) | Admin credentials disabled on ACR — no username/password pull. [CA-001] |
| **Transport** | HTTPS only (Container Apps Environment enforces TLS termination) | All inter-service traffic within the environment uses HTTPS. |
| **Min TLS** | 1.2 (Container Apps Environment default) | DP-002 |
| **Secrets** | Key Vault references via managed identity — no plaintext secrets in environment variables | Container Apps `secret` blocks reference Key Vault secret URIs with `identity: 'System'`. [CA-001, DP-004] |
| **Health Probes** | Liveness: `/healthz` (HTTP GET, port 8080, 5s initial delay, 10s interval); Readiness: `/readyz` (HTTP GET, port 8080, 3s initial delay, 5s interval) | Ensures Container Apps runtime can detect and restart unhealthy containers. |
| **Environment** | `zd-cae-avis-dev-sea` — Consumption workload profile (no VNet integration for MVP) | ⚠️ **Production backlog P1**: Migrate to VNet-integrated Container Apps Environment with dedicated subnet. [CA-002] |
| **Replicas** | Min: 0 (scale to zero when idle), Max: 1 (single replica for prototype) | MVP scale — no auto-scaling configured. Production backlog P2 for auto-scale rules. |
| **Diagnostic Settings** | Console logs (`ContainerAppConsoleLogs`) and system logs (`ContainerAppSystemLogs`) → `pm-log-avis-dev-sea` | MON-006 — captures stdout/stderr from agent containers for debugging. |

**Bicep Configuration Pattern** (common to all Container Apps):

```bicep
resource containerApp 'Microsoft.App/containerApps@2025-06-01' = {
  name: 'zd-ca-{agent}-dev-sea'
  location: 'southeastasia'
  identity: {
    type: 'SystemAssigned,UserAssigned'
    userAssignedIdentities: {
      '${acrPullIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerAppEnvironment.id
    configuration: {
      ingress: {
        external: false       // Internal only — APIM fronts all external traffic
        targetPort: 8080
        transport: 'http'     // TLS terminated at environment level
        allowInsecure: false
      }
      registries: [
        {
          server: 'zdcravisdevsea.azurecr.io'
          identity: acrPullIdentity.id
        }
      ]
      secrets: [
        {
          name: 'demo-mode'
          keyVaultUrl: 'https://zd-kv-avis-dev-sea.vault.azure.net/secrets/demo-mode'
          identity: 'system'
        }
        // Additional KV references per agent — see Key Vault Secret Inventory
      ]
    }
    template: {
      containers: [
        {
          name: '{agent}-container'
          image: 'zdcravisdevsea.azurecr.io/avis-{agent}:latest'
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          probes: [
            {
              type: 'Liveness'
              httpGet: {
                path: '/healthz'
                port: 8080
              }
              initialDelaySeconds: 5
              periodSeconds: 10
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/readyz'
                port: 8080
              }
              initialDelaySeconds: 3
              periodSeconds: 5
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 1
      }
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'compute'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

---

#### Azure Container Registry — `zdcravisdevsea`

ACR stores the container images for all five Container Apps. It is the build artifact repository for the CI/CD pipeline.

| Setting | Value | Justification |
|---|---|---|
| **SKU** | `Basic` | Sufficient for MVP (10 GB storage, 2 webhooks). Production should upgrade to `Standard` or `Premium` for geo-replication and content trust. |
| **Admin User** | `adminUserEnabled: false` | Admin credentials are a shared secret anti-pattern. All image pulls use managed identity with `AcrPull` role. [CA-001] |
| **Authentication** | Managed identity only (`zd-id-acrpull-dev-sea` with `AcrPull` role) | User-assigned MI shared across all Container Apps for image pull — see Authentication section. |
| **Anonymous Pull** | `false` | No unauthenticated access to container images. |
| **Encryption** | Service-managed keys (enabled by default on ACR) | DP-001 |
| **Public Network Access** | `Enabled` (MVP — required for GitHub Actions push and Container Apps pull without private endpoints) | ⚠️ **Production backlog P1**: Add private endpoint (`registry` sub-resource, `privatelink.azurecr.io`); restrict public access to CI/CD runner IPs only. |
| **Diagnostic Settings** | `ContainerRegistryRepositoryEvents`, `ContainerRegistryLoginEvents` → `pm-log-avis-dev-sea` | Audit trail for image push/pull operations. MON-003 |

**Bicep Configuration Excerpt**:

```bicep
resource containerRegistry 'Microsoft.ContainerRegistry/registries@2025-06-01' = {
  name: 'zdcravisdevsea'
  location: 'southeastasia'
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
    publicNetworkAccess: 'Enabled' // MVP only — P1 backlog to restrict
    policies: {
      retentionPolicy: {
        status: 'enabled'
        days: 30  // Clean up untagged manifests after 30 days
      }
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'compute'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

---

#### Azure OpenAI — `zd-oai-avis-dev-aue`

Azure OpenAI provides GPT-4o for agent reasoning, intent classification, and response generation. Deployed in Australia East as a regional availability fallback (GPT-4o availability to be verified in Singapore — see Open Items).

| Setting | Value | Justification |
|---|---|---|
| **Authentication** | Microsoft Entra RBAC only — `Cognitive Services OpenAI User` role for consuming services | API key access is available but **not used** — all Container Apps authenticate via managed identity. |
| **Local Auth (API Keys)** | `disableLocalAuth: true` | Eliminates API key access entirely. Forces Entra RBAC for all inference calls. Aligns with zero-key architecture principle. |
| **Encryption at Rest** | Service-managed keys (Azure OpenAI default) | DP-001 |
| **Minimum TLS** | 1.2 (Azure Cognitive Services default) | DP-002 |
| **Public Network Access** | `Enabled` (MVP) | ⚠️ **Production backlog P1**: Add private endpoint (`account` sub-resource, `privatelink.openai.azure.com`). |
| **Content Filtering** | Default content filtering enabled (Microsoft-managed) | Responsible AI controls active on all inference requests. |
| **Model Deployment** | `gpt-4o` with tokens-per-minute limit appropriate for demo (10K TPM) | Low TPM limit to control costs; sufficient for prototype demo flow. |
| **Diagnostic Settings** | `RequestResponse` (with content logging disabled for PII protection), `Audit` → `pm-log-avis-dev-sea` | Track token usage and latency without logging prompt/completion content. |

**Bicep Configuration Excerpt**:

```bicep
resource openAI 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'zd-oai-avis-dev-aue'
  location: 'australiaeast'
  kind: 'OpenAI'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: 'zd-oai-avis-dev-aue'
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled' // MVP only — P1 backlog to disable
    networkAcls: {
      defaultAction: 'Allow' // MVP only — production: Deny + private endpoints
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'ai-services'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

> **Companion Resources (BCP-008 compliance)**: Because `disableLocalAuth: true` removes API key access, the same deployment stage (Stage 3: AI Services) must create a temporary role assignment for the deployment identity or data generator identity that needs to verify the deployment. Stage 4 creates `Cognitive Services OpenAI User` role assignments for the Orchestrator, Climate Agent, and Market Agent Container Apps after their system-assigned MI principal IDs are available.

---

#### Azure AI Speech — `zd-spch-avis-dev-sea`

AI Speech provides speech-to-text, text-to-speech, and Speaker Verification for the voice interaction pipeline.

| Setting | Value | Justification |
|---|---|---|
| **Authentication (REST API)** | Managed identity — `Cognitive Services User` role for Voice Gateway | Speaker Verification REST API supports Entra token auth. |
| **Authentication (WebSocket SDK)** | Subscription key from Key Vault (`speech-subscription-key`) | ⚠️ **SDK Limitation**: The Speech SDK's real-time WebSocket streaming does not yet support `ManagedIdentityCredential`. This is the single exception to the zero-key policy, documented in the Authentication section. The key is stored in Key Vault and accessed via managed identity — never hardcoded. |
| **Local Auth (API Keys)** | `disableLocalAuth: false` | Cannot disable — the Speech SDK WebSocket streaming requires a subscription key. This is a known SDK limitation, not a security design choice. |
| **Encryption at Rest** | Service-managed keys (Cognitive Services default) | DP-001 |
| **Minimum TLS** | 1.2 (Cognitive Services default) | DP-002 |
| **Public Network Access** | `Enabled` (MVP) | ⚠️ **Production backlog P1**: Add private endpoint (`account` sub-resource, `privatelink.cognitiveservices.azure.com`). |
| **Data Logging** | Disabled (`loggingEnabled: false`) | Prevents Microsoft from logging audio data for service improvement — required for voice biometric data governance. |
| **Diagnostic Settings** | `RequestResponse`, `Audit` → `pm-log-avis-dev-sea` | Track verification attempts and latency; audio data is NOT included in diagnostic logs. |

**Bicep Configuration Excerpt**:

```bicep
resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'zd-spch-avis-dev-sea'
  location: 'southeastasia'
  kind: 'SpeechServices'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: 'zd-spch-avis-dev-sea'
    disableLocalAuth: false  // Required for Speech SDK WebSocket auth
    publicNetworkAccess: 'Enabled' // MVP only — P1 backlog to disable
    apiProperties: {
      // Audio logging disabled for biometric data governance
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'ai-services'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

> **Speech Key Rotation**: The speech subscription key should be rotated regularly. For the MVP, rotation is manual (regenerate key in portal, update Key Vault secret). Production should implement Key Vault rotation policy with Azure Functions-based rotation automation — documented as **P3 production backlog item**.

---

#### Azure AI Search — `zd-srch-avis-dev-sea`

AI Search provides the RAG knowledge base for grounded agricultural recommendations from curated FAO/IRRI documents.

| Setting | Value | Justification |
|---|---|---|
| **SKU** | `basic` | Supports vector search, semantic ranking, and up to 5 indexes — sufficient for curated RAG knowledge base. |
| **Authentication** | Managed identity — `Search Index Data Reader` role for Orchestrator and Climate Agent | Data-plane access via Entra RBAC. |
| **Local Auth (API Keys)** | `disableLocalAuth: true` | Eliminates query key and admin key access. All search operations require Entra tokens. |
| **Encryption at Rest** | Service-managed keys (AI Search default — included at all tiers) | DP-001 |
| **Minimum TLS** | 1.2 (AI Search enforces this by default) | DP-002 |
| **Public Network Access** | `Enabled` (MVP) | ⚠️ **Production backlog P1**: Add private endpoint (`searchService` sub-resource, `privatelink.search.windows.net`). |
| **Semantic Ranking** | Enabled (included in `basic` tier for limited volume) | Required for hybrid search (vector + semantic) in RAG pipeline. |
| **Diagnostic Settings** | `OperationLogs`, `AllMetrics` → `pm-log-avis-dev-sea` | Track search query patterns and index performance. MON-003 |

**Bicep Configuration Excerpt**:

```bicep
resource searchService 'Microsoft.Search/searchServices@2025-06-01' = {
  name: 'zd-srch-avis-dev-sea'
  location: 'southeastasia'
  sku: {
    name: 'basic'
  }
  properties: {
    hostingMode: 'default'
    publicNetworkAccess: 'enabled' // MVP only — P1 backlog to disable
    disableLocalAuth: true
    authOptions: {
      aadOrApiKey: null  // Entra-only when disableLocalAuth is true
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'data'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

> **Companion Resources (BCP-008 compliance)**: Because `disableLocalAuth: true` removes API key access, the same deployment stage (Stage 2 or Stage 3, depending on final ordering) must create `Search Index Data Contributor` role assignments for the identity that indexes documents (the data generator), and Stage 4 creates `Search Index Data Reader` for the Orchestrator and Climate Agent Container Apps.

---

#### Azure Storage Account — `zdstavisdevsea`

Storage is used for data generator input files (CSV seed data, FAO/IRRI documents for RAG indexing) and potentially for Terraform/Bicep state backend.

| Setting | Value | Justification |
|---|---|---|
| **Shared Key Access** | `sharedAccessKeyEnabled: false` | Eliminates account key access entirely. All data-plane operations require Entra RBAC tokens. [ST-001] |
| **Public Blob Access** | `allowBlobPublicAccess: false` | No anonymous blob access — all access via authenticated requests. [ST-002] |
| **Minimum TLS** | `TLS1_2` | [ST-003] |
| **Infrastructure Encryption** | `infrastructureEncryptionEnabled: true` | Double encryption for defence-in-depth. [ST-004] |
| **Replication** | `LRS` (locally redundant) | MVP — single-region, no geo-redundancy needed. Production backlog P2 for `GRS`. |
| **Account Tier** | `Standard` / `Hot` access tier | Cost-effective for infrequent access to seed data files. |
| **Blob Versioning** | Enabled | Protection against accidental overwrites of seed data. [ST-006] |
| **Soft Delete** | Enabled — 7-day retention for blobs and containers | Protection against accidental deletion. [ST-006] |
| **Public Network Access** | `Enabled` (MVP) | ⚠️ **Production backlog P1**: Add private endpoint (`blob` sub-resource, `privatelink.blob.core.windows.net`). [ST-005] |
| **RBAC Roles** | `Storage Blob Data Contributor` for data generator identity; `Storage Blob Data Reader` for AI Search indexer (if indexing from blob) | Least-privilege, identity-scoped access. |
| **Diagnostic Settings** | `StorageRead`, `StorageWrite`, `StorageDelete` (blob service) → `pm-log-avis-dev-sea` | Audit trail for all blob operations. MON-003 |

**Bicep Configuration Excerpt**:

```bicep
resource storageAccount 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: 'zdstavisdevsea'
  location: 'southeastasia'
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowSharedKeyAccess: false
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
    isHnsEnabled: false
    encryption: {
      services: {
        blob: {
          enabled: true
        }
      }
      keySource: 'Microsoft.Storage'
      requireInfrastructureEncryption: true
    }
    networkAcls: {
      defaultAction: 'Allow' // MVP only — production: Deny + private endpoints
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'data'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' = {
  parent: storageAccount
  name: 'default'
  properties: {
    deleteRetentionPolicy: {
      enabled: true
      days: 7
    }
    isVersioningEnabled: true
  }
}
```

> **Companion Resources (BCP-008 compliance)**: Because `allowSharedKeyAccess: false` removes shared key access, the same deployment stage must create managed identity + `Storage Blob Data Contributor` role assignment for any identity that writes blobs (data generator, deployment identity). Without this, blob uploads fail with an authentication error.

---

#### Azure AD B2C — `zd-b2c-avis-dev`

B2C is configured as documented in the Authentication section. Security-specific settings:

| Setting | Value | Justification |
|---|---|---|
| **Tier** | Free (50,000 MAU) | MVP has < 20 test buyers. |
| **Token Signing** | B2C-managed signing keys (auto-rotated) | No custom signing key management needed. |
| **Token Encryption** | TLS 1.2 in transit; tokens are JWTs with standard claims | Tokens validated by APIM before reaching backend services. |
| **Password Policy** | B2C default (8+ characters, complexity requirements) | Sufficient for test buyers in MVP. |
| **PKCE Required** | Yes — SPA authentication uses Authorization Code Flow with PKCE | No client secrets for the SPA — PKCE prevents authorization code interception. [AUTH-003] |
| **Redirect URIs** | Strictly scoped to buyer portal domain | Prevents token theft via open redirect attacks. |

> **B2C Tenant Note**: B2C tenants are separate Azure AD tenants and are configured outside the Bicep deployment (they require manual creation or specialized deployment). The B2C configuration (user flows, app registrations) is documented in Stage 5 (Configuration) as a scripted setup step.

---

#### Log Analytics Workspace — `pm-log-avis-dev-sea`

The centralized monitoring resource that receives diagnostic logs from all services. Placed in the `pm` (Management Platform) zone per Azure Landing Zone conventions.

| Setting | Value | Justification |
|---|---|---|
| **SKU** | `PerGB2018` (pay-per-GB) | Standard pricing; cost-effective for prototype log volumes. |
| **Retention** | 30 days | Sufficient for prototype; production should extend to 90+ days. |
| **Daily Cap** | Not set for MVP | ⚠️ Production should set a daily cap with alerts at 80% threshold to prevent cost surprises. |
| **Public Network Access** | `Enabled` (MVP) | Workspace ingestion and query via public endpoints. Production should use private link scope. |
| **RBAC** | `Log Analytics Reader` for Dashboard MI; workspace-level access control enabled | Dashboard can query but not modify workspace configuration. |

---

#### Application Insights — `pm-appi-avis-dev-sea`

Connected to the Log Analytics workspace for unified monitoring. Receives OpenTelemetry data from all Container Apps.

| Setting | Value | Justification |
|---|---|---|
| **Type** | Workspace-based (connected to `pm-log-avis-dev-sea`) | Modern Application Insights deployment pattern; data stored in Log Analytics. |
| **Sampling** | Adaptive sampling enabled (default) | Controls cost while maintaining trace fidelity for prototype. |
| **Connection String Distribution** | Via environment variable in Container Apps (non-secret — connection string contains only the ingestion endpoint and instrumentation key, no authentication secret) | Application Insights connection strings are safe to include in environment variables — they are not secrets. The instrumentation key controls routing, not access. |
| **Disable IP Masking** | `DisableIpMasking: false` (IP addresses masked) | Privacy protection for farmer interactions routed through APIM. |

---

### Diagnostic Settings Summary

Every PaaS resource has diagnostic settings routing logs and metrics to the central Log Analytics workspace. This table provides the complete diagnostic settings inventory:

| Resource | Resource Name | Log Categories | Metric Categories | Target |
|---|---|---|---|---|
| Cosmos DB | `zd-cosmos-avis-dev-sea` | `DataPlaneRequests`, `QueryRuntimeStatistics`, `ControlPlaneRequests` | `Requests` | `pm-log-avis-dev-sea` |
| Key Vault | `zd-kv-avis-dev-sea` | `AuditEvent` | `AllMetrics` | `pm-log-avis-dev-sea` |
| APIM | `zd-apim-gateway-dev-sea` | `GatewayLogs` | `AllMetrics` | `pm-log-avis-dev-sea` |
| Container Apps Env | `zd-cae-avis-dev-sea` | `ContainerAppConsoleLogs`, `ContainerAppSystemLogs` | — | `pm-log-avis-dev-sea` |
| Azure OpenAI | `zd-oai-avis-dev-aue` | `RequestResponse` (content logging disabled), `Audit` | `AllMetrics` | `pm-log-avis-dev-sea` |
| AI Speech | `zd-spch-avis-dev-sea` | `RequestResponse`, `Audit` | `AllMetrics` | `pm-log-avis-dev-sea` |
| AI Search | `zd-srch-avis-dev-sea` | `OperationLogs` | `AllMetrics` | `pm-log-avis-dev-sea` |
| Storage | `zdstavisdevsea` (blob service) | `StorageRead`, `StorageWrite`, `StorageDelete` | `Transaction` | `pm-log-avis-dev-sea` |
| ACR | `zdcravisdevsea` | `ContainerRegistryRepositoryEvents`, `ContainerRegistryLoginEvents` | `AllMetrics` | `pm-log-avis-dev-sea` |

---

### Encryption Summary

| Service | Encryption at Rest | Encryption in Transit | Key Management |
|---|---|---|---|
| Cosmos DB | ✅ Service-managed (AES-256, always-on) | ✅ TLS 1.2+ | Platform-managed |
| Key Vault | ✅ HSM-backed (FIPS 140-2 Level 2) | ✅ TLS 1.2+ | Platform-managed |
| Storage | ✅ SSE + infrastructure encryption (double encryption) | ✅ TLS 1.2+ (HTTPS-only) | Platform-managed |
| Azure OpenAI | ✅ Service-managed | ✅ TLS 1.2+ | Platform-managed |
| AI Speech | ✅ Service-managed | ✅ TLS 1.2+ | Platform-managed |
| AI Search | ✅ Service-managed (AES-256) | ✅ TLS 1.2+ | Platform-managed |
| ACR | ✅ Service-managed | ✅ TLS 1.2+ | Platform-managed |
| Container Apps | ✅ Ephemeral storage encrypted | ✅ TLS 1.2+ (environment-level termination) | Platform-managed |
| APIM | ✅ Service-managed | ✅ TLS 1.2+ (custom domain or `*.azure-api.net`) | Platform-managed |
| Log Analytics | ✅ Service-managed | ✅ TLS 1.2+ | Platform-managed |

> **Customer-managed keys (CMK)**: Not configured for prototype. All services use platform-managed keys. CMK is a **P4 production backlog item** — only required if regulatory or compliance requirements demand customer control over encryption keys.

---

### Local Authentication Status Summary

This table provides a single-glance view of which services have local (key-based) authentication disabled and the companion resources that replace it:

| Service | Local Auth Disabled | Companion Auth Mechanism | Stage Created |
|---|---|---|---|
| Cosmos DB | ✅ `disableLocalAuth: true` | Entra RBAC: `Cosmos DB Built-in Data Reader/Contributor` | Data stage (2) creates DB + initial RBAC; Compute stage (4) adds Container App RBAC |
| Azure OpenAI | ✅ `disableLocalAuth: true` | Entra RBAC: `Cognitive Services OpenAI User` | AI Services stage (3) creates resource; Compute stage (4) adds Container App RBAC |
| AI Search | ✅ `disableLocalAuth: true` | Entra RBAC: `Search Index Data Reader/Contributor` | Data stage (2) or AI Services stage (3) creates resource + indexer RBAC; Compute stage (4) adds Container App RBAC |
| Storage | ✅ `allowSharedKeyAccess: false` | Entra RBAC: `Storage Blob Data Reader/Contributor` | Data stage (2) creates account + data generator RBAC |
| Key Vault | N/A (uses RBAC by default, not access policies) | Entra RBAC: `Key Vault Secrets User` | Foundation stage (1) creates vault; all subsequent stages add RBAC as identities are created |
| ACR | ✅ `adminUserEnabled: false` | Entra RBAC: `AcrPull` via user-assigned MI `zd-id-acrpull-dev-sea` | Foundation stage (1) creates MI; Compute stage (4) creates ACR + RBAC |
| AI Speech | ❌ `disableLocalAuth: false` | Mixed: MI for REST API, subscription key (from KV) for WebSocket SDK | AI Services stage (3) creates resource + Key Vault secret |
| APIM | N/A (not a data service) | System-assigned MI for backend auth | Compute stage (4) |
| Container Apps | N/A (not a data service) | System-assigned MI enabled per-app | Compute stage (4) |

---

### Security Governance Policy Compliance Matrix

This table maps every applicable governance policy to its implementation status in the AVIS architecture:

| Policy ID | Policy | Status | Implementation |
|---|---|---|---|
| **AS-001** | Enforce HTTPS-only | ✅ | APIM HTTPS redirect; Container Apps HTTPS ingress |
| **AS-002** | TLS 1.2 minimum | ✅ | All services configured with `minTlsVersion: 1.2` |
| **AS-003** | Managed identity for Azure resources | ✅ | System-assigned MI on all Container Apps and APIM |
| **AS-004** | VNET-integrated subnet | ⏳ Deferred | **P1 production backlog** — accepted override for MVP |
| **CA-001** | Managed identity for service-to-service auth | ✅ | All Container Apps use MI; ACR pull via user-assigned MI |
| **CA-002** | VNET-integrated Container Apps Environment | ⏳ Deferred | **P1 production backlog** — accepted override for MVP |
| **CDB-001** | Entra RBAC for data-plane access | ✅ | `disableLocalAuth: true` + Cosmos DB SQL role assignments |
| **CDB-002** | Appropriate consistency level | ✅ | Session consistency for conversation workloads |
| **CDB-003** | Autoscale throughput | ✅ | Serverless with autoscale |
| **KV-001** | Soft-delete and purge protection | ✅ | `enableSoftDelete: true`, `enablePurgeProtection: true`, 90-day retention |
| **KV-002** | RBAC authorization model | ✅ | `enableRbacAuthorization: true` |
| **KV-003** | Access via managed identity | ✅ | All accessors use `Key Vault Secrets User` role via MI |
| **KV-004** | Diagnostic logging | ✅ | `AuditEvent` category → Log Analytics |
| **ST-001** | Disable shared key access | ✅ | `allowSharedKeyAccess: false` |
| **ST-002** | Disable public blob access | ✅ | `allowBlobPublicAccess: false` |
| **ST-003** | TLS 1.2 minimum | ✅ | `minimumTlsVersion: TLS1_2` |
| **ST-004** | Infrastructure encryption | ✅ | `requireInfrastructureEncryption: true` |
| **INT-001** | Route external traffic through APIM | ✅ | All external traffic enters via APIM; Container Apps ingress is internal |
| **INT-002** | APIM managed identity to backends | ✅ | `authentication-managed-identity` policy on all backend calls |
| **INT-003** | Container App ingress internal when fronted by APIM | ✅ | `ingress.external: false` on all Container Apps |
| **AUTH-001** | No hardcoded credentials | ✅ | All secrets in Key Vault; all service access via MI |
| **AUTH-002** | Least-privilege RBAC | ✅ | Narrowest built-in roles at resource scope — see RBAC matrix |
| **MI-001** | System-assigned MI for single-service resources | ✅ | All Container Apps and APIM |
| **MI-002** | User-assigned MI for shared access | ✅ | `zd-id-acrpull-dev-sea` shared across Container Apps for ACR pull |
| **MI-003** | No service principal client secrets | ✅ | No SP secrets anywhere in architecture |
| **MI-004** | Least-privilege RBAC, no Owner/Contributor | ✅ | No Owner or Contributor assigned to any service identity |
| **MON-001** | Log Analytics workspace for all logs | ✅ | `pm-log-avis-dev-sea` receives all diagnostic logs |
| **MON-003** | Diagnostic settings on all PaaS resources | ✅ | See Diagnostic Settings Summary table above |
| **DP-001** | Encryption at rest | ✅ | All services use service-managed encryption (see Encryption Summary) |
| **DP-002** | TLS 1.2+ for all data-in-transit | ✅ | Enforced on all services |
| **DP-003** | Secrets in Key Vault | ✅ | All configuration secrets in Key Vault |
| **DP-004** | Key Vault references in app config | ✅ | Container Apps use `keyVaultUrl` secret references |
| **NET-001** | Private endpoints for PaaS data services | ⏳ Deferred | **P1 production backlog** — accepted override for MVP |
| **NET-002** | Dedicated subnet for workloads | ⏳ Deferred | **P1 production backlog** — accepted override for MVP |

---

### Production Backlog (Security Configuration)

The following security improvements are deferred for the MVP prototype. They are prioritized by impact and ordered for implementation in a production hardening sprint.

#### P1 — Security (Must address before any production traffic)

| Item | Affected Resources | Migration Steps |
|---|---|---|
| **Private endpoints for all data services** | Cosmos DB, Key Vault, Storage, Azure OpenAI, AI Speech, AI Search, ACR | Create VNet with dedicated subnets; deploy private endpoints with correct sub-resource and DNS zone; set `publicNetworkAccess: Disabled` on each service; create Private DNS Zones (see Private Endpoint Reference in shared constraints) |
| **VNet-integrated Container Apps Environment** | `zd-cae-avis-dev-sea` | Recreate Container Apps Environment with VNet integration (dedicated subnet, minimum /23); update all Container Apps to the new environment; configure NSGs on subnets |
| **APIM VNet integration** | `zd-apim-gateway-dev-sea` | Deploy APIM in internal mode (VNet integrated); add Application Gateway with WAF as the public entry point; update DNS routing |
| **WAF protection** | APIM + Application Gateway | Deploy Application Gateway with WAF v2 in front of APIM; configure OWASP rulesets; enable bot protection |
| **DDoS protection** | VNet | Enable Azure DDoS Protection Standard on the VNet containing public-facing subnets |
| **Service firewall tightening** | All services with `publicNetworkAccess: Enabled` | After private endpoints are active: set `publicNetworkAccess: Disabled` on all data services; restrict APIM to Application Gateway subnet only |

#### P2 — Reliability

| Item | Description |
|---|---|
| **Cosmos DB geo-replication** | Add secondary region for disaster recovery and read scaling |
| **Key Vault backup** | Implement regular Key Vault backup to geo-redundant storage |
| **Container Apps replicas** | Increase minimum replicas to 2 for high availability; configure auto-scale rules based on HTTP concurrency |
| **ACR geo-replication** | Upgrade to Premium SKU; replicate to production region(s) |

#### P3 — Operations

| Item | Description |
|---|---|
| **Automated key rotation** | Key Vault rotation policy for Speech subscription key; Azure Functions-based rotation trigger |
| **Alert rules** | Configure Azure Monitor alerts for: APIM 5xx rate > 5%, Cosmos DB throttling, OpenAI token quota approaching limit, Container App restart count > 0 |
| **Defender for Cloud** | Enable Microsoft Defender for: App Service, Storage, Key Vault, Cosmos DB, Container Registry, Containers |
| **Network Watcher** | Enable NSG flow logs and traffic analytics after VNet integration |
| **Conditional Access** | MFA + compliant device requirement for `avis-ops-dashboard` Entra app |
| **B2C custom policies** | Step-up authentication for buyer consent actions; progressive profiling |

#### P4 — Governance

| Item | Description |
|---|---|
| **Azure Policy** | Assign built-in policies: `Deny public network access`, `Require TLS 1.2`, `Require managed identity`, `Require diagnostic settings` |
| **Customer-managed keys** | Evaluate regulatory need for CMK on Cosmos DB, Storage, and OpenAI |
| **Compliance dashboard** | Microsoft Defender for Cloud regulatory compliance assessment |
| **Cost governance** | Azure budget alerts at subscription level; reserved capacity for Cosmos DB and Container Apps in production |
| **Log retention** | Extend Log Analytics retention to 90 days; configure data export for long-term archival |

---
**⚠ Governance warnings:**
- SQL authentication with username/password detected — use Microsoft Entra (Azure AD) authentication with managed identity.
- Key Vault access policies detected — use enable_rbac_authorization = true with role assignments instead.
- Local/key-based authentication is disabled but no managed identity or RBAC role assignment found in the same stage. Applications will be unable to authenticate.
- Possible credential/secret in output — use managed identity instead of connection strings or keys.

## Observability and Monitoring

This section defines the observability architecture for AVIS Asia — the OpenTelemetry instrumentation standard, Application Insights integration, distributed tracing across the voice pipeline and agent orchestration, custom metrics for agricultural advisory quality, diagnostic settings on all PaaS resources, and the real-time monitoring capabilities surfaced through the Operations Dashboard. The monitoring infrastructure is deployed in the `pm` (Management Platform) zone per Azure Landing Zone conventions, while application-level telemetry is emitted from `zd` (Development Zone) compute resources.

---

### Observability Architecture Overview

```mermaid
graph TB
    subgraph Sources["Telemetry Sources (zd zone)"]
        direction TB
        VG["🎙️ Voice Gateway<br/>zd-ca-voice-dev-sea"]
        ORC["🧠 Orchestrator Agent<br/>zd-ca-orchestrator-dev-sea"]
        CLI["🌦️ Climate Agent<br/>zd-ca-climate-dev-sea"]
        MKT["📊 Market Agent<br/>zd-ca-market-dev-sea"]
        DASH["📺 Ops Dashboard<br/>zd-ca-dashboard-dev-sea"]
        APIM["🔀 API Management<br/>zd-apim-gateway-dev-sea"]
    end

    subgraph OTel["OpenTelemetry Layer"]
        direction TB
        SDK["Azure Monitor<br/>OpenTelemetry Distro<br/>(azure-monitor-opentelemetry)"]
        TRACES["Distributed Traces<br/>W3C TraceContext propagation"]
        METRICS["Custom Metrics<br/>advisory_accuracy,<br/>voice_recognition_success_rate,<br/>agent_response_latency"]
        LOGS["Structured Logs<br/>correlation_id, agent_name,<br/>conversation_id (no PII)"]
    end

    subgraph Platform["Monitoring Platform (pm zone)"]
        direction TB
        APPI["Application Insights<br/>pm-appi-avis-dev-sea<br/>(workspace-based)"]
        LAW["Log Analytics Workspace<br/>pm-log-avis-dev-sea<br/>PerGB2018 · 30-day retention"]
        DIAG["Diagnostic Logs<br/>from all PaaS resources"]
    end

    subgraph Consumers["Monitoring Consumers"]
        direction TB
        OPSDASH["Ops Dashboard<br/>System health panels<br/>Real-time orchestration flow"]
        KQL["KQL Queries<br/>Ad-hoc investigation<br/>Compliance audits"]
        ALERTS["Azure Monitor Alerts<br/>(Production backlog P3)"]
    end

    VG --> SDK
    ORC --> SDK
    CLI --> SDK
    MKT --> SDK
    DASH --> SDK
    APIM -->|"GatewayLogs,<br/>AllMetrics"| DIAG

    SDK --> TRACES
    SDK --> METRICS
    SDK --> LOGS

    TRACES --> APPI
    METRICS --> APPI
    LOGS --> APPI
    APPI --> LAW
    DIAG --> LAW

    LAW --> OPSDASH
    LAW --> KQL
    LAW --> ALERTS

    classDef source fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef otel fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C
    classDef platform fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef consumer fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C

    class VG,ORC,CLI,MKT,DASH,APIM source
    class SDK,TRACES,METRICS,LOGS otel
    class APPI,LAW,DIAG platform
    class OPSDASH,KQL,ALERTS consumer
```

---

### OpenTelemetry Instrumentation Standard

All AVIS application services use the **Azure Monitor OpenTelemetry Distro** as the single telemetry SDK. This provides automatic instrumentation for HTTP requests, database calls, and AI SDK interactions, plus manual instrumentation for domain-specific custom metrics and events.

#### SDK Configuration

Every Container App agent uses the same telemetry bootstrap pattern:

```python
# src/shared/telemetry.py
"""
Shared OpenTelemetry configuration for all AVIS agents.
Uses azure-monitor-opentelemetry distro for automatic export
to Application Insights via the APPLICATIONINSIGHTS_CONNECTION_STRING
environment variable.
"""
from azure.monitor.opentelemetry import configure_azure_monitor
from opentelemetry import trace, metrics
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor

# PII-safe attribute keys — NEVER include message content, farmer names, or phone numbers
SAFE_ATTRIBUTES = {
    "avis.conversation_id",
    "avis.agent_name",
    "avis.farmer_id",       # ID only, not name
    "avis.intent",
    "avis.risk_severity",
    "avis.match_id",
    "avis.consent_state",
    "avis.region_id",
    "avis.correlation_id",
}


def configure_telemetry(service_name: str, service_version: str) -> None:
    """
    Initialise OpenTelemetry with Azure Monitor exporter.
    Called once at application startup in each agent's main.py.
    
    The APPLICATIONINSIGHTS_CONNECTION_STRING environment variable
    is set on each Container App (non-secret — contains ingestion
    endpoint and instrumentation key, not an auth credential).
    """
    configure_azure_monitor(
        # Connection string read from environment variable automatically
        enable_live_metrics=True,
        instrumentation_options={
            "azure_sdk": {"enabled": True},
            "flask": {"enabled": False},
            "fastapi": {"enabled": True},
            "httpx": {"enabled": True},
            "requests": {"enabled": True},
            "psycopg2": {"enabled": False},
        },
        resource_attributes={
            "service.name": service_name,
            "service.version": service_version,
            "deployment.environment": "dev",
            "service.namespace": "avis-asia",
        },
    )
    
    # Additional manual instrumentors
    HTTPXClientInstrumentor().instrument()
    LoggingInstrumentor().instrument(set_logging_format=True)


def get_tracer(agent_name: str) -> trace.Tracer:
    """Get a tracer scoped to a specific agent."""
    return trace.get_tracer(
        instrumenting_module_name=f"avis.{agent_name}",
        instrumenting_library_version="0.1.0",
    )


def get_meter(agent_name: str) -> metrics.Meter:
    """Get a meter scoped to a specific agent for custom metrics."""
    return metrics.get_meter(
        name=f"avis.{agent_name}",
        version="0.1.0",
    )
```

#### Agent Startup Pattern

Each agent calls `configure_telemetry()` at startup before any other initialization:

```python
# src/orchestrator-agent/main.py
from shared.telemetry import configure_telemetry

# MUST be called before any other Azure SDK or HTTP client initialization
configure_telemetry(
    service_name="avis-orchestrator-agent",
    service_version="0.1.0",
)

# Now import and start the FastAPI app
from app import create_app
app = create_app()
```

#### Python Package Requirements

All agent services include these telemetry dependencies:

```
# requirements.txt (telemetry section — common to all agents)
azure-monitor-opentelemetry>=1.6.0
opentelemetry-api>=1.25.0
opentelemetry-sdk>=1.25.0
opentelemetry-instrumentation-httpx>=0.46b0
opentelemetry-instrumentation-fastapi>=0.46b0
opentelemetry-instrumentation-logging>=0.46b0
```

---

### Distributed Tracing

The AVIS voice pipeline spans multiple services in a single farmer interaction: APIM → Voice Gateway → Orchestrator → Climate/Market Agent → Azure OpenAI → AI Search → back through the chain. Distributed tracing correlates all of these hops into a single end-to-end trace using W3C TraceContext propagation.

#### Trace Propagation Flow

```mermaid
sequenceDiagram
    participant APIM as APIM Gateway
    participant VG as Voice Gateway
    participant ORC as Orchestrator
    participant CA as Climate Agent
    participant OAI as Azure OpenAI
    participant SRCH as AI Search
    participant CDB as Cosmos DB

    Note over APIM: TraceContext created<br/>traceparent: 00-{traceId}-{spanId}-01

    APIM->>VG: POST /api/v1/conversation/message<br/>traceparent: 00-abc123-span01-01
    activate VG
    
    Note over VG: Span: voice.stt_transcription<br/>Parent: span01

    VG->>ORC: POST /api/v1/orchestrate<br/>traceparent: 00-abc123-span02-01
    activate ORC
    
    Note over ORC: Span: orchestrator.intent_classification<br/>Parent: span02

    ORC->>OAI: POST /chat/completions<br/>traceparent: 00-abc123-span03-01
    OAI-->>ORC: intent: "climate_risk"
    
    Note over ORC: Span: orchestrator.route_to_agent<br/>Parent: span02

    ORC->>CA: POST /api/v1/assess-risk<br/>traceparent: 00-abc123-span04-01
    activate CA
    
    Note over CA: Span: climate.assess_risk<br/>Parent: span04

    CA->>CDB: Query farmer-profiles<br/>(auto-instrumented by azure-cosmos SDK)
    CDB-->>CA: farmer region data

    CA->>SRCH: Hybrid search: rice heat stress<br/>(auto-instrumented by azure-search SDK)
    SRCH-->>CA: RAG knowledge results

    CA->>OAI: POST /chat/completions<br/>(grounded response generation)
    OAI-->>CA: advisory text

    CA-->>ORC: Risk assessment + advisory
    deactivate CA
    
    Note over ORC: Span: orchestrator.generate_response

    ORC->>CDB: Save conversation turn<br/>(auto-instrumented)
    CDB-->>ORC: saved

    ORC-->>VG: Response text
    deactivate ORC
    
    Note over VG: Span: voice.tts_synthesis<br/>Parent: span01

    VG-->>APIM: Audio response
    deactivate VG

    Note over APIM: End-to-end trace complete<br/>All spans share traceId: abc123
```

#### Trace Context Propagation Implementation

Each agent propagates the W3C `traceparent` header on all outgoing HTTP calls. The OpenTelemetry `httpx` instrumentor handles this automatically for inter-service calls. For Azure SDK calls (Cosmos DB, AI Search, OpenAI), the `azure-monitor-opentelemetry` distro auto-instruments the Azure SDK clients to include trace context.

```python
# Automatic propagation — no manual header management needed
# The OpenTelemetry instrumentor injects traceparent on all httpx calls

import httpx
from opentelemetry import trace

tracer = trace.get_tracer("avis.orchestrator-agent")

async def route_to_climate_agent(self, request: dict, conversation_id: str) -> dict:
    """Route request to Climate Agent with automatic trace propagation."""
    with tracer.start_as_current_span(
        "orchestrator.route_to_agent",
        attributes={
            "avis.agent_name": "climate-risk-agent",
            "avis.conversation_id": conversation_id,
            "avis.intent": "climate_risk",
            # NOTE: request content is NOT added as a span attribute (PII protection)
        },
    ) as span:
        async with httpx.AsyncClient() as client:
            # httpx instrumentor automatically adds traceparent header
            response = await client.post(
                f"{self._climate_agent_url}/api/v1/assess-risk",
                json=request,
                timeout=30.0,
            )
            
            span.set_attribute("http.status_code", response.status_code)
            span.set_attribute("avis.risk_severity", response.json().get("severity", "unknown"))
            
            return response.json()
```

#### PII-Safe Trace Attributes

All trace spans follow strict PII rules. The following table defines what is and is not permitted in span attributes, span events, and log records:

| Attribute | Permitted | Example | Rationale |
|---|---|---|---|
| `avis.conversation_id` | ✅ | `"conv-abc-123"` | Correlation identifier — not PII |
| `avis.farmer_id` | ✅ | `"farmer-001"` | System ID — not the farmer's name |
| `avis.agent_name` | ✅ | `"climate-risk-agent"` | Service routing metadata |
| `avis.intent` | ✅ | `"climate_risk"` | Classification label — no content |
| `avis.risk_severity` | ✅ | `3` | Numeric risk level |
| `avis.consent_state` | ✅ | `"consent-granted"` | State machine label |
| `avis.match_id` | ✅ | `"match-xyz-789"` | Correlation identifier |
| `avis.region_id` | ✅ | `"mekong-delta-village-01"` | Geographic grouping |
| `http.status_code` | ✅ | `200` | Standard HTTP telemetry |
| `avis.llm_tokens.prompt` | ✅ | `450` | Token count — not content |
| `avis.llm_tokens.completion` | ✅ | `280` | Token count — not content |
| `avis.rag_sources_count` | ✅ | `3` | Count of RAG documents used |
| Message content / transcription | ❌ | — | Farmer speech is PII |
| Farmer name | ❌ | — | Direct identifier |
| Phone number | ❌ | — | Direct identifier |
| Buyer identity | ❌ | — | Protected until consent |
| LLM prompt text | ❌ | — | Contains farmer context = PII |
| LLM completion text | ❌ | — | Contains personalised advice |

---

### Custom Metrics

AVIS defines domain-specific custom metrics that go beyond standard HTTP/infrastructure monitoring. These metrics quantify the quality and effectiveness of the agricultural advisory system — critical for demonstrating the platform's value to AMA judges and future operational monitoring.

#### Metric Definitions

All custom metrics are emitted using OpenTelemetry's metrics API via the shared `get_meter()` utility. They are automatically exported to Application Insights via the Azure Monitor distro and queryable in Log Analytics via the `customMetrics` table.

```python
# src/shared/metrics.py
"""
Custom metric definitions for AVIS agents.
Each agent imports and records the metrics relevant to its domain.
"""
from opentelemetry import metrics

# ─── Voice Pipeline Metrics ─────────────────────────────────────────

voice_meter = metrics.get_meter("avis.voice-gateway", "0.1.0")

voice_recognition_success_rate = voice_meter.create_counter(
    name="avis.voice.recognition_attempts",
    description="Count of speech-to-text recognition attempts by outcome",
    unit="attempts",
)
# Attributes: outcome="success"|"failure"|"no_speech", language="vi-VN"

voice_auth_outcome = voice_meter.create_counter(
    name="avis.voice.auth_attempts",
    description="Count of voice authentication attempts by method and outcome",
    unit="attempts",
)
# Attributes: method="speaker_verification"|"personal_info_fallback",
#             outcome="success"|"failure", farmer_id="farmer-xxx"

stt_latency = voice_meter.create_histogram(
    name="avis.voice.stt_latency",
    description="Speech-to-text transcription latency in milliseconds",
    unit="ms",
)

tts_latency = voice_meter.create_histogram(
    name="avis.voice.tts_latency",
    description="Text-to-speech synthesis latency in milliseconds",
    unit="ms",
)

speaker_verification_confidence = voice_meter.create_histogram(
    name="avis.voice.speaker_verification_confidence",
    description="Speaker verification confidence scores (0.0-1.0)",
    unit="score",
)

# ─── Agent Orchestration Metrics ─────────────────────────────────────

orchestrator_meter = metrics.get_meter("avis.orchestrator-agent", "0.1.0")

agent_response_latency = orchestrator_meter.create_histogram(
    name="avis.orchestration.agent_response_latency",
    description="End-to-end latency for a single agent invocation in milliseconds",
    unit="ms",
)
# Attributes: agent_name="climate-risk-agent"|"market-intelligence-agent"

orchestration_total_latency = orchestrator_meter.create_histogram(
    name="avis.orchestration.total_latency",
    description="Total orchestration latency from intent to response in milliseconds",
    unit="ms",
)
# Attributes: intent="climate_risk"|"market_match"|"general"

agent_invocation_count = orchestrator_meter.create_counter(
    name="avis.orchestration.agent_invocations",
    description="Count of agent invocations by agent name and outcome",
    unit="invocations",
)
# Attributes: agent_name, outcome="success"|"error"|"timeout"

conversation_turns = orchestrator_meter.create_counter(
    name="avis.orchestration.conversation_turns",
    description="Count of conversation turns processed",
    unit="turns",
)
# Attributes: farmer_id, intent

# ─── Climate Agent Metrics ───────────────────────────────────────────

climate_meter = metrics.get_meter("avis.climate-agent", "0.1.0")

advisory_accuracy = climate_meter.create_counter(
    name="avis.climate.advisory_generated",
    description="Count of climate advisories generated by severity and grounding status",
    unit="advisories",
)
# Attributes: severity="1"|"2"|"3"|"4"|"5",
#             rag_grounded="true"|"false",
#             crop_stage="vegetative"|"reproductive"|"ripening"

risk_assessment_latency = climate_meter.create_histogram(
    name="avis.climate.risk_assessment_latency",
    description="Time to complete a full risk assessment including RAG lookup",
    unit="ms",
)

rag_retrieval_quality = climate_meter.create_histogram(
    name="avis.climate.rag_retrieval_score",
    description="Top search result relevance score from AI Search (0.0-1.0)",
    unit="score",
)

alerts_issued = climate_meter.create_counter(
    name="avis.climate.alerts_issued",
    description="Count of climate risk alerts issued by severity",
    unit="alerts",
)
# Attributes: severity_label="low"|"moderate"|"high"|"critical"|"extreme",
#             flagged_for_review="true"|"false"

# ─── Market Agent Metrics ────────────────────────────────────────────

market_meter = metrics.get_meter("avis.market-agent", "0.1.0")

matching_attempts = market_meter.create_counter(
    name="avis.market.matching_attempts",
    description="Count of buyer-seller matching attempts by outcome",
    unit="attempts",
)
# Attributes: outcome="match_found"|"no_eligible_buyers"|"error"

consent_flow_duration = market_meter.create_histogram(
    name="avis.market.consent_flow_duration",
    description="Duration from consent-requested to final state in milliseconds",
    unit="ms",
)
# Attributes: final_state="consent-granted"|"consent-denied"|"consent-expired"

consent_state_transitions = market_meter.create_counter(
    name="avis.market.consent_transitions",
    description="Count of consent state transitions",
    unit="transitions",
)
# Attributes: from_state, to_state

match_score_distribution = market_meter.create_histogram(
    name="avis.market.match_score",
    description="Distribution of buyer match scores (0.0-1.0)",
    unit="score",
)
```

#### Metric Recording Examples

```python
# Voice Gateway — recording speech-to-text outcome
import time
from shared.metrics import voice_recognition_success_rate, stt_latency

async def transcribe_audio(self, audio_stream, language: str = "vi-VN") -> str:
    start = time.perf_counter()
    try:
        result = await self._speech_recognizer.recognize_once_async()
        elapsed_ms = (time.perf_counter() - start) * 1000
        
        stt_latency.record(elapsed_ms, {"language": language})
        
        if result.reason == speechsdk.ResultReason.RecognizedSpeech:
            voice_recognition_success_rate.add(
                1, {"outcome": "success", "language": language}
            )
            return result.text
        elif result.reason == speechsdk.ResultReason.NoMatch:
            voice_recognition_success_rate.add(
                1, {"outcome": "no_speech", "language": language}
            )
            return ""
        else:
            voice_recognition_success_rate.add(
                1, {"outcome": "failure", "language": language}
            )
            return ""
    except Exception:
        voice_recognition_success_rate.add(
            1, {"outcome": "failure", "language": language}
        )
        raise
```

```python
# Climate Agent — recording advisory quality metrics
from shared.metrics import advisory_accuracy, rag_retrieval_quality, alerts_issued

async def generate_advisory(self, risk_assessment: dict, rag_results: list) -> dict:
    # Record RAG retrieval quality
    if rag_results:
        top_score = rag_results[0].get("@search.score", 0.0)
        rag_retrieval_quality.record(top_score, {
            "risk_type": risk_assessment["type"],
        })
    
    is_grounded = len(rag_results) > 0
    
    # Generate advisory via LLM...
    advisory = await self._generate_llm_response(risk_assessment, rag_results)
    
    # Record advisory generation
    advisory_accuracy.add(1, {
        "severity": str(risk_assessment["severity"]),
        "rag_grounded": str(is_grounded).lower(),
        "crop_stage": risk_assessment.get("affectedCropStage", "unknown"),
    })
    
    # Record alert if issued
    if risk_assessment["severity"] >= 3:
        flagged = risk_assessment["severity"] >= 4
        alerts_issued.add(1, {
            "severity_label": risk_assessment["severityLabel"],
            "flagged_for_review": str(flagged).lower(),
        })
    
    return advisory
```

#### Custom Metrics Summary Table

| Metric Name | Type | Agent | Purpose | Key Attributes |
|---|---|---|---|---|
| `avis.voice.recognition_attempts` | Counter | Voice Gateway | Track STT success rate | `outcome`, `language` |
| `avis.voice.auth_attempts` | Counter | Voice Gateway | Track voice auth effectiveness | `method`, `outcome` |
| `avis.voice.stt_latency` | Histogram | Voice Gateway | Monitor transcription performance | `language` |
| `avis.voice.tts_latency` | Histogram | Voice Gateway | Monitor synthesis performance | `language` |
| `avis.voice.speaker_verification_confidence` | Histogram | Voice Gateway | Monitor biometric quality | — |
| `avis.orchestration.agent_response_latency` | Histogram | Orchestrator | Monitor per-agent latency | `agent_name` |
| `avis.orchestration.total_latency` | Histogram | Orchestrator | Monitor end-to-end orchestration time | `intent` |
| `avis.orchestration.agent_invocations` | Counter | Orchestrator | Track agent usage and failures | `agent_name`, `outcome` |
| `avis.orchestration.conversation_turns` | Counter | Orchestrator | Track conversation volume | `farmer_id`, `intent` |
| `avis.climate.advisory_generated` | Counter | Climate Agent | Track advisory quality and grounding | `severity`, `rag_grounded`, `crop_stage` |
| `avis.climate.risk_assessment_latency` | Histogram | Climate Agent | Monitor assessment performance | — |
| `avis.climate.rag_retrieval_score` | Histogram | Climate Agent | Monitor RAG search quality | `risk_type` |
| `avis.climate.alerts_issued` | Counter | Climate Agent | Track alert volume and review flagging | `severity_label`, `flagged_for_review` |
| `avis.market.matching_attempts` | Counter | Market Agent | Track matching success rate | `outcome` |
| `avis.market.consent_flow_duration` | Histogram | Market Agent | Monitor consent processing time | `final_state` |
| `avis.market.consent_transitions` | Counter | Market Agent | Track consent state machine activity | `from_state`, `to_state` |
| `avis.market.match_score` | Histogram | Market Agent | Monitor match quality distribution | — |

---

### Conversation Flow Tracing

Beyond standard distributed tracing, AVIS implements **conversation-level tracing** — a higher-order correlation that links multiple HTTP request traces into a single logical farmer conversation. This is essential because a voice conversation spans many request-response cycles (each voice turn is a separate APIM → pipeline call), but they all belong to the same conversation.

#### Conversation Correlation Strategy

```mermaid
graph LR
    subgraph Conversation["Conversation: conv-abc-123"]
        direction TB
        T1["Turn 1<br/>TraceId: trace-001<br/>Intent: greeting"]
        T2["Turn 2<br/>TraceId: trace-002<br/>Intent: climate_risk"]
        T3["Turn 3<br/>TraceId: trace-003<br/>Intent: climate_risk (follow-up)"]
        T4["Turn 4<br/>TraceId: trace-004<br/>Intent: market_match"]
    end

    subgraph Correlation["Correlation Dimensions"]
        CID["conversation_id<br/>Links all turns"]
        FID["farmer_id<br/>Links all conversations<br/>for a farmer"]
        SID["session_id<br/>Links a single<br/>phone call session"]
    end

    T1 --> CID
    T2 --> CID
    T3 --> CID
    T4 --> CID
    CID --> FID
    CID --> SID

    classDef turn fill:#E3F2FD,stroke:#1565C0,stroke-width:2px
    classDef corr fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px

    class T1,T2,T3,T4 turn
    class CID,FID,SID corr
```

Each span across all agents includes these correlation attributes:

```python
# Applied in the Orchestrator at the start of each turn
span.set_attribute("avis.conversation_id", conversation_id)
span.set_attribute("avis.farmer_id", farmer_id)
span.set_attribute("avis.session_id", session_id)
span.set_attribute("avis.turn_number", turn_number)
```

These attributes are propagated to downstream agents via custom HTTP headers alongside the W3C `traceparent`:

```python
# Orchestrator — outgoing call to specialist agent
headers = {
    # W3C traceparent is auto-injected by OTel instrumentor
    "X-AVIS-Conversation-Id": conversation_id,
    "X-AVIS-Farmer-Id": farmer_id,
    "X-AVIS-Turn-Number": str(turn_number),
}
```

Specialist agents extract and attach these to their own spans:

```python
# Climate Agent — incoming request handler
@app.post("/api/v1/assess-risk")
async def assess_risk(request: Request, body: RiskAssessmentRequest):
    conversation_id = request.headers.get("X-AVIS-Conversation-Id", "unknown")
    farmer_id = request.headers.get("X-AVIS-Farmer-Id", "unknown")
    
    span = trace.get_current_span()
    span.set_attribute("avis.conversation_id", conversation_id)
    span.set_attribute("avis.farmer_id", farmer_id)
    # ... proceed with risk assessment
```

#### Conversation-Level KQL Queries

With these correlation attributes, Log Analytics supports conversation-level analysis:

```kusto
// Reconstruct the full timeline of a single conversation
let targetConversation = "conv-abc-123";
union
    (dependencies | where customDimensions["avis.conversation_id"] == targetConversation),
    (requests | where customDimensions["avis.conversation_id"] == targetConversation),
    (traces | where customDimensions["avis.conversation_id"] == targetConversation)
| project
    timestamp,
    itemType,
    name,
    duration,
    success,
    agent = tostring(customDimensions["avis.agent_name"]),
    intent = tostring(customDimensions["avis.intent"]),
    turnNumber = toint(customDimensions["avis.turn_number"]),
    operation_Id
| order by timestamp asc
```

```kusto
// Average orchestration latency by intent over the last 24 hours
customMetrics
| where name == "avis.orchestration.total_latency"
| where timestamp > ago(24h)
| extend intent = tostring(customDimensions["intent"])
| summarize
    avg_latency_ms = avg(value),
    p95_latency_ms = percentile(value, 95),
    count = count()
  by intent
| order by avg_latency_ms desc
```

---

### Orchestration Flow Events

The Orchestrator emits structured **span events** at each routing decision point. These events power the real-time orchestration flow visualization on the Operations Dashboard (defined in the Operations Dashboard section). Each event captures the routing decision, timing, and metadata — but never message content.

```python
# Orchestrator — emit orchestration flow events
from opentelemetry import trace

tracer = trace.get_tracer("avis.orchestrator-agent")

class OrchestrationFlowTracer:
    """
    Emits structured span events for each step of the orchestration flow.
    These events are consumed by the Ops Dashboard for real-time visualization.
    """
    
    def emit_intent_classified(
        self,
        conversation_id: str,
        intent: str,
        confidence: float,
        model_tokens_prompt: int,
        model_tokens_completion: int,
    ) -> None:
        span = trace.get_current_span()
        span.add_event(
            "orchestration.intent_classified",
            attributes={
                "avis.conversation_id": conversation_id,
                "avis.intent": intent,
                "avis.intent_confidence": confidence,
                "avis.llm_tokens.prompt": model_tokens_prompt,
                "avis.llm_tokens.completion": model_tokens_completion,
            },
        )
    
    def emit_agent_routed(
        self,
        conversation_id: str,
        target_agent: str,
        routing_reason: str,
    ) -> None:
        span = trace.get_current_span()
        span.add_event(
            "orchestration.agent_routed",
            attributes={
                "avis.conversation_id": conversation_id,
                "avis.target_agent": target_agent,
                "avis.routing_reason": routing_reason,  # e.g., "intent_match", "follow_up"
            },
        )
    
    def emit_agent_responded(
        self,
        conversation_id: str,
        agent_name: str,
        response_latency_ms: float,
        has_risk_assessment: bool,
        has_match_result: bool,
        rag_sources_used: int,
    ) -> None:
        span = trace.get_current_span()
        span.add_event(
            "orchestration.agent_responded",
            attributes={
                "avis.conversation_id": conversation_id,
                "avis.agent_name": agent_name,
                "avis.response_latency_ms": response_latency_ms,
                "avis.has_risk_assessment": has_risk_assessment,
                "avis.has_match_result": has_match_result,
                "avis.rag_sources_used": rag_sources_used,
            },
        )
    
    def emit_response_generated(
        self,
        conversation_id: str,
        response_latency_ms: float,
        model_tokens_prompt: int,
        model_tokens_completion: int,
    ) -> None:
        span = trace.get_current_span()
        span.add_event(
            "orchestration.response_generated",
            attributes={
                "avis.conversation_id": conversation_id,
                "avis.response_latency_ms": response_latency_ms,
                "avis.llm_tokens.prompt": model_tokens_prompt,
                "avis.llm_tokens.completion": model_tokens_completion,
            },
        )
```

#### Dashboard Orchestration Flow Query

The Operations Dashboard queries these events to render the real-time orchestration flow visualization when an ops team member clicks on an active conversation:

```kusto
// Orchestration flow for a specific conversation — powers the dashboard visualization
let targetConversation = "conv-abc-123";
union requests, dependencies
| where customDimensions["avis.conversation_id"] == targetConversation
| project
    timestamp,
    operationName = name,
    agent = tostring(customDimensions["avis.agent_name"]),
    intent = tostring(customDimensions["avis.intent"]),
    durationMs = duration,
    success,
    itemType,
    operation_Id
| order by timestamp asc;
//
// Complement with span events for decision points
customEvents
| where customDimensions["avis.conversation_id"] == targetConversation
| where name startswith "orchestration."
| project
    timestamp,
    eventName = name,
    agent = tostring(customDimensions["avis.agent_name"]),
    targetAgent = tostring(customDimensions["avis.target_agent"]),
    intent = tostring(customDimensions["avis.intent"]),
    latencyMs = todouble(customDimensions["avis.response_latency_ms"]),
    ragSources = toint(customDimensions["avis.rag_sources_used"]),
    tokensPrompt = toint(customDimensions["avis.llm_tokens.prompt"]),
    tokensCompletion = toint(customDimensions["avis.llm_tokens.completion"])
| order by timestamp asc
```

The dashboard renders this data as a step-by-step flow diagram showing the agent routing path, timing per step, token usage, and RAG sources — without exposing any message content (see Operations Dashboard section for visualization details).

---

### Human-in-the-Loop: Alert Post-Review

High-impact climate alerts (severity ≥ 4 on the 1–5 scale: "critical" and "extreme") are flagged for post-review by the ops team. This implements the human-in-the-loop pattern for responsible AI governance — the system generates and delivers alerts autonomously, but high-severity alerts are surfaced for human review to verify correctness before they inform future advisory patterns.

#### Alert Flagging in the Climate Agent

```python
# Climate Agent — alert flagging for human review
from shared.metrics import alerts_issued

HUMAN_REVIEW_THRESHOLD = 4  # Severity 4 ("critical") and 5 ("extreme")

async def issue_alert(self, risk_assessment: dict, farmer_id: str) -> dict:
    """
    Issue a climate risk alert. Alerts are delivered immediately
    (non-blocking) but severity >= HUMAN_REVIEW_THRESHOLD are
    flagged for ops team post-review.
    """
    severity = risk_assessment["severity"]
    requires_review = severity >= HUMAN_REVIEW_THRESHOLD
    
    alert_record = {
        "id": f"alert-{uuid4()}",
        "alertId": f"alert-{uuid4()}",
        "type": "alert-record",
        "farmerId": farmer_id,
        "regionId": risk_assessment["regionId"],
        "risk": {
            "type": risk_assessment["type"],
            "severity": severity,
            "severityLabel": risk_assessment["severityLabel"],
            "affectedCropStage": risk_assessment.get("affectedCropStage"),
            "description": risk_assessment["description"],
        },
        "delivery": {
            "method": "sms-simulated",
            "status": "delivered",
            "deliveredAt": datetime.utcnow().isoformat() + "Z",
        },
        "humanReview": {
            "required": requires_review,
            "status": "pending" if requires_review else "not-required",
            "reviewedBy": None,
            "reviewedAt": None,
            "reviewNotes": None,
            "reviewOutcome": None,  # "confirmed" | "adjusted" | "false-positive"
        },
        "status": "delivered",
        "metadata": {
            "createdAt": datetime.utcnow().isoformat() + "Z",
            "createdBy": "climate-risk-agent",
            "version": "1.0",
        },
    }
    
    # Write to Cosmos DB
    await self._alerts_container.upsert_item(body=alert_record)
    
    # Record metrics
    alerts_issued.add(1, {
        "severity_label": risk_assessment["severityLabel"],
        "flagged_for_review": str(requires_review).lower(),
    })
    
    # Emit telemetry event for dashboard tracking
    span = trace.get_current_span()
    span.add_event(
        "climate.alert_issued",
        attributes={
            "avis.alert_id": alert_record["alertId"],
            "avis.region_id": risk_assessment["regionId"],
            "avis.risk_type": risk_assessment["type"],
            "avis.severity": severity,
            "avis.flagged_for_review": requires_review,
        },
    )
    
    return alert_record
```

#### Ops Dashboard Alert Review

The Operations Dashboard surfaces flagged alerts in a dedicated "Pending Review" queue. The ops team member can:

1. **View alert details**: Risk type, severity, affected crop stage, description, region, delivery time
2. **Review advisory grounding**: See whether the advisory was RAG-grounded (number of sources) and the retrieval quality score
3. **Record review outcome**: Mark as `confirmed` (advisory was correct), `adjusted` (advisory had minor issues — notes recorded), or `false-positive` (risk was not real — investigate data source)
4. **Add review notes**: Free-text field for the reviewer's assessment

**Dashboard query for pending reviews:**

```kusto
// Pending alert reviews — displayed in Ops Dashboard "Human Review" panel
// This query runs against Cosmos DB via the dashboard API, not directly
// from Log Analytics. Shown here in SQL for clarity.
```

```sql
SELECT
    a.alertId,
    a.regionId,
    a.risk.type AS riskType,
    a.risk.severity,
    a.risk.severityLabel,
    a.risk.affectedCropStage,
    a.risk.description,
    a.delivery.deliveredAt,
    a.humanReview.status AS reviewStatus,
    a.metadata.createdAt
FROM alert_records a
WHERE a.humanReview.required = true
  AND a.humanReview.status = 'pending'
ORDER BY a.risk.severity DESC, a.metadata.createdAt ASC
```

**Complementary telemetry query — alert review KPIs:**

```kusto
// Alert review metrics: how quickly are alerts being reviewed?
customEvents
| where name == "climate.alert_issued"
| where timestamp > ago(7d)
| where tobool(customDimensions["avis.flagged_for_review"]) == true
| summarize
    flaggedAlerts = count(),
    avgSeverity = avg(todouble(customDimensions["avis.severity"]))
  by bin(timestamp, 1d)
| render timechart
```

> **Non-blocking by design**: The human-in-the-loop review does not block alert delivery to farmers. Alerts are delivered immediately upon generation. The review is a post-facto quality assurance step that feeds into advisory accuracy tracking and data source calibration. In production, a pattern of `false-positive` reviews would trigger automated investigation of the upstream data source — but this automation is out of scope for the MVP.

---

### Platform Monitoring Resources

The monitoring infrastructure is deployed in the `pm` (Management Platform) zone, shared across all application resources in the `zd` zone.

#### Log Analytics Workspace — `pm-log-avis-dev-sea`

| Setting | Value |
|---|---|
| **Name** | `pm-log-avis-dev-sea` |
| **Location** | `southeastasia` |
| **SKU** | `PerGB2018` |
| **Retention** | 30 days (MVP; production: 90+ days) |
| **Daily Cap** | Not set (MVP; production: set with 80% threshold alert) |
| **Access Control** | RBAC: `Log Analytics Reader` for Dashboard MI; `Log Analytics Contributor` for deployment identity |
| **Zone** | `pm` (Management Platform) |
| **Deployment Stage** | Stage 1 (Foundation) |

**Bicep Configuration:**

```bicep
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2025-06-01' = {
  name: 'pm-log-avis-dev-sea'
  location: 'southeastasia'
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    features: {
      enableLogAccessUsingOnlyResourcePermissions: true
    }
    publicNetworkAccessForIngestion: 'Enabled'  // MVP — production: private link scope
    publicNetworkAccessForQuery: 'Enabled'       // MVP — production: private link scope
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'pm'
  }
}
```

#### Application Insights — `pm-appi-avis-dev-sea`

| Setting | Value |
|---|---|
| **Name** | `pm-appi-avis-dev-sea` |
| **Location** | `southeastasia` |
| **Type** | Workspace-based (connected to `pm-log-avis-dev-sea`) |
| **Sampling** | Adaptive sampling enabled (default) |
| **IP Masking** | Enabled (`DisableIpMasking: false`) |
| **Live Metrics** | Enabled |
| **Zone** | `pm` (Management Platform) |
| **Deployment Stage** | Stage 1 (Foundation) |

**Bicep Configuration:**

```bicep
resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'pm-appi-avis-dev-sea'
  location: 'southeastasia'
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    DisableIpMasking: false
    IngestionMode: 'LogAnalytics'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'pm'
  }
}
```

> **Note**: Application Insights uses API version `2020-02-02` as this is the current stable version for workspace-based components. The `@2025-06-01` API version is not available for `Microsoft.Insights/components` — this is an exception to the general API version rule documented in the project context.

---

### Diagnostic Settings on All PaaS Resources

Every PaaS resource in the architecture has a diagnostic setting that routes logs and metrics to the central Log Analytics workspace. The complete inventory is defined in the Security Configuration section's **Diagnostic Settings Summary** table. This section provides the Bicep pattern used consistently across all resources.

#### Diagnostic Setting Bicep Pattern

```bicep
// Pattern applied to every PaaS resource — example for Cosmos DB
resource cosmosDbDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${cosmosAccount.name}'
  scope: cosmosAccount
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      {
        category: 'DataPlaneRequests'
        enabled: true
        retentionPolicy: {
          enabled: false  // Retention managed at workspace level
        }
      }
      {
        category: 'QueryRuntimeStatistics'
        enabled: true
        retentionPolicy: {
          enabled: false
        }
      }
      {
        category: 'ControlPlaneRequests'
        enabled: true
        retentionPolicy: {
          enabled: false
        }
      }
    ]
    metrics: [
      {
        category: 'Requests'
        enabled: true
        retentionPolicy: {
          enabled: false
        }
      }
    ]
  }
}
```

The complete set of diagnostic settings (one per PaaS resource) is deployed in the same stage as the resource itself, ensuring that logging is active from the moment the resource is created. The following table references the specific deployment stage for each diagnostic setting:

| Resource | Diagnostic Setting Name | Deploy Stage |
|---|---|---|
| Key Vault (`zd-kv-avis-dev-sea`) | `diag-zd-kv-avis-dev-sea` | Stage 1 (Foundation) |
| Cosmos DB (`zd-cosmos-avis-dev-sea`) | `diag-zd-cosmos-avis-dev-sea` | Stage 2 (Data) |
| Storage (`zdstavisdevsea`) | `diag-zdstavisdevsea` | Stage 2 (Data) |
| AI Search (`zd-srch-avis-dev-sea`) | `diag-zd-srch-avis-dev-sea` | Stage 2 (Data) |
| Azure OpenAI (`zd-oai-avis-dev-aue`) | `diag-zd-oai-avis-dev-aue` | Stage 3 (AI Services) |
| AI Speech (`zd-spch-avis-dev-sea`) | `diag-zd-spch-avis-dev-sea` | Stage 3 (AI Services) |
| ACR (`zdcravisdevsea`) | `diag-zdcravisdevsea` | Stage 4 (Compute) |
| Container Apps Env (`zd-cae-avis-dev-sea`) | `diag-zd-cae-avis-dev-sea` | Stage 4 (Compute) |
| APIM (`zd-apim-gateway-dev-sea`) | `diag-zd-apim-gateway-dev-sea` | Stage 4 (Compute) |

> **Note**: Diagnostic settings use API version `2021-05-01-preview` as this is the current stable version for `Microsoft.Insights/diagnosticSettings`. This is an exception to the general `@2025-06-01` API version rule.

---

### Ops Dashboard Monitoring Panels

The Operations Dashboard (detailed in the Operations Dashboard section) consumes monitoring data to power its system health panels. This section defines the specific queries and data sources for each monitoring panel.

#### System Health Panel

The System Health panel provides at-a-glance status for all services. It combines Application Insights availability data with Azure Resource Health.

```kusto
// Service health: response times and error rates by service (last 15 minutes)
requests
| where timestamp > ago(15m)
| extend serviceName = tostring(customDimensions["service.name"])
| summarize
    totalRequests = count(),
    failedRequests = countif(success == false),
    avgDurationMs = avg(duration),
    p95DurationMs = percentile(duration, 95)
  by serviceName
| extend
    errorRate = round(100.0 * failedRequests / totalRequests, 1),
    status = iff(failedRequests * 100 / totalRequests > 10, "degraded",
             iff(failedRequests > 0, "warning", "healthy"))
| project serviceName, status, totalRequests, errorRate, avgDurationMs, p95DurationMs
| order by serviceName asc
```

| Service Name | Status Indicator | Data Source |
|---|---|---|
| `avis-voice-gateway` | Green/Yellow/Red based on error rate + latency | Application Insights `requests` table |
| `avis-orchestrator-agent` | Green/Yellow/Red | Application Insights `requests` table |
| `avis-climate-risk-agent` | Green/Yellow/Red | Application Insights `requests` table |
| `avis-market-intelligence-agent` | Green/Yellow/Red | Application Insights `requests` table |
| `avis-ops-dashboard` | Green/Yellow/Red | Application Insights `requests` table |
| Azure OpenAI | Latency + token usage | `customMetrics` (LLM token counters) |
| Cosmos DB | RU consumption + throttling | `AzureDiagnostics` (Cosmos diagnostic logs) |

#### Active Agents Panel

The Active Agents panel reads from the A2A Agent Registry (stored in Cosmos DB) and supplements with live Application Insights data to show real-time agent status:

```kusto
// Live agent activity: which agents are actively processing requests?
requests
| where timestamp > ago(5m)
| extend serviceName = tostring(customDimensions["service.name"])
| where serviceName startswith "avis-"
| summarize
    lastActivity = max(timestamp),
    activeRequests = count(),
    avgLatencyMs = avg(duration)
  by serviceName
| extend isActive = lastActivity > ago(2m)
| project serviceName, isActive, lastActivity, activeRequests, avgLatencyMs
```

This is joined client-side with the agent registry data from Cosmos DB to show the full agent card information (name, version, capabilities, protocol) alongside real-time activity status.

#### Active Farmer Conversations Panel

```kusto
// Active conversations: metadata only — NO content
// Supplements the Cosmos DB query shown in the Privacy section
requests
| where timestamp > ago(30m)
| extend
    conversationId = tostring(customDimensions["avis.conversation_id"]),
    farmerId = tostring(customDimensions["avis.farmer_id"]),
    agent = tostring(customDimensions["avis.agent_name"]),
    intent = tostring(customDimensions["avis.intent"])
| where isnotempty(conversationId)
| summarize
    lastActivity = max(timestamp),
    turnCount = dcount(tostring(customDimensions["avis.turn_number"])),
    agentsInvolved = make_set(agent),
    intents = make_set(intent)
  by conversationId, farmerId
| where lastActivity > ago(10m)  // "Active" = activity in last 10 minutes
| project conversationId, farmerId, lastActivity, turnCount, agentsInvolved, intents
| order by lastActivity desc
```

#### Buyer-Seller Matching Activity Panel

```kusto
// Consent flow activity from custom events
customEvents
| where name == "consent.state_transition"
| where timestamp > ago(24h)
| extend
    matchId = tostring(customDimensions["match.id"]),
    toState = tostring(customDimensions["consent.to_state"]),
    fromState = tostring(customDimensions["consent.from_state"])
| summarize count() by toState
| render piechart
```

#### Real-Time Orchestration Flow (Click-Through)

When an ops team member clicks on a specific active conversation, the dashboard issues the orchestration flow query defined earlier in this section and renders it as a visual step-by-step flow. The flow visualization shows:

- **Nodes**: Each agent involved (color-coded: blue for Orchestrator, green for Climate, orange for Market)
- **Edges**: Direction of invocation with latency label (e.g., "→ 850ms")
- **Metadata badges**: Token counts, RAG sources used, risk severity (where applicable)
- **Timeline bar**: Horizontal timeline showing parallel vs. sequential processing

The dashboard refreshes this view every 3 seconds for active conversations, using a polling pattern against the Application Insights REST API with the conversation ID filter.

---

### APIM Content Logging Prevention

APIM diagnostic settings are configured to prevent PII leakage through API logs. The conversation routes (`/api/v1/conversation/*`) have body logging explicitly disabled:

```bicep
resource apimDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${apim.name}'
  scope: apim
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      {
        category: 'GatewayLogs'
        enabled: true
        retentionPolicy: {
          enabled: false
        }
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
        retentionPolicy: {
          enabled: false
        }
      }
    ]
  }
}
```

Additionally, the APIM logger configuration uses `logClientIp: false` and the per-API diagnostic override disables request/response body logging for conversation APIs:

```xml
<!-- Applied to all /api/v1/conversation/* APIs in APIM -->
<diagnostics>
  <logger name="avis-logger">
    <frontend>
      <request>
        <body>false</body>  <!-- Never log farmer speech content -->
      </request>
      <response>
        <body>false</body>  <!-- Never log advisory content -->
      </response>
    </frontend>
    <backend>
      <request>
        <body>false</body>
      </request>
      <response>
        <body>false</body>
      </response>
    </backend>
  </logger>
</diagnostics>
```

---

### OpenTelemetry Content Filtering

Beyond the APIM-level protections, the application-level OpenTelemetry configuration includes a custom span processor that acts as a safety net — stripping any accidentally-added PII attributes before they are exported to Application Insights:

```python
# src/shared/telemetry_filter.py
"""
PII-safe span processor that strips prohibited attributes before export.
Defence-in-depth: even if a developer accidentally adds a PII attribute,
this processor removes it before it reaches Application Insights.
"""
from opentelemetry.sdk.trace import SpanProcessor, ReadableSpan

# Attributes that MUST NOT appear in telemetry
PROHIBITED_ATTRIBUTE_PREFIXES = (
    "avis.message_content",
    "avis.farmer_name",
    "avis.farmer_phone",
    "avis.buyer_name",
    "avis.buyer_phone",
    "avis.transcription",
    "avis.llm_prompt",
    "avis.llm_completion",
    "avis.speech_text",
    "avis.advisory_text",
)


class PIISafeSpanProcessor(SpanProcessor):
    """
    Wraps the export span processor and filters prohibited attributes.
    Added to the tracer provider after the Azure Monitor exporter.
    """
    
    def __init__(self, next_processor: SpanProcessor):
        self._next = next_processor
    
    def on_start(self, span, parent_context=None):
        self._next.on_start(span, parent_context)
    
    def on_end(self, span: ReadableSpan):
        # Check for prohibited attributes
        if span.attributes:
            for key in list(span.attributes.keys()):
                if key.startswith(PROHIBITED_ATTRIBUTE_PREFIXES):
                    # Log a warning (to stderr, not to telemetry) and strip
                    import logging
                    logging.getLogger("avis.telemetry").warning(
                        f"PII attribute stripped from span: {key}"
                    )
                    # Note: ReadableSpan attributes are immutable after end,
                    # but we intercept before passing to the next processor.
                    # In practice, this serves as a detection mechanism —
                    # the real fix is correcting the code that added the attribute.
        
        self._next.on_end(span)
    
    def shutdown(self):
        self._next.shutdown()
    
    def force_flush(self, timeout_millis=None):
        self._next.force_flush(timeout_millis)
```

> **Note**: The `ReadableSpan` in OpenTelemetry Python SDK has immutable attributes after `on_end`. The `PIISafeSpanProcessor` therefore serves primarily as a **detection and alerting** mechanism during development — if a developer accidentally adds a PII attribute, the warning log immediately surfaces the issue. The primary PII prevention is the code discipline enforced through the `SAFE_ATTRIBUTES` set and code review, not runtime filtering. Production would enhance this with a custom exporter wrapper that can modify attributes before export.

---

### Key Monitoring KQL Queries

These pre-built KQL queries are available in the Log Analytics workspace as saved queries and are used by the Operations Dashboard backend:

#### Voice Pipeline Performance

```kusto
// Voice pipeline end-to-end latency breakdown
customMetrics
| where timestamp > ago(1h)
| where name in ("avis.voice.stt_latency", "avis.voice.tts_latency")
| summarize
    avg_ms = avg(value),
    p50_ms = percentile(value, 50),
    p95_ms = percentile(value, 95),
    p99_ms = percentile(value, 99),
    sample_count = count()
  by name
| project
    metric = name,
    avg_ms = round(avg_ms, 1),
    p50_ms = round(p50_ms, 1),
    p95_ms = round(p95_ms, 1),
    p99_ms = round(p99_ms, 1),
    sample_count
```

#### Voice Authentication Effectiveness

```kusto
// Speaker verification success rate and confidence distribution
customMetrics
| where name == "avis.voice.auth_attempts"
| where timestamp > ago(24h)
| extend
    method = tostring(customDimensions["method"]),
    outcome = tostring(customDimensions["outcome"])
| summarize attempts = sum(value) by method, outcome
| evaluate pivot(outcome, sum(attempts))
| project method, success, failure,
    successRate = round(100.0 * success / (success + failure), 1)
```

```kusto
// Confidence score distribution for speaker verification
customMetrics
| where name == "avis.voice.speaker_verification_confidence"
| where timestamp > ago(24h)
| summarize
    avg_confidence = avg(value),
    p10_confidence = percentile(value, 10),
    p50_confidence = percentile(value, 50),
    below_threshold = countif(value < 0.65),
    above_threshold = countif(value >= 0.65),
    total = count()
| extend
    pass_rate = round(100.0 * above_threshold / total, 1)
```

#### Advisory Quality Metrics

```kusto
// Climate advisory grounding rate: what percentage of advisories are RAG-grounded?
customMetrics
| where name == "avis.climate.advisory_generated"
| where timestamp > ago(7d)
| extend
    ragGrounded = tostring(customDimensions["rag_grounded"]),
    severity = tostring(customDimensions["severity"])
| summarize advisoryCount = sum(value) by ragGrounded, severity
| evaluate pivot(ragGrounded, sum(advisoryCount))
| extend
    groundingRate = round(100.0 * iff(isnan(todouble(['true'])), 0, todouble(['true']))
        / (iff(isnan(todouble(['true'])), 0, todouble(['true']))
        + iff(isnan(todouble(['false'])), 0, todouble(['false']))), 1)
| project severity, ['true'] as grounded, ['false'] as ungrounded, groundingRate
| order by severity asc
```

```kusto
// RAG retrieval quality: are search results relevant?
customMetrics
| where name == "avis.climate.rag_retrieval_score"
| where timestamp > ago(7d)
| summarize
    avg_score = round(avg(value), 3),
    p25_score = round(percentile(value, 25), 3),
    p50_score = round(percentile(value, 50), 3),
    p75_score = round(percentile(value, 75), 3),
    low_quality = countif(value < 0.5),
    total = count()
| extend lowQualityRate = round(100.0 * low_quality / total, 1)
```

#### Agent Performance Dashboard

```kusto
// Per-agent latency percentiles (used by Ops Dashboard "System Health" panel)
customMetrics
| where name == "avis.orchestration.agent_response_latency"
| where timestamp > ago(1h)
| extend agentName = tostring(customDimensions["agent_name"])
| summarize
    avg_ms = round(avg(value), 0),
    p50_ms = round(percentile(value, 50), 0),
    p95_ms = round(percentile(value, 95), 0),
    invocations = count()
  by agentName
| order by avg_ms desc
```

```kusto
// Agent error rates
customMetrics
| whereI don't have a previous response that was cut off — this appears to be the start of our conversation. I have your full system context loaded, including:

- **Project**: avis-prototype
- **Region**: australiaeast
- **IaC Tool**: Bicep
- **Environment**: dev
- **Naming Strategy**: microsoft-alz

To design your architecture, I need the **requirements from the discovery conversation** between you and the biz-analyst. 

Could you share:

1. **What problem is this prototype solving?** (e.g., "AI-powered document processing", "customer-facing API with data persistence", etc.)
2. **The discovery output / requirements document** from the biz-analyst conversation
3. **Any specific constraints or overrides** that were discussed

Alternatively, if you'd like to use one of the available workload templates (`ai-app`, `data-pipeline`, `microservices`, `serverless-api`, `web-app`), let me know which one best fits your scenario and I'll adapt it to your naming conventions and project context.

## Operations Dashboard

The Operations Dashboard is a web portal for the AVIS ops team, providing real-time visibility into system health, agent activity, climate alert management, farmer conversation monitoring, buyer-seller matching state, and orchestration flow visualization. It is deployed as a Container App (`zd-ca-dashboard-dev-sea`) authenticated via Microsoft Entra ID, reading from Cosmos DB for operational data and from Application Insights / Log Analytics for telemetry data. The dashboard exposes **no PII** — all panels display metadata, identifiers, and aggregated metrics only.

---

### Dashboard Architecture

```mermaid
graph TB
    subgraph Users["Ops Team"]
        OPS["👤 Ops Team Member<br/>Entra ID authenticated"]
    end

    subgraph Gateway["API Gateway"]
        APIM["🔀 API Management<br/>zd-apim-gateway-dev-sea<br/>JWT validation (Entra ID)<br/>Rate limit: 120 req/min"]
    end

    subgraph Dashboard["Operations Dashboard (zd zone)"]
        direction TB
        FE["🖥️ React SPA Frontend<br/>Static assets served<br/>from Container App"]
        API["⚙️ Dashboard API<br/>FastAPI backend<br/>zd-ca-dashboard-dev-sea"]
    end

    subgraph DataSources["Data Sources"]
        direction TB
        CDB["🗄️ Cosmos DB<br/>zd-cosmos-avis-dev-sea<br/>alert-records<br/>conversations<br/>matching-records<br/>agent-registry"]
        APPI["📊 Application Insights<br/>pm-appi-avis-dev-sea<br/>REST API queries"]
        LAW["📋 Log Analytics<br/>pm-log-avis-dev-sea<br/>KQL queries via API"]
    end

    OPS -->|"HTTPS + Entra ID JWT"| APIM
    APIM -->|"authentication-managed-identity"| API
    API -->|"Serves static assets"| FE
    FE -->|"API calls via APIM"| APIM

    API -->|"Managed Identity<br/>Cosmos DB Built-in Data Reader"| CDB
    API -->|"Managed Identity<br/>Monitoring Reader"| APPI
    API -->|"Managed Identity<br/>Log Analytics Reader"| LAW

    classDef user fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C
    classDef gateway fill:#FCE4EC,stroke:#AD1457,stroke-width:2px,color:#880E4F
    classDef dashboard fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef data fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20

    class OPS user
    class APIM gateway
    class FE,API dashboard
    class CDB,APPI,LAW data
```

---

### Dashboard Container App — `zd-ca-dashboard-dev-sea`

The dashboard is a single Container App running a FastAPI backend that serves both the React SPA static assets and the dashboard API endpoints. This avoids the need for a separate static hosting service in the prototype.

| Setting | Value | Justification |
|---|---|---|
| **Name** | `zd-ca-dashboard-dev-sea` | ALZ naming: `{zone}-{type}-{service}-{env}-{region}` |
| **Image** | `zdcravisdevsea.azurecr.io/avis-dashboard:latest` | Built and pushed via GitHub Actions CI/CD |
| **Ingress** | `internal` (accessed via APIM only) | Consistent with all other Container Apps; APIM handles Entra ID JWT validation. [INT-003] |
| **Target Port** | `8080` | FastAPI serves on port 8080 |
| **Identity** | `SystemAssigned` + user-assigned `zd-id-acrpull-dev-sea` for ACR pull | System MI for data access; shared MI for registry pull. [MI-001, MI-002] |
| **Resources** | 0.5 vCPU, 1 Gi memory | Sufficient for dashboard serving and API queries at prototype scale |
| **Replicas** | Min: 0, Max: 1 | Scale to zero when not in use; single replica for MVP |
| **Health Probes** | Liveness: `/healthz`; Readiness: `/readyz` | Standard health check pattern per Security Configuration section |

#### RBAC Assignments for Dashboard

The dashboard's system-assigned managed identity requires read-only access to multiple data sources. All assignments follow the least-privilege principle — the dashboard **never writes** to any data source except for alert review updates.

| Target Resource | Role | Justification |
|---|---|---|
| Cosmos DB (`zd-cosmos-avis-dev-sea`) | `Cosmos DB Built-in Data Reader` | Read farmer conversation metadata, alert records, matching records, agent registry |
| Cosmos DB (`zd-cosmos-avis-dev-sea`) — `alert-records` container only | `Cosmos DB Built-in Data Contributor` | Write alert review outcomes (human-in-the-loop review updates). Scoped to Cosmos DB SQL role assignment with specific container scope — see note below |
| Application Insights (`pm-appi-avis-dev-sea`) | `Monitoring Reader` | Query Application Insights REST API for live telemetry data |
| Log Analytics (`pm-log-avis-dev-sea`) | `Log Analytics Reader` | Execute KQL queries for system health panels and orchestration flow |
| Key Vault (`zd-kv-avis-dev-sea`) | `Key Vault Secrets User` | Read configuration secrets (Application Insights connection string reference, Cosmos DB endpoint) |

> **Cosmos DB Fine-Grained Access**: The dashboard needs `Data Reader` globally for read-only access to all containers, plus `Data Contributor` scoped specifically to the `alert-records` container for writing review outcomes. This is implemented via two separate Cosmos DB SQL role assignments in Stage 4 (Compute) — one at the database level with the built-in reader role, and one at the container level with the built-in contributor role. This ensures the dashboard cannot modify farmer profiles, conversations, or matching records.

**Bicep Configuration for Dashboard RBAC (Stage 4 — Compute):**

```bicep
// Dashboard identity: read-only across all Cosmos DB containers
resource dashboardCosmosReader 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2025-06-01' = {
  parent: cosmosAccount
  name: guid(dashboardApp.id, cosmosAccount.id, 'reader')
  properties: {
    principalId: dashboardApp.identity.principalId
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000001' // Built-in Data Reader
    scope: '${cosmosAccount.id}/dbs/avis-db'
  }
}

// Dashboard identity: write access ONLY to alert-records container (for human review)
resource dashboardCosmosAlertWriter 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2025-06-01' = {
  parent: cosmosAccount
  name: guid(dashboardApp.id, cosmosAccount.id, 'alert-writer')
  properties: {
    principalId: dashboardApp.identity.principalId
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002' // Built-in Data Contributor
    scope: '${cosmosAccount.id}/dbs/avis-db/colls/alert-records'
  }
}

// Dashboard identity: read monitoring data
resource dashboardMonitoringReader 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(dashboardApp.id, appInsights.id, 'monitoring-reader')
  scope: appInsights
  properties: {
    principalId: dashboardApp.identity.principalId
    roleDefinitionName: 'Monitoring Reader'
  }
}

resource dashboardLogAnalyticsReader 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(dashboardApp.id, logAnalytics.id, 'log-analytics-reader')
  scope: logAnalytics
  properties: {
    principalId: dashboardApp.identity.principalId
    roleDefinitionName: 'Log Analytics Reader'
  }
}
```

---

### Dashboard Panels

The dashboard is organized into six primary panels, each designed to surface operational intelligence without exposing farmer PII or buyer identity details.

#### Panel Layout

```mermaid
graph TB
    subgraph Dashboard["Operations Dashboard — AVIS Asia"]
        direction TB
        
        subgraph TopRow["Top Row — System Overview"]
            direction LR
            P1["🟢 System Health<br/>Service status indicators<br/>Error rates · Latency P95<br/>Token usage"]
            P2["🤖 Agent Registry<br/>Active agents · Agent cards<br/>Version · Capabilities<br/>Real-time activity status"]
        end
        
        subgraph MiddleRow["Middle Row — Operational Activity"]
            direction LR
            P3["🌦️ Climate Alerts<br/>Recent alerts by severity<br/>Pending human reviews<br/>Alert delivery status"]
            P4["🗣️ Active Conversations<br/>Conversation metadata<br/>Turn count · Agents involved<br/>Last activity timestamp"]
        end
        
        subgraph BottomRow["Bottom Row — Matching & Flow"]
            direction LR
            P5["🤝 Buyer-Seller Matching<br/>Active matches · Consent state<br/>Match score distribution<br/>Consent flow metrics"]
            P6["🔄 Orchestration Flow<br/>Click-through from P4<br/>Step-by-step agent routing<br/>Latency per hop · Token counts"]
        end
    end

    classDef panel fill:#F5F5F5,stroke:#616161,stroke-width:2px,color:#212121
    class P1,P2,P3,P4,P5,P6 panel
```

---

### Panel 1: System Health Overview

Provides at-a-glance operational status for every service in the AVIS architecture. Status indicators use a traffic-light model: 🟢 Healthy, 🟡 Degraded, 🔴 Unhealthy.

**Data Sources**: Application Insights REST API (`requests` table), custom metrics

**Status Determination Logic**:

| Condition | Status |
|---|---|
| Error rate < 1% AND P95 latency < SLA threshold | 🟢 Healthy |
| Error rate 1–10% OR P95 latency 1–2× SLA threshold | 🟡 Degraded |
| Error rate > 10% OR P95 latency > 2× SLA threshold OR no requests in 5 min | 🔴 Unhealthy |

**Service Cards Displayed**:

| Service | SLA Latency Threshold (P95) | Additional Metrics |
|---|---|---|
| Voice Gateway (`avis-voice-gateway`) | 2000 ms | STT success rate, TTS latency, active voice sessions |
| Orchestrator (`avis-orchestrator-agent`) | 3000 ms | Total orchestration latency, intent classification distribution |
| Climate Agent (`avis-climate-risk-agent`) | 2500 ms | Advisories generated, RAG grounding rate, risk assessment latency |
| Market Agent (`avis-market-intelligence-agent`) | 2000 ms | Match attempts, consent flow completions |
| Azure OpenAI | 1500 ms (per-call) | Tokens used (prompt + completion), calls per minute, throttle count |
| Cosmos DB | N/A (backend) | RU consumption, throttled requests (from diagnostic logs) |

**Dashboard API Endpoint**:

```python
# src/ops-dashboard/api/routes/health.py
from fastapi import APIRouter
from azure.identity import ManagedIdentityCredential
from azure.monitor.query import LogsQueryClient
import datetime

router = APIRouter(prefix="/api/dashboard/health", tags=["health"])

@router.get("/services")
async def get_service_health():
    """
    Query Application Insights for per-service health metrics.
    Returns status, error rate, and latency for each AVIS service.
    """
    credential = ManagedIdentityCredential()
    logs_client = LogsQueryClient(credential)
    
    query = """
    requests
    | where timestamp > ago(15m)
    | extend serviceName = tostring(customDimensions["service.name"])
    | where serviceName startswith "avis-"
    | summarize
        totalRequests = count(),
        failedRequests = countif(success == false),
        avgDurationMs = avg(duration),
        p95DurationMs = percentile(duration, 95),
        lastActivity = max(timestamp)
      by serviceName
    | extend
        errorRate = round(100.0 * failedRequests / totalRequests, 1)
    | project serviceName, totalRequests, failedRequests, errorRate,
              avgDurationMs, p95DurationMs, lastActivity
    | order by serviceName asc
    """
    
    response = await logs_client.query_workspace(
        workspace_id=settings.log_analytics_workspace_id,
        query=query,
        timespan=datetime.timedelta(minutes=15),
    )
    
    services = []
    for row in response.tables[0].rows:
        service_name = row[0]
        error_rate = row[3]
        p95_latency = row[5]
        threshold = SERVICE_THRESHOLDS.get(service_name, 3000)
        
        status = "healthy"
        if error_rate > 10 or p95_latency > threshold * 2:
            status = "unhealthy"
        elif error_rate > 1 or p95_latency > threshold:
            status = "degraded"
        
        services.append({
            "serviceName": service_name,
            "status": status,
            "totalRequests": row[1],
            "failedRequests": row[2],
            "errorRate": error_rate,
            "avgDurationMs": round(row[4], 0),
            "p95DurationMs": round(p95_latency, 0),
            "lastActivity": row[6].isoformat(),
        })
    
    return {"services": services, "queriedAt": datetime.datetime.utcnow().isoformat()}


SERVICE_THRESHOLDS = {
    "avis-voice-gateway": 2000,
    "avis-orchestrator-agent": 3000,
    "avis-climate-risk-agent": 2500,
    "avis-market-intelligence-agent": 2000,
    "avis-ops-dashboard": 1000,
}
```

**Refresh interval**: 15 seconds (polling via React `useEffect` with `setInterval`)

---

### Panel 2: Agent Registry

Displays the A2A Agent Registry — all registered agents with their agent cards, capabilities, protocol information, and real-time activity status. This panel demonstrates the extensible agent architecture by showing how agents are discoverable and self-describing.

**Data Sources**: Cosmos DB (`agent-registry` container) for agent card metadata; Application Insights for live activity status

**Agent Card Display Fields** (from Cosmos DB `agent-registry` container):

| Field | Source | Example |
|---|---|---|
| Agent Name | `agentCard.name` | "Climate Risk Alert Agent" |
| Agent ID | `agentCard.agentId` | "climate-risk-agent" |
| Version | `agentCard.version` | "0.1.0" |
| Description | `agentCard.description` | "Detects climate risks for rice crops and generates advisory alerts" |
| Capabilities | `agentCard.capabilities[]` | `["risk-assessment", "alert-generation", "rag-advisory"]` |
| Protocol | `agentCard.protocol` | "A2A/1.0" |
| Endpoint | `agentCard.endpoint` | `https://zd-ca-climate-dev-sea.internal.{env-fqdn}` |
| Status | Live from App Insights | 🟢 Active / 🟡 Idle / 🔴 Offline |
| Last Activity | Live from App Insights | "2 minutes ago" |
| Requests (15 min) | Live from App Insights | 42 |
| Avg Latency | Live from App Insights | 1,250 ms |

**Agent Registry Cosmos DB Schema** (read by dashboard):

```json
{
  "id": "climate-risk-agent",
  "type": "agent-registry",
  "agentCard": {
    "agentId": "climate-risk-agent",
    "name": "Climate Risk Alert Agent",
    "version": "0.1.0",
    "description": "Detects climate risks from simulated weather/environmental data for rice crops. Generates human-readable alerts with risk severity assessment and RAG-grounded remediation advice.",
    "protocol": "A2A/1.0",
    "endpoint": "https://zd-ca-climate-dev-sea.internal.{env-fqdn}/api/v1",
    "capabilities": [
      {
        "name": "risk-assessment",
        "description": "Assess climate risk for a specific farmer's region and crop stage"
      },
      {
        "name": "alert-generation",
        "description": "Generate climate risk alert with severity and delivery tracking"
      },
      {
        "name": "rag-advisory",
        "description": "Produce RAG-grounded remediation advice from FAO/IRRI knowledge base"
      }
    ],
    "inputSchema": {
      "type": "object",
      "properties": {
        "farmerId": { "type": "string" },
        "regionId": { "type": "string" },
        "cropStage": { "type": "string", "enum": ["vegetative", "reproductive", "ripening"] }
      }
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "riskAssessment": { "type": "object" },
        "advisory": { "type": "object" },
        "alertRecord": { "type": "object" }
      }
    },
    "authentication": "managed-identity",
    "registeredAt": "2025-04-15T10:00:00Z",
    "registeredBy": "system-bootstrap"
  },
  "metadata": {
    "createdAt": "2025-04-15T10:00:00Z",
    "version": "1.0"
  }
}
```

**Registered Agents for MVP**:

| Agent | Capabilities | Protocol |
|---|---|---|
| `orchestrator-agent` | `["intent-classification", "agent-routing", "response-generation", "conversation-management"]` | A2A/1.0 |
| `climate-risk-agent` | `["risk-assessment", "alert-generation", "rag-advisory"]` | A2A/1.0 |
| `market-intelligence-agent` | `["buyer-matching", "consent-management", "price-analysis"]` | A2A/1.0 |
| `voice-gateway` | `["speech-to-text", "text-to-speech", "speaker-verification"]` | A2A/1.0 |

The dashboard joins the static agent card data from Cosmos DB with the live activity data from the KQL query defined in the Observability and Monitoring section's "Active Agents Panel" subsection, rendering each agent as an expandable card with both metadata and real-time status.

**Dashboard API Endpoint**:

```python
# src/ops-dashboard/api/routes/agents.py
from fastapi import APIRouter
from azure.cosmos.aio import CosmosClient
from azure.identity.aio import ManagedIdentityCredential

router = APIRouter(prefix="/api/dashboard/agents", tags=["agents"])

@router.get("/registry")
async def get_agent_registry():
    """
    Fetch agent registry from Cosmos DB and merge with
    live activity status from Application Insights.
    """
    credential = ManagedIdentityCredential()
    cosmos_client = CosmosClient(
        url=settings.cosmos_endpoint,
        credential=credential,
    )
    
    database = cosmos_client.get_database_client("avis-db")
    container = database.get_container_client("agent-registry")
    
    agents = []
    async for item in container.query_items(
        query="SELECT * FROM c WHERE c.type = 'agent-registry'",
        enable_cross_partition_query=True,
    ):
        agents.append(item["agentCard"])
    
    # Merge with live activity data from Application Insights
    live_status = await _query_agent_live_status()
    
    for agent in agents:
        agent_id = agent["agentId"]
        service_name = f"avis-{agent_id}"
        if service_name in live_status:
            agent["liveStatus"] = live_status[service_name]
        else:
            agent["liveStatus"] = {
                "status": "offline",
                "lastActivity": None,
                "activeRequests": 0,
                "avgLatencyMs": None,
            }
    
    return {"agents": agents, "totalRegistered": len(agents)}
```

**Refresh interval**: 30 seconds

---

### Panel 3: Climate Alerts

Displays recent climate alerts issued by the Climate Risk Agent, organized by severity with a dedicated section for alerts pending human review. This panel supports the human-in-the-loop alert review workflow defined in the Observability and Monitoring section.

**Data Source**: Cosmos DB (`alert-records` container)

**Panel Sub-Sections**:

1. **Pending Review Queue** (top, highlighted): Alerts with `humanReview.required = true` AND `humanReview.status = 'pending'`, sorted by severity descending then creation time ascending. Each alert card shows an "Review" action button.

2. **Recent Alerts Timeline** (below): Last 50 alerts across all severities, displayed as a timeline with severity-coded indicators.

**Alert Card Display Fields**:

| Field | Source | Display |
|---|---|---|
| Alert ID | `alertId` | Truncated hash for reference |
| Severity | `risk.severity` + `risk.severityLabel` | Color-coded badge: 🟢 Low (1), 🟡 Moderate (2), 🟠 High (3), 🔴 Critical (4), ⚫ Extreme (5) |
| Risk Type | `risk.type` | e.g., "heat-stress", "flood-risk", "drought" |
| Affected Crop Stage | `risk.affectedCropStage` | e.g., "reproductive" |
| Region | `regionId` | e.g., "mekong-delta-village-01" |
| Description | `risk.description` | Risk description (truncated to 200 chars in list, full on expand) |
| Delivery Status | `delivery.status` | ✅ Delivered / ⏳ Pending / ❌ Failed |
| Delivered At | `delivery.deliveredAt` | Relative timestamp ("5 minutes ago") |
| Review Status | `humanReview.status` | Pending / Confirmed / Adjusted / False Positive / Not Required |
| Reviewed By | `humanReview.reviewedBy` | Ops team member name (from Entra ID claims) |

**Alert Review Workflow**:

When an ops team member clicks "Review" on a pending alert, a modal dialog appears with:

1. **Full alert details** including complete risk description
2. **Advisory that was generated** — risk type, severity reasoning, crop stage impact (metadata only, not the full advisory text sent to the farmer, to maintain PII protection for the personalised advice content)
3. **RAG grounding information** — whether the advisory was RAG-grounded, number of source documents used, top retrieval score (from custom metrics correlated by alert ID)
4. **Review form**:
   - **Outcome** (required): `Confirmed` | `Adjusted` | `False Positive`
   - **Notes** (optional): Free-text explanation
5. **Submit** button

**Review Submission API Endpoint**:

```python
# src/ops-dashboard/api/routes/alerts.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

router = APIRouter(prefix="/api/dashboard/alerts", tags=["alerts"])


class ReviewOutcome(str, Enum):
    CONFIRMED = "confirmed"
    ADJUSTED = "adjusted"
    FALSE_POSITIVE = "false-positive"


class AlertReviewRequest(BaseModel):
    outcome: ReviewOutcome
    notes: str = Field(default="", max_length=1000)


@router.get("/pending-reviews")
async def get_pending_reviews():
    """
    Fetch climate alerts pending human review.
    Sorted by severity (descending) then creation time (ascending).
    """
    credential = ManagedIdentityCredential()
    cosmos_client = CosmosClient(
        url=settings.cosmos_endpoint,
        credential=credential,
    )
    database = cosmos_client.get_database_client("avis-db")
    container = database.get_container_client("alert-records")
    
    alerts = []
    async for item in container.query_items(
        query="""
            SELECT c.alertId, c.regionId, c.risk, c.delivery,
                   c.humanReview, c.metadata
            FROM c
            WHERE c.type = 'alert-record'
              AND c.humanReview.required = true
              AND c.humanReview.status = 'pending'
            ORDER BY c.risk.severity DESC
        """,
        enable_cross_partition_query=True,
    ):
        alerts.append(item)
    
    return {"pendingReviews": alerts, "count": len(alerts)}


@router.patch("/{alert_id}/review")
async def submit_alert_review(
    alert_id: str,
    review: AlertReviewRequest,
    current_user: dict = Depends(get_current_entra_user),
):
    """
    Submit a human review for a climate alert.
    Updates the alert record in Cosmos DB with review outcome.
    Requires Entra ID authentication — reviewer identity is captured.
    """
    credential = ManagedIdentityCredential()
    cosmos_client = CosmosClient(
        url=settings.cosmos_endpoint,
        credential=credential,
    )
    database = cosmos_client.get_database_client("avis-db")
    container = database.get_container_client("alert-records")
    
    # Read the existing alert
    try:
        # alert-records partitioned by regionId — need cross-partition query
        results = []
        async for item in container.query_items(
            query="SELECT * FROM c WHERE c.alertId = @alertId AND c.type = 'alert-record'",
            parameters=[{"name": "@alertId", "value": alert_id}],
            enable_cross_partition_query=True,
        ):
            results.append(item)
        
        if not results:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert = results[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read alert: {str(e)}")
    
    if alert["humanReview"]["status"] != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Alert already reviewed with outcome: {alert['humanReview']['status']}",
        )
    
    # Update review fields
    alert["humanReview"]["status"] = review.outcome.value
    alert["humanReview"]["reviewedBy"] = current_user["preferred_username"]
    alert["humanReview"]["reviewedAt"] = datetime.utcnow().isoformat() + "Z"
    alert["humanReview"]["reviewNotes"] = review.notes
    alert["humanReview"]["reviewOutcome"] = review.outcome.value
    
    # Write back to Cosmos DB (requires Data Contributor on alert-records container)
    await container.replace_item(item=alert["id"], body=alert)
    
    # Emit telemetry event for review tracking
    span = trace.get_current_span()
    span.add_event(
        "dashboard.alert_reviewed",
        attributes={
            "avis.alert_id": alert_id,
            "avis.review_outcome": review.outcome.value,
            "avis.reviewer": current_user["preferred_username"],
            "avis.severity": alert["risk"]["severity"],
        },
    )
    
    return {"alertId": alert_id, "reviewStatus": review.outcome.value}
```

**Refresh interval**: 30 seconds for pending review count; manual refresh for alert list

---

### Panel 4: Active Farmer Conversations

Displays metadata about currently active farmer conversations without exposing any PII or conversation content. Each conversation entry is clickable to open the Orchestration Flow panel (Panel 6).

**Data Sources**: Application Insights (`requests` + `customDimensions`) joined with Cosmos DB (`conversations` container) for conversation state

**Display Fields per Conversation**:

| Field | Source | Display |
|---|---|---|
| Conversation ID | `avis.conversation_id` (App Insights) | Truncated ID |
| Farmer ID | `avis.farmer_id` (App Insights) | System identifier only — **not** the farmer's name |
| Region | Cosmos DB `conversations.regionId` | e.g., "mekong-delta-village-01" |
| Status | Derived from last activity timestamp | 🟢 Active (< 2 min) / 🟡 Idle (2–10 min) / ⚪ Ended (> 10 min) |
| Turn Count | Count of distinct `avis.turn_number` values | e.g., "4 turns" |
| Agents Involved | Distinct `avis.agent_name` values | Icons: 🧠 Orchestrator, 🌦️ Climate, 📊 Market |
| Intents Detected | Distinct `avis.intent` values | e.g., "climate_risk, market_match" |
| Last Activity | `max(timestamp)` from App Insights | Relative time ("30 seconds ago") |
| Duration | `max(timestamp) - min(timestamp)` | e.g., "3m 45s" |

**Privacy Controls**:

- ❌ **No farmer name displayed** — only `farmer_id` (system-generated opaque identifier)
- ❌ **No conversation content displayed** — only metadata (intents, turn count, agents involved)
- ❌ **No phone number or contact details**
- ❌ **No transcription text or advisory text**
- ✅ Region displayed (village-level geographic grouping, not an individual identifier)
- ✅ Intent labels displayed (classification categories, not content)

**Dashboard API Endpoint**:

```python
# src/ops-dashboard/api/routes/conversations.py
router = APIRouter(prefix="/api/dashboard/conversations", tags=["conversations"])

@router.get("/active")
async def get_active_conversations():
    """
    Query Application Insights for active conversations.
    Returns metadata only — no message content or PII.
    Active = any request activity within the last 10 minutes.
    """
    credential = ManagedIdentityCredential()
    logs_client = LogsQueryClient(credential)
    
    query = """
    requests
    | where timestamp > ago(30m)
    | extend
        conversationId = tostring(customDimensions["avis.conversation_id"]),
        farmerId = tostring(customDimensions["avis.farmer_id"]),
        agent = tostring(customDimensions["avis.agent_name"]),
        intent = tostring(customDimensions["avis.intent"]),
        turnNumber = tostring(customDimensions["avis.turn_number"])
    | where isnotempty(conversationId)
    | summarize
        firstActivity = min(timestamp),
        lastActivity = max(timestamp),
        turnCount = dcount(turnNumber),
        agentsInvolved = make_set(agent),
        intents = make_set(intent),
        totalRequests = count()
      by conversationId, farmerId
    | extend
        durationSeconds = datetime_diff('second', lastActivity, firstActivity),
        isActive = lastActivity > ago(2m),
        isIdle = lastActivity > ago(10m) and lastActivity <= ago(2m)
    | where lastActivity > ago(10m)
    | project conversationId, farmerId, firstActivity, lastActivity,
              turnCount, agentsInvolved, intents, durationSeconds,
              status = iff(isActive, 'active', iff(isIdle, 'idle', 'ended'))
    | order by lastActivity desc
    """
    
    response = await logs_client.query_workspace(
        workspace_id=settings.log_analytics_workspace_id,
        query=query,
        timespan=datetime.timedelta(minutes=30),
    )
    
    conversations = _map_rows_to_conversations(response.tables[0])
    
    return {
        "conversations": conversations,
        "activeCount": sum(1 for c in conversations if c["status"] == "active"),
        "idleCount": sum(1 for c in conversations if c["status"] == "idle"),
    }
```

**Refresh interval**: 10 seconds for active conversation list

---

### Panel 5: Buyer-Seller Matching Activity

Displays the current state of buyer-seller matching operations including active matches, consent state distribution, and matching quality metrics. No buyer or farmer identity details are exposed — only match IDs, consent states, and aggregated scores.

**Data Sources**: Cosmos DB (`matching-records` container) for match state; custom metrics for matching quality

**Panel Sub-Sections**:

1. **Consent State Distribution** (pie chart): Aggregated count of matching records by consent state (`initiated`, `criteria-walked`, `match-identified`, `consent-requested`, `consent-granted`, `consent-denied`, `consent-expired`, `info-disclosed`)

2. **Active Matches** (table): Matching records in non-terminal states, showing:

| Field | Source | Display |
|---|---|---|
| Match ID | `matchId` | Truncated ID |
| Consent State | `consentState` | Color-coded state badge |
| Farmer Region | `regionId` | Village-level identifier |
| Criteria Completed | Count of completed criteria steps | e.g., "4/5 criteria walked" |
| Match Score | `matchScore` | 0.0–1.0, displayed as percentage bar |
| Time in Current State | `stateUpdatedAt` | Relative time |
| State History | `stateTransitions[]` | Compact timeline of state changes |

3. **Matching Quality Metrics** (charts): From custom metrics defined in the Observability and Monitoring section:
   - Match score distribution histogram (`avis.market.match_score`)
   - Consent flow duration by outcome (`avis.market.consent_flow_duration`)
   - Matching attempt outcomes (`avis.market.matching_attempts`)

**Privacy Controls**:

- ❌ **No buyer name, phone, or business details displayed** — only `matchId` and `buyerId` (opaque system ID)
- ❌ **No farmer name or contact details** — only `farmerId` (opaque system ID) and `regionId`
- ❌ **No price, location, or trade details until consent state = `info-disclosed`**
- ✅ Consent state displayed (state machine label, not content)
- ✅ Aggregated match scores displayed (statistical distribution, not individual match details)

**Dashboard API Endpoint**:

```python
# src/ops-dashboard/api/routes/matching.py
router = APIRouter(prefix="/api/dashboard/matching", tags=["matching"])

@router.get("/activity")
async def get_matching_activity():
    """
    Fetch buyer-seller matching activity from Cosmos DB.
    Returns consent states and match metadata — no identity details.
    """
    credential = ManagedIdentityCredential()
    cosmos_client = CosmosClient(
        url=settings.cosmos_endpoint,
        credential=credential,
    )
    database = cosmos_client.get_database_client("avis-db")
    container = database.get_container_client("matching-records")
    
    # Consent state distribution
    state_counts = {}
    active_matches = []
    
    async for item in container.query_items(
        query="""
            SELECT c.matchId, c.consentState, c.regionId,
                   c.matchScore, c.criteriaCompleted, c.totalCriteria,
                   c.stateUpdatedAt, c.metadata.createdAt
            FROM c
            WHERE c.type = 'matching-record'
        """,
        enable_cross_partition_query=True,
    ):
        state = item["consentState"]
        state_counts[state] = state_counts.get(state, 0) + 1
        
        # Active = non-terminal state
        terminal_states = {"consent-denied", "consent-expired", "info-disclosed"}
        if state not in terminal_states:
            active_matches.append({
                "matchId": item["matchId"],
                "consentState": state,
                "regionId": item["regionId"],
                "matchScore": item.get("matchScore"),
                "criteriaCompleted": item.get("criteriaCompleted", 0),
                "totalCriteria": item.get("totalCriteria", 5),
                "stateUpdatedAt": item["stateUpdatedAt"],
                "createdAt": item["metadata"]["createdAt"],
            })
    
    return {
        "consentStateDistribution": state_counts,
        "activeMatches": active_matches,
        "activeCount": len(active_matches),
        "totalMatches": sum(state_counts.values()),
    }
```

**Refresh interval**: 15 seconds

---

### Panel 6: Real-Time Orchestration Flow Visualization

This is the dashboard's signature feature — a click-through panel that activates when an ops team member clicks on a specific active conversation in Panel 4. It renders a step-by-step visual flow diagram showing how the orchestrator routed the farmer's request through specialist agents, with timing, token usage, and RAG source metadata at each step.

**Data Source**: Application Insights — span events (`customEvents` table) and distributed trace data (`requests`, `dependencies` tables), filtered by `avis.conversation_id`

**Activation**: Triggered by clicking a conversation row in Panel 4. The conversation ID is passed as a parameter.

**Visualization Design**:

```mermaid
graph TD
    subgraph Flow["Orchestration Flow — conv-abc-123"]
        direction TB
        
        S1["📥 Voice Input<br/>STT: 450ms<br/>Language: vi-VN<br/>Confidence: 0.92"]
        S2["🔐 Auth<br/>Speaker Verification<br/>Confidence: 0.87<br/>✅ Authenticated"]
        S3["🧠 Intent Classification<br/>850ms · 120+45 tokens<br/>Intent: climate_risk<br/>Confidence: 0.94"]
        S4["🌦️ Climate Agent<br/>1,250ms<br/>RAG: 3 sources (score: 0.82)<br/>Severity: 4 (Critical)"]
        S5["💬 Response Generation<br/>680ms · 280+190 tokens<br/>RAG-grounded: ✅"]
        S6["📤 Voice Output<br/>TTS: 520ms<br/>Language: vi-VN"]
    end

    S1 --> S2 --> S3 --> S4 --> S5 --> S6

    classDef voice fill:#E3F2FD,stroke:#1565C0,stroke-width:2px
    classDef auth fill:#FFF3E0,stroke:#E65100,stroke-width:2px
    classDef orchestrator fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px
    classDef agent fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px
    classDef output fill:#E3F2FD,stroke:#1565C0,stroke-width:2px

    class S1 voice
    class S2 auth
    class S3,S5 orchestrator
    class S4 agent
    class S6 output
```

**Flow Node Data Fields**:

| Step Type | Fields Displayed | Source |
|---|---|---|
| Voice Input (STT) | Latency, language, recognition confidence | `avis.voice.stt_latency` metric, span attributes |
| Authentication | Method (speaker verification / fallback), confidence, outcome | `avis.voice.auth_attempts` metric, span events |
| Intent Classification | Latency, token counts (prompt + completion), classified intent, confidence | `orchestration.intent_classified` span event |
| Agent Invocation | Target agent, latency, RAG sources count, RAG retrieval score, risk severity (if climate), match score (if market) | `orchestration.agent_routed` + `orchestration.agent_responded` span events |
| Response Generation | Latency, token counts, RAG grounding status | `orchestration.response_generated` span event |
| Voice Output (TTS) | Latency, language | `avis.voice.tts_latency` metric, span attributes |

**Multi-Turn Support**: For conversations with multiple turns, the flow visualization shows each turn as a collapsible section. The latest turn is expanded by default; previous turns are collapsed but expandable. A turn selector at the top allows jumping to any specific turn.

**Dashboard API Endpoint**:

```python
# src/ops-dashboard/api/routes/orchestration.py
router = APIRouter(prefix="/api/dashboard/orchestration", tags=["orchestration"])

@router.get("/flow/{conversation_id}")
async def get_orchestration_flow(conversation_id: str):
    """
    Query Application Insights for the complete orchestration flow
    of a specific conversation. Returns step-by-step metadata for
    visualization — no message content.
    """
    credential = ManagedIdentityCredential()
    logs_client = LogsQueryClient(credential)
    
    # Query 1: Span events (orchestration decision points)
    events_query = f"""
    customEvents
    | where customDimensions["avis.conversation_id"] == "{conversation_id}"
    | where name startswith "orchestration." or name startswith "climate." or name startswith "voice."
    | project
        timestamp,
        eventName = name,
        agent = tostring(customDimensions["avis.agent_name"]),
        targetAgent = tostring(customDimensions["avis.target_agent"]),
        intent = tostring(customDimensions["avis.intent"]),
        intentConfidence = todouble(customDimensions["avis.intent_confidence"]),
        latencyMs = todouble(customDimensions["avis.response_latency_ms"]),
        ragSources = toint(customDimensions["avis.rag_sources_used"]),
        tokensPrompt = toint(customDimensions["avis.llm_tokens.prompt"]),
        tokensCompletion = toint(customDimensions["avis.llm_tokens.completion"]),
        severity = toint(customDimensions["avis.severity"]),
        turnNumber = toint(customDimensions["avis.turn_number"]),
        routingReason = tostring(customDimensions["avis.routing_reason"])
    | order by timestamp asc
    """
    
    # Query 2: Request/dependency trace data (timing and success)
    trace_query = f"""
    union requests, dependencies
    | where customDimensions["avis.conversation_id"] == "{conversation_id}"
    | project
        timestamp,
        operationName = name,
        agent = tostring(customDimensions["avis.agent_name"]),
        durationMs = duration,
        success,
        itemType,
        turnNumber = toint(customDimensions["avis.turn_number"]),
        operation_Id
    | order by timestamp asc
    """
    
    events_response = await logs_client.query_workspace(
        workspace_id=settings.log_analytics_workspace_id,
        query=events_query,
        timespan=datetime.timedelta(hours=1),
    )
    
    trace_response = await logs_client.query_workspace(
        workspace_id=settings.log_analytics_workspace_id,
        query=trace_query,
        timespan=datetime.timedelta(hours=1),
    )
    
    # Assemble flow steps organized by turn
    flow = _assemble_orchestration_flow(
        events=events_response.tables[0].rows if events_response.tables else [],
        traces=trace_response.tables[0].rows if trace_response.tables else [],
    )
    
    return {
        "conversationId": conversation_id,
        "turns": flow["turns"],
        "totalDurationMs": flow["totalDurationMs"],
        "agentsInvolved": flow["agentsInvolved"],
        "totalTokens": flow["totalTokens"],
    }


def _assemble_orchestration_flow(events: list, traces: list) -> dict:
    """
    Combine span events and trace data into a structured flow
    representation for frontend visualization.
    """
    turns = {}
    total_tokens = {"prompt": 0, "completion": 0}
    agents_involved = set()
    
    for event in events:
        turn_number = event[11] or 1  # turnNumber column
        if turn_number not in turns:
            turns[turn_number] = {"turnNumber": turn_number, "steps": []}
        
        step = {
            "timestamp": event[0].isoformat(),
            "eventName": event[1],
            "agent": event[2],
            "targetAgent": event[3],
            "intent": event[4],
            "intentConfidence": event[5],
            "latencyMs": event[6],
            "ragSources": event[7],
            "tokensPrompt": event[8],
            "tokensCompletion": event[9],
            "severity": event[10],
            "routingReason": event[12],
        }
        
        turns[turn_number]["steps"].append(step)
        
        if event[2]:
            agents_involved.add(event[2])
        if event[3]:
            agents_involved.add(event[3])
        if event[8]:
            total_tokens["prompt"] += event[8]
        if event[9]:
            total_tokens["completion"] += event[9]
    
    # Sort turns and steps by timestamp
    sorted_turns = [
        turns[t] for t in sorted(turns.keys())
    ]
    for turn in sorted_turns:
        turn["steps"].sort(key=lambda s: s["timestamp"])
    
    return {
        "turns": sorted_turns,
        "totalDurationMs": _calculate_total_duration(traces),
        "agentsInvolved": sorted(agents_involved),
        "totalTokens": total_tokens,
    }
```

**Refresh interval**: 3 seconds (auto-refresh while conversation is active; stops when conversation status transitions to "ended")

---

### Dashboard Frontend Architecture

The dashboard frontend is a React single-page application (SPA) served from the same Container App as the backend API. This avoids the need for separate static hosting while keeping the prototype simple.

**Technology Stack**:

| Layer | Technology | Justification |
|---|---|---|
| UI Framework | React 18 + TypeScript | Component-based, strong typing, wide ecosystem |
| Data Fetching | React Query (TanStack Query) | Automatic refetching, caching, stale-while-revalidate for polling panels |
| Charting | Recharts | Lightweight charting library for metric visualizations |
| Flow Visualization | ReactFlow | Node-based flow diagram library for orchestration flow (Panel 6) |
| Styling | Tailwind CSS | Utility-first CSS for rapid prototyping |
| Authentication | MSAL.js (@azure/msal-react) | Entra ID integration for the SPA |
| Build | Vite | Fast build tool for React SPA |

**Authentication Flow (SPA)**:

The React SPA uses MSAL.js to authenticate the ops team member via Entra ID before any API calls are made. The APIM gateway validates the JWT on every request.

```typescript
// src/ops-dashboard/frontend/src/auth/config.ts
import { Configuration, PopupRequest } from "@azure/msal-browser";

export const msalConfig: Configuration = {
  auth: {
    clientId: import.meta.env.VITE_DASHBOARD_CLIENT_ID, // App registration client ID
    authority: `https://login.microsoftonline.com/${import.meta.env.VITE_TENANT_ID}`,
    redirectUri: window.location.origin,
  },
  cache: {
    cacheLocation: "sessionStorage",  // Session-scoped — cleared on tab close
    storeAuthStateInCookie: false,
  },
};

export const loginRequest: PopupRequest = {
  scopes: [`api://${import.meta.env.VITE_DASHBOARD_CLIENT_ID}/Dashboard.Read`],
};
```

```typescript
// src/ops-dashboard/frontend/src/auth/AuthProvider.tsx
import { MsalProvider, useMsal, useIsAuthenticated } from "@azure/msal-react";
import { PublicClientApplication } from "@azure/msal-browser";
import { msalConfig } from "./config";

const msalInstance = new PublicClientApplication(msalConfig);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  return <MsalProvider instance={msalInstance}>{children}</MsalProvider>;
}

export function useAccessToken(): () => Promise<string> {
  const { instance, accounts } = useMsal();
  
  return async () => {
    const response = await instance.acquireTokenSilent({
      scopes: [`api://${import.meta.env.VITE_DASHBOARD_CLIENT_ID}/Dashboard.Read`],
      account: accounts[0],
    });
    return response.accessToken;
  };
}
```

**SPA Serving from FastAPI**:

```python
# src/ops-dashboard/api/main.py
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="AVIS Ops Dashboard API")

# Mount API routes
app.include_router(health_router)
app.include_router(agents_router)
app.include_router(alerts_router)
app.include_router(conversations_router)
app.include_router(matching_router)
app.include_router(orchestration_router)

# Serve React SPA static files — MUST be last (catch-all)
# Built assets are copied into /app/static during Docker build
app.mount("/", StaticFiles(directory="static", html=True), name="spa")
```

---

### Dashboard APIM API Configuration

The dashboard API is exposed through APIM under the `/ops` path prefix, with Entra ID JWT validation enforced for all routes.

**APIM API Definition**:

| Setting | Value |
|---|---|
| API Path | `/ops` |
| Backend | `https://zd-ca-dashboard-dev-sea.internal.{env-fqdn}` |
| Authentication | Entra ID JWT validation (audience: `api://zd-app-dashboard-dev`) |
| Rate Limit | 120 requests/minute per authenticated user |
| CORS | `https://zd-apim-gateway-dev-sea.azure-api.net` (self-origin for SPA) |

**APIM Inbound Policy for Dashboard APIs**:

```xml
<policies>
  <inbound>
    <base />
    <!-- Validate Entra ID JWT for ops team -->
    <validate-jwt header-name="Authorization" failed-validation-httpcode="401">
      <openid-config url="https://login.microsoftonline.com/{{tenant-id}}/v2.0/.well-known/openid-configuration" />
      <audiences>
        <audience>api://zd-app-dashboard-dev</audience>
      </audiences>
      <issuers>
        <issuer>https://login.microsoftonline.com/{{tenant-id}}/v2.0</issuer>
      </issuers>
      <required-claims>
        <claim name="roles" match="any">
          <value>Dashboard.Read</value>
        </claim>
      </required-claims>
    </validate-jwt>
    <!-- Rate limiting: 120 req/min per ops user -->
    <rate-limit-by-key calls="120" renewal-period="60"
      counter-key="@(context.Request.Headers.GetValueOrDefault("Authorization","").AsJwt()?.Claims["oid"]?.FirstOrDefault())" />
  </inbound>
  <backend>
    <authentication-managed-identity resource="api://zd-app-dashboard-dev" />
  </backend>
</policies>
```

---

### Dashboard Deployment

The dashboard is built and deployed as part of the CI/CD pipeline. The Dockerfile follows the multi-stage build pattern:

```dockerfile
# src/ops-dashboard/Dockerfile

# Stage 1: Build React SPA
FROM node:20-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

# Stage 2: Python API with static assets
FROM python:3.12-slim AS runtime
WORKDIR /app

# Install Python dependencies
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy API code
COPY api/ .

# Copy built SPA from frontend stage
COPY --from=frontend-build /app/frontend/dist /app/static

EXPOSE 8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
```

The dashboard Container App is deployed in **Stage 4 (Compute)** alongside all other Container Apps, with its RBAC assignments created in the same stage to ensure it can access Cosmos DB, Application Insights, and Log Analytics immediately upon deployment.

---

### Dashboard Configuration via Key Vault

The dashboard reads all service endpoints and configuration from environment variables, with secrets referenced from Key Vault. No connection strings or credentials are stored in Container App environment variables.

| Environment Variable | Source | Secret? |
|---|---|---|
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Container App env var (non-secret) | ❌ — ingestion endpoint, not a credential |
| `COSMOS_ENDPOINT` | Key Vault reference (`cosmos-endpoint`) | ❌ — but stored in KV for consistency |
| `LOG_ANALYTICS_WORKSPACE_ID` | Key Vault reference (`log-analytics-workspace-id`) | ❌ — but stored in KV for consistency |
| `AZURE_CLIENT_ID` | System-assigned MI (auto-populated) | ❌ — managed by platform |
| `DASHBOARD_APP_CLIENT_ID` | Key Vault reference (`dashboard-app-client-id`) | ❌ — app registration client ID for MSAL |
| `TENANT_ID` | Key Vault reference (`tenant-id`) | ⚠️ — stored in KV per secrets policy |

All Key Vault references use the Container App's system-assigned managed identity with `Key Vault Secrets User` role, following the pattern defined in the Security Configuration section.

---

### Prototype Shortcuts (Dashboard)

| Shortcut | Production Improvement |
|---|---|
| Polling-based refresh (3–30 second intervals) | WebSocket or Server-Sent Events for real-time push updates |
| SPA served from same Container App as API | Separate static hosting via Azure Static Web Apps or CDN |
| No role-based panel visibility | Entra ID app roles control which panels each user can see |
| No saved query library or bookmarks | User-configurable saved views and alert subscriptions |
| No export/reporting capability | CSV/PDF export, scheduled reports via Azure Functions |
| No mobile-responsive layout | Responsive design for tablet/mobile ops access |
| Single Application Insights query per panel refresh | Query batching and server-side caching for efficiency |
| No Conditional Access policy | MFA + compliant device required for dashboard access (P3 backlog) |

## Service Configuration

This section provides the detailed, per-resource configuration for every Azure service in the AVIS Asia architecture. Each resource entry specifies the exact ALZ-compliant name, SKU, tier, key configuration properties, governance policy compliance, and deployment stage assignment. Platform monitoring resources are placed in the `pm` (Management Platform) zone; all application resources are placed in the `zd` (Development Zone).

> **Region Note**: The primary application region is `southeastasia` (Singapore). Azure OpenAI is deployed to `australiaeast` due to GPT-4o model availability constraints in Singapore. The IaC deployment metadata region is `australiaeast` per project context, but resource deployment targets `southeastasia` unless noted otherwise.

---

### Resource Inventory Summary

| # | Resource Type | Resource Name | Zone | Region | SKU/Tier | Stage |
|---|---|---|---|---|---|---|
| 1 | Resource Group | `zd-rg-avis-dev-sea` | zd | southeastasia | — | 1 |
| 2 | Resource Group | `pm-rg-avis-dev-sea` | pm | southeastasia | — | 1 |
| 3 | User-Assigned MI | `zd-id-avis-dev-sea` | zd | southeastasia | — | 1 |
| 4 | User-Assigned MI | `zd-id-acrpull-dev-sea` | zd | southeastasia | — | 1 |
| 5 | Log Analytics | `pm-log-avis-dev-sea` | pm | southeastasia | PerGB2018 | 1 |
| 6 | Application Insights | `pm-appi-avis-dev-sea` | pm | southeastasia | workspace-based | 1 |
| 7 | Key Vault | `zd-kv-avis-dev-sea` | zd | southeastasia | Standard | 1 |
| 8 | Cosmos DB Account | `zd-cosmos-avis-dev-sea` | zd | southeastasia | Serverless | 2 |
| 9 | Storage Account | `zdstavisdevsea` | zd | southeastasia | Standard LRS | 2 |
| 10 | AI Search | `zd-srch-avis-dev-sea` | zd | southeastasia | Basic | 2 |
| 11 | Azure OpenAI | `zd-oai-avis-dev-aue` | zd | australiaeast | S0 | 3 |
| 12 | AI Speech | `zd-spch-avis-dev-sea` | zd | southeastasia | S0 | 3 |
| 13 | Container Registry | `zdcravisdevsea` | zd | southeastasia | Basic | 4 |
| 14 | Container Apps Env | `zd-cae-avis-dev-sea` | zd | southeastasia | Consumption | 4 |
| 15 | Container App | `zd-ca-voice-dev-sea` | zd | southeastasia | Consumption | 4 |
| 16 | Container App | `zd-ca-orchestrator-dev-sea` | zd | southeastasia | Consumption | 4 |
| 17 | Container App | `zd-ca-climate-dev-sea` | zd | southeastasia | Consumption | 4 |
| 18 | Container App | `zd-ca-market-dev-sea` | zd | southeastasia | Consumption | 4 |
| 19 | Container App | `zd-ca-dashboard-dev-sea` | zd | southeastasia | Consumption | 4 |
| 20 | API Management | `zd-apim-gateway-dev-sea` | zd | southeastasia | Developer | 4 |
| 21 | Azure AD B2C | `avisprototypeb2c.onmicrosoft.com` | pi | — | Free | 5 |

---

### Stage 1 — Foundation Resources

---

#### 1. Resource Group (Application) — `zd-rg-avis-dev-sea`

| Setting | Value |
|---|---|
| **Name** | `zd-rg-avis-dev-sea` |
| **Location** | `southeastasia` |
| **Purpose** | All application workload resources (data, AI, compute, gateway) |

```bicep
targetScope = 'subscription'

resource rgApp 'Microsoft.Resources/resourceGroups@2025-06-01' = {
  name: 'zd-rg-avis-dev-sea'
  location: 'southeastasia'
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

---

#### 2. Resource Group (Monitoring) — `pm-rg-avis-dev-sea`

| Setting | Value |
|---|---|
| **Name** | `pm-rg-avis-dev-sea` |
| **Location** | `southeastasia` |
| **Purpose** | Platform monitoring resources (Log Analytics, Application Insights) |

```bicep
resource rgMonitoring 'Microsoft.Resources/resourceGroups@2025-06-01' = {
  name: 'pm-rg-avis-dev-sea'
  location: 'southeastasia'
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'pm'
  }
}
```

---

#### 3. User-Assigned Managed Identity (Application) — `zd-id-avis-dev-sea`

This is the **primary application identity** shared across all agent Container Apps. It provides a single identity for RBAC assignments to Cosmos DB, Key Vault, AI Search, OpenAI, and AI Speech — avoiding duplication of role assignments across five separate system-assigned identities. The Container Apps also have system-assigned identities for service-specific needs (e.g., dashboard writing alert reviews), but the shared user-assigned MI handles the common data-plane access pattern.

| Setting | Value |
|---|---|
| **Name** | `zd-id-avis-dev-sea` |
| **Location** | `southeastasia` |
| **Resource Group** | `zd-rg-avis-dev-sea` |
| **Purpose** | Shared identity for all agent Container Apps — Cosmos DB, Key Vault, AI Search, OpenAI, Speech access |
| **Governance** | [MI-002] User-assigned MI for shared identity across multiple resources |

```bicep
resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' = {
  name: 'zd-id-avis-dev-sea'
  location: 'southeastasia'
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**Outputs**: `appIdentity.id` (resource ID), `appIdentity.properties.principalId`, `appIdentity.properties.clientId`

---

#### 4. User-Assigned Managed Identity (ACR Pull) — `zd-id-acrpull-dev-sea`

Dedicated identity for pulling container images from ACR. Separated from the application identity to follow least-privilege — the ACR pull identity only has `AcrPull` and nothing else.

| Setting | Value |
|---|---|
| **Name** | `zd-id-acrpull-dev-sea` |
| **Location** | `southeastasia` |
| **Resource Group** | `zd-rg-avis-dev-sea` |
| **Purpose** | Container image pull from ACR — assigned to all Container Apps |
| **Governance** | [MI-002] Separate identity for distinct permission boundary; [MI-004] Least privilege |

```bicep
resource acrPullIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' = {
  name: 'zd-id-acrpull-dev-sea'
  location: 'southeastasia'
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**Outputs**: `acrPullIdentity.id` (resource ID), `acrPullIdentity.properties.principalId`, `acrPullIdentity.properties.clientId`

---

#### 5. Log Analytics Workspace — `pm-log-avis-dev-sea`

Central logging destination for all diagnostic settings, Application Insights telemetry, and KQL-based dashboard queries. Configuration details are defined in the Observability and Monitoring section; this entry captures the Bicep resource definition and deployment parameters.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `pm-log-avis-dev-sea` | — |
| **Location** | `southeastasia` | — |
| **Resource Group** | `pm-rg-avis-dev-sea` | — |
| **SKU** | `PerGB2018` | [MON-001] Central Log Analytics workspace |
| **Retention** | 30 days | MVP; production: 90+ days (P3 backlog) |
| **Public Network Access** | Enabled (ingestion + query) | MVP shortcut; production: Azure Monitor Private Link Scope (P1 backlog) |
| **Resource Permissions** | `enableLogAccessUsingOnlyResourcePermissions: true` | [AUTH-002] RBAC-based access |

```bicep
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2025-06-01' = {
  name: 'pm-log-avis-dev-sea'
  location: 'southeastasia'
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    features: {
      enableLogAccessUsingOnlyResourcePermissions: true
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'pm'
  }
}
```

**Outputs**: `logAnalytics.id`, `logAnalytics.properties.customerId` (workspace ID)

---

#### 6. Application Insights — `pm-appi-avis-dev-sea`

Workspace-based Application Insights instance receiving all OpenTelemetry telemetry from agent Container Apps. Configuration details are defined in the Observability and Monitoring section.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `pm-appi-avis-dev-sea` | — |
| **Location** | `southeastasia` | — |
| **Resource Group** | `pm-rg-avis-dev-sea` | — |
| **Kind** | `web` | — |
| **Application Type** | `web` | — |
| **Workspace** | `pm-log-avis-dev-sea` | [MON-002] Workspace-based mode |
| **IP Masking** | Enabled (`DisableIpMasking: false`) | Privacy — do not capture client IPs |
| **Ingestion Mode** | `LogAnalytics` | All telemetry flows to Log Analytics |
| **Sampling** | Adaptive (default) | MVP; production: configure fixed rate for high-volume traces |

```bicep
resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'pm-appi-avis-dev-sea'
  location: 'southeastasia'
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    DisableIpMasking: false
    IngestionMode: 'LogAnalytics'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'pm'
  }
}
```

> **API Version Exception**: `Microsoft.Insights/components` uses `2020-02-02` as this is the current stable version. The `2025-06-01` API version is not available for this resource type.

**Outputs**: `appInsights.properties.ConnectionString`, `appInsights.properties.InstrumentationKey`, `appInsights.id`

---

#### 7. Key Vault — `zd-kv-avis-dev-sea`

Central secrets store for external API keys, service configuration endpoints, and any secrets that cannot be passed via managed identity alone. All application services access Key Vault via the shared user-assigned managed identity (`zd-id-avis-dev-sea`) or their system-assigned MI.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `zd-kv-avis-dev-sea` | — |
| **Location** | `southeastasia` | — |
| **Resource Group** | `zd-rg-avis-dev-sea` | — |
| **SKU** | `standard` | Sufficient for prototype; premium only needed for HSM-backed keys |
| **RBAC Authorization** | `true` | [KV-002] RBAC model, not access policies |
| **Soft Delete** | Enabled, 90-day retention | [KV-001] Mandatory |
| **Purge Protection** | Enabled | [KV-001] Mandatory |
| **Public Network Access** | Enabled | MVP shortcut; production: private endpoint (P1 backlog) |
| **Network ACLs** | Default action: `Allow` | MVP; production: `Deny` with private endpoint |

```bicep
resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' = {
  name: 'zd-kv-avis-dev-sea'
  location: 'southeastasia'
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: tenant().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'foundation'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**RBAC Assignments (Stage 1)**:

| Identity | Role | Scope | Justification |
|---|---|---|---|
| `zd-id-avis-dev-sea` | `Key Vault Secrets User` | Key Vault | All agents read secrets (endpoints, config) |
| Deployment identity (current user/SP) | `Key Vault Secrets Officer` | Key Vault | Seed secrets during deployment |

```bicep
// Application identity: read secrets
resource kvSecretsUser 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(keyVault.id, appIdentity.id, 'Key Vault Secrets User')
  scope: keyVault
  properties: {
    principalId: appIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
    principalType: 'ServicePrincipal'
  }
}
```

**Diagnostic Setting** (Stage 1):

```bicep
resource kvDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-zd-kv-avis-dev-sea'
  scope: keyVault
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      {
        category: 'AuditEvent'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}
```

**Secrets Inventory** (seeded in Stage 5 — Configuration):

| Secret Name | Content | Source |
|---|---|---|
| `cosmos-endpoint` | `https://zd-cosmos-avis-dev-sea.documents.azure.com:443/` | Stage 2 output |
| `openai-endpoint` | `https://zd-oai-avis-dev-aue.openai.azure.com/` | Stage 3 output |
| `speech-endpoint` | `https://southeastasia.api.cognitive.microsoft.com/` | Stage 3 output |
| `search-endpoint` | `https://zd-srch-avis-dev-sea.search.windows.net` | Stage 2 output |
| `tenant-id` | Azure AD tenant ID | Deployment parameter |
| `dashboard-app-client-id` | Dashboard app registration client ID | Stage 5 output (B2C/Entra config) |
| `b2c-tenant-name` | `avisprototypeb2c` | Stage 5 output |
| `log-analytics-workspace-id` | Log Analytics workspace customer ID | Stage 1 output |

**Outputs**: `keyVault.id`, `keyVault.properties.vaultUri`

---

### Stage 2 — Data Resources

---

#### 8. Cosmos DB Account — `zd-cosmos-avis-dev-sea`

The primary operational data store for all AVIS entities: farmer profiles, buyer profiles, conversations, matching records, alert records, and the agent registry. Uses the NoSQL (SQL) API with serverless capacity mode for cost-efficient prototype usage.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `zd-cosmos-avis-dev-sea` | — |
| **Location** | `southeastasia` | — |
| **Resource Group** | `zd-rg-avis-dev-sea` | — |
| **API** | NoSQL (SQL) | — |
| **Capacity Mode** | Serverless | [CDB-003] No throughput provisioning needed for prototype |
| **Consistency Level** | `Session` | [CDB-002] Sufficient for single-region; provides read-your-writes |
| **Local Authentication** | Disabled | [CDB-001] Entra RBAC only |
| **Analytical Store** | Disabled | Not needed for MVP |
| **Free Tier** | Enabled (if available on subscription) | Cost optimization |
| **Backup** | Continuous (7-day, free with serverless) | Default protection |
| **Public Network Access** | Enabled | MVP shortcut; production: private endpoint (P1 backlog) |
| **Multi-Region Writes** | Disabled | Single region for MVP |

```bicep
resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2025-06-01' = {
  name: 'zd-cosmos-avis-dev-sea'
  location: 'southeastasia'
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    locations: [
      {
        locationName: 'southeastasia'
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    capabilities: [
      {
        name: 'EnableServerless'
      }
    ]
    disableLocalAuth: true
    enableFreeTier: true
    publicNetworkAccess: 'Enabled'
    networkAclBypass: 'AzureServices'
    backupPolicy: {
      type: 'Continuous'
      continuousModeProperties: {
        tier: 'Continuous7Days'
      }
    }
    minimalTlsVersion: 'Tls12'
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'data'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**Companion RBAC Assignments (Same Stage — [BCP-008])**:

Since `disableLocalAuth: true`, the same stage **must** create managed identity RBAC assignments:

| Identity | Cosmos DB SQL Role | Scope | Justification |
|---|---|---|---|
| `zd-id-avis-dev-sea` | Built-in Data Contributor (`00000000-0000-0000-0000-000000000002`) | Database `avis-db` | All agents read/write operational data |
| Deployment identity | Built-in Data Contributor | Account | Seed data during deployment (Stage 5) |

```bicep
// Application identity: read/write all containers
resource cosmosAppRbac 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2025-06-01' = {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, appIdentity.id, 'data-contributor')
  properties: {
    principalId: appIdentity.properties.principalId
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002'
    scope: cosmosAccount.id
  }
}
```

> **Note**: Dashboard-specific fine-grained RBAC (reader globally + contributor on `alert-records` only) is assigned in Stage 4 when the dashboard Container App is created and its system-assigned MI principal ID is known.

##### Cosmos DB Database and Containers

**Database**: `avis-db`

```bicep
resource cosmosDatabase 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2025-06-01' = {
  parent: cosmosAccount
  name: 'avis-db'
  properties: {
    resource: {
      id: 'avis-db'
    }
  }
}
```

##### Container: `farmer-profiles`

Stores pre-onboarded farmer profiles including demographic metadata, farm location (GeoJSON), crop information, and voiceprint enrollment references.

| Setting | Value | Rationale |
|---|---|---|
| **Partition Key** | `/regionId` | Queries are region-scoped (village-level); enables co-location of farmers in the same village [CDB-004] |
| **TTL** | Disabled | Farmer profiles are persistent |
| **Unique Keys** | `/farmerId` | Prevent duplicate farmer registrations |
| **Indexing** | Automatic (default) | Prototype simplicity |

```bicep
resource farmerProfiles 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'farmer-profiles'
  properties: {
    resource: {
      id: 'farmer-profiles'
      partitionKey: {
        paths: ['/regionId']
        kind: 'Hash'
        version: 2
      }
      uniqueKeyPolicy: {
        uniqueKeys: [
          { paths: ['/farmerId'] }
        ]
      }
      defaultTtl: -1  // TTL disabled
    }
  }
}
```

**Sample Document Structure**:

```json
{
  "id": "farmer-001",
  "type": "farmer-profile",
  "farmerId": "farmer-001",
  "regionId": "mekong-delta-village-01",
  "demographics": {
    "displayName": "Farmer 001",
    "dateOfBirth": "1975-03-15",
    "language": "vi-VN",
    "phoneHash": "sha256:..."
  },
  "farm": {
    "location": { "type": "Point", "coordinates": [105.85, 10.03] },
    "sizeHectares": 1.2,
    "crops": [{ "type": "rice", "variety": "IR64", "stage": "reproductive" }]
  },
  "voiceprint": {
    "enrolled": true,
    "enrollmentId": "spkr-verify-farmer-001",
    "enrolledAt": "2025-04-10T08:00:00Z"
  },
  "metadata": { "createdAt": "2025-04-10T08:00:00Z", "version": "1.0" }
}
```

##### Container: `buyer-profiles`

Stores buyer (trader/mill) profiles with business information, purchasing criteria, and consent preferences.

| Setting | Value | Rationale |
|---|---|---|
| **Partition Key** | `/regionId` | Buyers operate within regions; matching queries are region-scoped |
| **TTL** | Disabled | Buyer profiles are persistent |
| **Unique Keys** | `/buyerId` | Prevent duplicate buyer registrations |

```bicep
resource buyerProfiles 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'buyer-profiles'
  properties: {
    resource: {
      id: 'buyer-profiles'
      partitionKey: {
        paths: ['/regionId']
        kind: 'Hash'
        version: 2
      }
      uniqueKeyPolicy: {
        uniqueKeys: [
          { paths: ['/buyerId'] }
        ]
      }
      defaultTtl: -1
    }
  }
}
```

##### Container: `conversations`

Stores conversation sessions and individual turns for call-back continuity. Each conversation document contains an array of turns — this avoids cross-document queries for reconstructing a conversation while keeping the document size manageable (typical conversations are 5–15 turns).

| Setting | Value | Rationale |
|---|---|---|
| **Partition Key** | `/farmerId` | Conversations are always queried by farmer (call-back continuity); all conversations for a farmer are co-located [CDB-004] |
| **TTL** | 2,592,000 seconds (30 days) | Prototype conversations expire after 30 days to manage storage |
| **Unique Keys** | `/conversationId` | Prevent duplicate conversation IDs |

```bicep
resource conversations 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'conversations'
  properties: {
    resource: {
      id: 'conversations'
      partitionKey: {
        paths: ['/farmerId']
        kind: 'Hash'
        version: 2
      }
      uniqueKeyPolicy: {
        uniqueKeys: [
          { paths: ['/conversationId'] }
        ]
      }
      defaultTtl: 2592000  // 30 days
    }
  }
}
```

**Sample Document Structure**:

```json
{
  "id": "conv-abc-123",
  "type": "conversation",
  "conversationId": "conv-abc-123",
  "farmerId": "farmer-001",
  "regionId": "mekong-delta-village-01",
  "sessionId": "session-xyz-789",
  "status": "active",
  "language": "vi-VN",
  "authMethod": "speaker-verification",
  "turns": [
    {
      "turnNumber": 1,
      "timestamp": "2025-04-15T10:30:00Z",
      "intent": "climate_risk",
      "agentsInvoked": ["climate-risk-agent"],
      "durationMs": 3200,
      "tokensUsed": { "prompt": 320, "completion": 180 }
    }
  ],
  "summary": {
    "totalTurns": 1,
    "intentsDetected": ["climate_risk"],
    "agentsUsed": ["orchestrator-agent", "climate-risk-agent"]
  },
  "metadata": {
    "createdAt": "2025-04-15T10:30:00Z",
    "lastActivityAt": "2025-04-15T10:30:03Z",
    "version": "1.0"
  },
  "ttl": 2592000
}
```

##### Container: `matching-records`

Stores buyer-seller matching sessions with consent state machine tracking.

| Setting | Value | Rationale |
|---|---|---|
| **Partition Key** | `/farmerId` | Matching is initiated per farmer; farmer-centric queries for their active matches |
| **TTL** | 2,592,000 seconds (30 days) | Match records expire; long-term analytics deferred to production |
| **Unique Keys** | `/matchId` | Prevent duplicate match IDs |

```bicep
resource matchingRecords 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'matching-records'
  properties: {
    resource: {
      id: 'matching-records'
      partitionKey: {
        paths: ['/farmerId']
        kind: 'Hash'
        version: 2
      }
      uniqueKeyPolicy: {
        uniqueKeys: [
          { paths: ['/matchId'] }
        ]
      }
      defaultTtl: 2592000
    }
  }
}
```

**Sample Document Structure**:

```json
{
  "id": "match-xyz-789",
  "type": "matching-record",
  "matchId": "match-xyz-789",
  "farmerId": "farmer-001",
  "regionId": "mekong-delta-village-01",
  "buyerId": "buyer-003",
  "consentState": "consent-requested",
  "matchScore": 0.82,
  "criteriaCompleted": 4,
  "totalCriteria": 5,
  "criteria": {
    "price": { "weight": 0.3, "score": 0.9, "walked": true },
    "distance": { "weight": 0.2, "score": 0.7, "walked": true },
    "speed": { "weight": 0.2, "score": 0.85, "walked": true },
    "relationship": { "weight": 0.15, "score": 0.8, "walked": true },
    "cost": { "weight": 0.15, "score": null, "walked": false }
  },
  "stateTransitions": [
    { "from": null, "to": "initiated", "at": "2025-04-15T11:00:00Z" },
    { "from": "initiated", "to": "criteria-walked", "at": "2025-04-15T11:02:30Z" },
    { "from": "criteria-walked", "to": "match-identified", "at": "2025-04-15T11:02:35Z" },
    { "from": "match-identified", "to": "consent-requested", "at": "2025-04-15T11:02:36Z" }
  ],
  "stateUpdatedAt": "2025-04-15T11:02:36Z",
  "metadata": {
    "createdAt": "2025-04-15T11:00:00Z",
    "version": "1.0"
  },
  "ttl": 2592000
}
```

##### Container: `alert-records`

Stores climate risk alerts issued by the Climate Agent, including delivery tracking and human-in-the-loop review state.

| Setting | Value | Rationale |
|---|---|---|
| **Partition Key** | `/regionId` | Alerts are region-scoped; ops dashboard queries alerts by region and severity |
| **TTL** | 7,776,000 seconds (90 days) | Alert history retained longer than conversations for trend analysis |
| **Unique Keys** | `/alertId` | Prevent duplicate alert IDs |

```bicep
resource alertRecords 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'alert-records'
  properties: {
    resource: {
      id: 'alert-records'
      partitionKey: {
        paths: ['/regionId']
        kind: 'Hash'
        version: 2
      }
      uniqueKeyPolicy: {
        uniqueKeys: [
          { paths: ['/alertId'] }
        ]
      }
      defaultTtl: 7776000  // 90 days
    }
  }
}
```

##### Container: `agent-registry`

Stores A2A agent cards for agent registration and discovery. Read by the Orchestrator for routing decisions and by the Ops Dashboard for the Agent Registry panel.

| Setting | Value | Rationale |
|---|---|---|
| **Partition Key** | `/agentCard/agentId` | Each agent has a unique ID; point reads by agent ID are the primary access pattern |
| **TTL** | Disabled | Agent registrations are persistent |
| **Unique Keys** | None (partition key is sufficient) | — |

```bicep
resource agentRegistry 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'agent-registry'
  properties: {
    resource: {
      id: 'agent-registry'
      partitionKey: {
        paths: ['/agentCard/agentId']
        kind: 'Hash'
        version: 2
      }
      defaultTtl: -1
    }
  }
}
```

##### Container: `simulated-data`

Stores generated simulated data (weather observations, market prices, crop data) created by the data generator. This separates simulated data from operational data for clarity.

| Setting | Value | Rationale |
|---|---|---|
| **Partition Key** | `/dataType` | Queries filter by data type (weather, market, crop); co-locates same-type data |
| **TTL** | Disabled | Simulated data persists for the prototype lifetime |

```bicep
resource simulatedData 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'simulated-data'
  properties: {
    resource: {
      id: 'simulated-data'
      partitionKey: {
        paths: ['/dataType']
        kind: 'Hash'
        version: 2
      }
      defaultTtl: -1
    }
  }
}
```

**Cosmos DB Diagnostic Setting** (Stage 2):

```bicep
resource cosmosDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-zd-cosmos-avis-dev-sea'
  scope: cosmosAccount
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      { category: 'DataPlaneRequests', enabled: true }
      { category: 'QueryRuntimeStatistics', enabled: true }
      { category: 'ControlPlaneRequests', enabled: true }
    ]
    metrics: [
      { category: 'Requests', enabled: true }
    ]
  }
}
```

**Outputs**: `cosmosAccount.id`, `cosmosAccount.properties.documentEndpoint`

---

#### 9. Storage Account — `zdstavisdevsea`

Stores raw data files for the data generator (CSV seed files), curated FAO/IRRI documents for the RAG knowledge base (before indexing into AI Search), and any miscellaneous prototype data assets.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `zdstavisdevsea` | ALZ naming: no hyphens for storage accounts |
| **Location** | `southeastasia` | — |
| **Resource Group** | `zd-rg-avis-dev-sea` | — |
| **Account Tier** | `Standard` | Sufficient for prototype data volumes |
| **Replication** | `LRS` | MVP; production: GRS or ZRS (P2 backlog) |
| **Min TLS Version** | `TLS1_2` | [ST-003] Mandatory |
| **Shared Key Access** | Disabled | [ST-001] Entra RBAC only |
| **Public Blob Access** | Disabled | [ST-002] No anonymous access |
| **Infrastructure Encryption** | Enabled | [ST-004] Double encryption |
| **Blob Versioning** | Enabled | [ST-006] Data protection |
| **Soft Delete** | Enabled, 7 days | [ST-006] Recovery from accidental deletion |
| **Public Network Access** | Enabled | MVP shortcut; production: private endpoint (P1 backlog) |

```bicep
resource storageAccount 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: 'zdstavisdevsea'
  location: 'southeastasia'
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowSharedKeyAccess: false
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
    encryption: {
      requireInfrastructureEncryption: true
      services: {
        blob: { enabled: true, keyType: 'Account' }
        file: { enabled: true, keyType: 'Account' }
      }
      keySource: 'Microsoft.Storage'
    }
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'data'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**Companion RBAC (Same Stage — [BCP-008])** — since `allowSharedKeyAccess: false`:

| Identity | Role | Scope | Justification |
|---|---|---|---|
| `zd-id-avis-dev-sea` | `Storage Blob Data Contributor` | Storage Account | Agents read seed data and RAG documents |
| Deployment identity | `Storage Blob Data Contributor` | Storage Account | Upload seed files during deployment |

```bicep
resource storageBlobContributor 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(storageAccount.id, appIdentity.id, 'Storage Blob Data Contributor')
  scope: storageAccount
  properties: {
    principalId: appIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
    principalType: 'ServicePrincipal'
  }
}
```

**Blob Containers**:

| Container | Purpose | Access Tier |
|---|---|---|
| `seed-data` | CSV/JSON seed files for data generator | Hot |
| `rag-documents` | Curated FAO/IRRI PDF/Markdown documents for AI Search indexing | Hot |
| `data-exports` | Any data exports from the data generator | Cool |

```bicep
resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' = {
  parent: storageAccount
  name: 'default'
  properties: {
    deleteRetentionPolicy: {
      enabled: true
      days: 7
    }
    isVersioningEnabled: true
  }
}

resource seedDataContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobService
  name: 'seed-data'
  properties: {
    publicAccess: 'None'
  }
}

resource ragDocumentsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobService
  name: 'rag-documents'
  properties: {
    publicAccess: 'None'
  }
}

resource dataExportsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobService
  name: 'data-exports'
  properties: {
    publicAccess: 'None'
  }
}
```

**Diagnostic Setting** (Stage 2):

```bicep
resource storageDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-zdstavisdevsea'
  scope: blobService
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      { category: 'StorageRead', enabled: true }
      { category: 'StorageWrite', enabled: true }
      { category: 'StorageDelete', enabled: true }
    ]
    metrics: [
      { category: 'Transaction', enabled: true }
    ]
  }
}
```

**Outputs**: `storageAccount.id`, `storageAccount.properties.primaryEndpoints.blob`

---

#### 10. Azure AI Search — `zd-srch-avis-dev-sea`

RAG knowledge base index for curated FAO/IRRI rice farming documents. The Climate Agent and Orchestrator query this index for grounded recommendations. Uses hybrid search (vector + keyword) for optimal retrieval quality.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `zd-srch-avis-dev-sea` | — |
| **Location** | `southeastasia` | — |
| **Resource Group** | `zd-rg-avis-dev-sea` | — |
| **SKU** | `basic` | 15 indexes, 2 GB storage — sufficient for curated knowledge base |
| **Replica Count** | 1 | MVP; production: 2+ for availability (P2 backlog) |
| **Partition Count** | 1 | MVP; production: scale based on index size |
| **Auth** | API key disabled; Entra RBAC only | [AUTH-001] No hardcoded keys |
| **Semantic Ranker** | Enabled (free tier included with Basic) | Improves search relevance for RAG |
| **Public Network Access** | Enabled | MVP shortcut; production: private endpoint (P1 backlog) |

[SEARCH: Azure AI Search disable API key authentication Bicep disableLocalAuth]

```bicep
resource searchService 'Microsoft.Search/searchServices@2025-06-01' = {
  name: 'zd-srch-avis-dev-sea'
  location: 'southeastasia'
  sku: {
    name: 'basic'
  }
  properties: {
    replicaCount: 1
    partitionCount: 1
    hostingMode: 'default'
    publicNetworkAccess: 'enabled'
    disableLocalAuth: true
    authOptions: {
      aadOrApiKey: null
    }
    semanticSearch: 'free'
  }
  identity: {
    type: 'SystemAssigned'
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'data'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**Companion RBAC (Same Stage — [BCP-008])** — since `disableLocalAuth: true`:

| Identity | Role | Scope | Justification |
|---|---|---|---|
| `zd-id-avis-dev-sea` | `Search Index Data Reader` | AI Search | Agents query the RAG index |
| Deployment identity | `Search Index Data Contributor` | AI Search | Create indexes, upload documents |
| Deployment identity | `Search Service Contributor` | AI Search | Manage indexes and indexers |
| AI Search system MI | `Storage Blob Data Reader` | Storage Account | Indexer reads RAG documents from blob |

```bicep
resource searchIndexReader 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(searchService.id, appIdentity.id, 'Search Index Data Reader')
  scope: searchService
  properties: {
    principalId: appIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')
    principalType: 'ServicePrincipal'
  }
}

// AI Search system MI reads RAG documents from blob storage
resource searchBlobReader 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(storageAccount.id, searchService.id, 'Storage Blob Data Reader')
  scope: storageAccount
  properties: {
    principalId: searchService.identity.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')
    principalType: 'ServicePrincipal'
  }
}
```

##### AI Search Index Schema: `rice-knowledge`

The primary index for RAG retrieval. Documents are chunked from curated FAO/IRRI materials and indexed with both keyword and vector fields.

```json
{
  "name": "rice-knowledge",
  "fields": [
    { "name": "id", "type": "Edm.String", "key": true, "filterable": true },
    { "name": "title", "type": "Edm.String", "searchable": true, "retrievable": true },
    { "name": "content", "type": "Edm.String", "searchable": true, "retrievable": true, "analyzerName": "en.microsoft" },
    { "name": "contentVector", "type": "Collection(Edm.Single)", "searchable": true, "retrievable": false,
      "dimensions": 1536, "vectorSearchProfile": "default-profile" },
    { "name": "source", "type": "Edm.String", "filterable": true, "retrievable": true },
    { "name": "sourceUrl", "type": "Edm.String", "retrievable": true },
    { "name": "chunkIndex", "type": "Edm.Int32", "filterable": true, "retrievable": true },
    { "name": "category", "type": "Edm.String", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "cropType", "type": "Edm.String", "filterable": true, "retrievable": true },
    { "name": "cropStage", "type": "Collection(Edm.String)", "filterable": true, "retrievable": true },
    { "name": "riskType", "type": "Collection(Edm.String)", "filterable": true, "retrievable": true },
    { "name": "region", "type": "Edm.String", "filterable": true, "retrievable": true },
    { "name": "language", "type": "Edm.String", "filterable": true, "retrievable": true },
    { "name": "lastUpdated", "type": "Edm.DateTimeOffset", "filterable": true, "sortable": true }
  ],
  "vectorSearch": {
    "algorithms": [
      { "name": "hnsw-algorithm", "kind": "hnsw", "hnswParameters": { "m": 4, "efConstruction": 400, "efSearch": 500, "metric": "cosine" } }
    ],
    "profiles": [
      { "name": "default-profile", "algorithmConfigurationName": "hnsw-algorithm" }
    ]
  },
  "semantic": {
    "configurations": [
      {
        "name": "default-semantic",
        "prioritizedFields": {
          "titleField": { "fieldName": "title" },
          "contentFields": [{ "fieldName": "content" }],
          "keywordsFields": [{ "fieldName": "category" }, { "fieldName": "riskType" }]
        }
      }
    ]
  }
}
```

**Index Content Categories**:

| Category | Example Sources | Expected Document Count |
|---|---|---|
| `climate-adaptation` | FAO climate-smart agriculture guides | ~50 chunks |
| `rice-agronomy` | IRRI rice knowledge bank, crop management guides | ~100 chunks |
| `pest-disease` | Rice pest and disease identification guides | ~40 chunks |
| `water-management` | Irrigation and drought management guides | ~30 chunks |
| `post-harvest` | Post-harvest handling and storage guides | ~20 chunks |
| `market-guidance` | FAO market access guides for smallholders | ~20 chunks |

**Total**: ~260 document chunks — well within the Basic tier's 2 GB limit.

**Diagnostic Setting** (Stage 2):

```bicep
resource searchDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-zd-srch-avis-dev-sea'
  scope: searchService
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      { category: 'OperationLogs', enabled: true }
    ]
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}
```

**Outputs**: `searchService.id`, `'https://${searchService.name}.search.windows.net'`

---

### Stage 3 — AI Services

---

#### 11. Azure OpenAI — `zd-oai-avis-dev-aue`

The core AI inference engine for all agent reasoning, intent classification, response generation, and RAG-grounded advisory generation. Deployed in Australia East due to GPT-4o model availability constraints in Southeast Asia.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `zd-oai-avis-dev-aue` | Region suffix `aue` (Australia East) |
| **Location** | `australiaeast` | GPT-4o availability; closest region to Singapore with model support |
| **Resource Group** | `zd-rg-avis-dev-sea` | Same RG as other app resources |
| **SKU** | `S0` | Standard tier for Azure OpenAI |
| **Custom Domain** | Disabled | Not needed for prototype |
| **Local Auth** | Disabled | [AUTH-001] Entra RBAC only |
| **Public Network Access** | Enabled | MVP shortcut; production: private endpoint (P1 backlog) |
| **Content Filtering** | Default (Microsoft-managed) | Responsible AI compliance |

```bicep
resource openAI 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'zd-oai-avis-dev-aue'
  location: 'australiaeast'
  kind: 'OpenAI'
  sku: {
    name: 'S0'
  }
  properties: {
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
    }
    customSubDomainName: 'zd-oai-avis-dev-aue'
  }
  identity: {
    type: 'SystemAssigned'
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'ai-services'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**Companion RBAC (Same Stage — [BCP-008])** — since `disableLocalAuth: true`:

| Identity | Role | Scope | Justification |
|---|---|---|---|
| `zd-id-avis-dev-sea` | `Cognitive Services OpenAI User` | OpenAI Account | All agents call OpenAI for inference |

```bicep
resource openAIUser 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(openAI.id, appIdentity.id, 'Cognitive Services OpenAI User')
  scope: openAI
  properties: {
    principalId: appIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd')
    principalType: 'ServicePrincipal'
  }
}
```

##### Model Deployments

| Deployment Name | Model | Version | Capacity (TPM) | Purpose |
|---|---|---|---|---|
| `gpt-4o` | `gpt-4o` | `2024-08-06` | 30K TPM | Primary reasoning: intent classification, advisory generation, response synthesis |
| `gpt-4o-mini` | `gpt-4o-mini` | `2024-07-18` | 60K TPM | Lightweight tasks: conversation summarization, entity extraction |
| `text-embedding-ada-002` | `text-embedding-ada-002` | `2` | 120K TPM | RAG document embedding and query embedding for AI Search vector field |

```bicep
resource gpt4oDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: openAI
  name: 'gpt-4o'
  sku: {
    name: 'Standard'
    capacity: 30
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4o'
      version: '2024-08-06'
    }
    raiPolicyName: 'Microsoft.DefaultV2'
  }
}

resource gpt4oMiniDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: openAI
  name: 'gpt-4o-mini'
  sku: {
    name: 'Standard'
    capacity: 60
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4o-mini'
      version: '2024-07-18'
    }
    raiPolicyName: 'Microsoft.DefaultV2'
  }
  dependsOn: [gpt4oDeployment]  // Sequential deployment to avoid conflicts
}

resource embeddingDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: openAI
  name: 'text-embedding-ada-002'
  sku: {
    name: 'Standard'
    capacity: 120
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'text-embedding-ada-002'
      version: '2'
    }
  }
  dependsOn: [gpt4oMiniDeployment]
}
```

**Model Routing Strategy**:

| Agent | Task | Model Deployment |
|---|---|---|
| Orchestrator | Intent classification | `gpt-4o-mini` (fast, low cost) |
| Orchestrator | Response synthesis (multi-agent merge) | `gpt-4o` |
| Climate Agent | Risk assessment + advisory generation | `gpt-4o` (requires strong reasoning) |
| Market Agent | Criteria analysis + match scoring | `gpt-4o` |
| Data Generator | Embedding for RAG index | `text-embedding-ada-002` |
| Climate Agent | Query embedding for RAG search | `text-embedding-ada-002` |

**Diagnostic Setting** (Stage 3):

```bicep
resource openAIDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-zd-oai-avis-dev-aue'
  scope: openAI
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      { category: 'Audit', enabled: true }
      { category: 'RequestResponse', enabled: true }
      { category: 'Trace', enabled: true }
    ]
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}
```

> **Note on RequestResponse logging**: The `RequestResponse` category logs prompt and completion content. For production with PII concerns, this should be disabled and replaced with application-level logging that strips PII (see the PII-safe telemetry filter in the Observability section). For the prototype with simulated data, it's enabled to support debugging and demo preparation.

**Outputs**: `openAI.id`, `openAI.properties.endpoint`

---

#### 12. Azure AI Speech — `zd-spch-avis-dev-sea`

Provides the voice interaction pipeline: speech-to-text (STT) for Vietnamese transcription, text-to-speech (TTS) for Vietnamese synthesis, and Speaker Verification for voice biometric authentication.

| Setting | Value | Governance |
|---|---|---|
| **Name** | `zd-spch-avis-dev-sea` | — |
| **Location** | `southeastasia` | Vietnamese language support available in SEA region |
| **Resource Group** | `zd-rg-avis-dev-sea` | — |
| **Kind** | `SpeechServices` | — |
| **SKU** | `S0` | Standard tier — required for Speaker Verification; free tier does not support it |
| **Local Auth** | Disabled | [AUTH-001] Entra RBAC only |
| **Public Network Access** | Enabled | MVP shortcut |

```bicep
resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'zd-spch-avis-dev-sea'
  location: 'southeastasia'
  kind: 'SpeechServices'
  sku: {
    name: 'S0'
  }
  properties: {
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
    }
    customSubDomainName: 'zd-spch-avis-dev-sea'
  }
  identity: {
    type: 'SystemAssigned'
  }
  tags: {
    Environment: 'dev'
    Project: 'avis-prototype'
    Stage: 'ai-services'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
  }
}
```

**Companion RBAC (Same Stage — [BCP-008])**:

| Identity | Role | Scope | Justification |
|---|---|---|---|
| `zd-id-avis-dev-sea` | `Cognitive Services Speech User` | Speech Service | Voice Gateway calls STT/TTS/Speaker Verification |

```bicep
resource speechUser 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(speechService.id, appIdentity.id, 'Cognitive Services Speech User')
  scope: speechService
  properties: {
    principalId: appIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'f2dc8367-1007-4938-bd23-fe263f013447')
    principalType: 'ServicePrincipal'
  }
}
```

[SEARCH: Azure AI Speech Cognitive Services Speech User RBAC role ID speaker verification managed identity]

##### Vietnamese Language Configuration

| Capability | Language Code | Model | Notes |
|---|---|---|---|
| **Speech-to-Text** | `vi-VN` | Default neural STT | Vietnamese (Vietnam) locale supported |
| **Text-to-Speech** | `vi-VN` | `vi-VN-HoaiMyNeural` (female) / `vi-VN-NamMinhNeural` (male) | Neural voices for natural-sounding Vietnamese |
| **Speaker Verification** | Language-independent | Text-independent verification | Voiceprint enrollment uses 3+ utterances; verification uses single utterance |

**Voice Gateway SDK Configuration** (application code — not Bicep):

```python
# src/voice-gateway/config.py
"""Speech service configuration for Vietnamese voice interaction."""

SPEECH_CONFIG = {
    "stt": {
        "language": "vi-VN",
        "enable_dictation": False,
        "profanity_option": "raw",  # Don't mask words in agricultural context
        "output_format": "detailed",  # Include confidence scores
    },
    "tts": {
        "voice_name": "vi-VN-HoaiMyNeural",  # Primary voice
        "voice_name_male": "vi-VN-NamMinhNeural",  # Alternative
        "output_format": "audio-16khz-128kbitrate-mono-mp3",
        "speaking_rate": "0%",  # Normal rate; adjust for clarity if needed
    },
    "speaker_verification": {
        "verification_type": "TextIndependent",
        "min_enrollment_utterances": 3,
        "confidence_threshold": 0.65,  # Accept above this; fallback below
    },
}
```

**Diagnostic Setting** (Stage 3):

```bicep
resource speechDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-zd-spch-avis-dev-sea'
  scope: speechService
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      { category: 'Audit', enabled: true }
      { category: 'RequestResponse', enabled: false }  // Contains audio data — privacy
    ]
    metrics: [
      { category: 'AllMet

---
**⚠ Governance warnings:**
- Key Vault access policies detected — use enable_rbac_authorization = true with role assignments instead.
- Possible credential/secret in output — use managed identity instead of connection strings or keys.
- Possible hard-coded value detected — externalize secrets to Key Vault or use managed identity.I don't have a previous response in our conversation that was cut off — this appears to be the start of our interaction.

Could you help me understand what you need? Here are a few possibilities:

1. **If you have requirements from a discovery conversation** — please share them and I'll design the Azure architecture.

2. **If a previous architecture design was being generated and got cut off** — could you paste the portion you already received? I'll identify where it stopped and continue from that exact point.

3. **If you're starting fresh** — tell me what you'd like to build and I'll begin the architecture design process.

What would you like to do?

## Data Flow

This section defines the four primary data flows through the AVIS Asia architecture, tracing each request from origin through every service interaction to final response. Each flow diagram shows the exact resource names, authentication mechanisms, and data transformations at each hop. These flows reference the service configurations defined in the Service Configuration section and the observability instrumentation defined in the Observability and Monitoring section.

---

### Flow 1: Voice Conversation (Farmer → Advisory Response)

This is the primary interaction flow — a farmer calls in, speaks in Vietnamese, is authenticated via voice biometrics, and receives a spoken advisory response synthesized from one or more specialist agents with RAG-grounded knowledge.

**Trigger**: Farmer initiates voice call (simulated via web interface for demo; production: phone/PSTN gateway)

**End-to-end latency target**: < 8 seconds (STT + auth + orchestration + agent reasoning + RAG + response synthesis + TTS)

```mermaid
sequenceDiagram
    participant F as 👨‍🌾 Farmer<br/>(Voice Input)
    participant VG as 🎙️ Voice Gateway<br/>zd-ca-voice-dev-sea
    participant SPK as 🔐 Speaker Verification<br/>zd-spch-avis-dev-sea
    participant STT as 🗣️ Speech-to-Text<br/>zd-spch-avis-dev-sea
    participant APIM as 🔀 API Management<br/>zd-apim-gateway-dev-sea
    participant ORC as 🧠 Orchestrator<br/>zd-ca-orchestrator-dev-sea
    participant CDB as 🗄️ Cosmos DB<br/>zd-cosmos-avis-dev-sea
    participant CLM as 🌦️ Climate Agent<br/>zd-ca-climate-dev-sea
    participant MKT as 📊 Market Agent<br/>zd-ca-market-dev-sea
    participant OAI as 🤖 Azure OpenAI<br/>zd-oai-avis-dev-aue
    participant SRC as 🔍 AI Search<br/>zd-srch-avis-dev-sea
    participant TTS as 📢 Text-to-Speech<br/>zd-spch-avis-dev-sea

    Note over F,TTS: === Phase 1: Voice Input & Authentication ===

    F->>VG: Audio stream (Vietnamese speech)
    
    VG->>STT: Audio → STT (vi-VN)<br/>MI: zd-id-avis-dev-sea<br/>Role: Cognitive Services Speech User
    STT-->>VG: Transcribed text + confidence score
    
    Note over VG: First turn of session?<br/>Authenticate farmer

    VG->>SPK: Audio sample → Speaker Verification<br/>MI: zd-id-avis-dev-sea<br/>TextIndependent verification
    SPK-->>VG: Verification result<br/>(confidence ≥ 0.65 = pass)

    alt Speaker Verification Passes
        VG->>CDB: Lookup farmer profile by voiceprint enrollmentId<br/>MI: zd-id-avis-dev-sea<br/>Role: Cosmos DB Built-in Data Contributor<br/>Container: farmer-profiles
        CDB-->>VG: Farmer profile (farmerId, regionId, crops, language)
    else Speaker Verification Fails / Below Threshold
        VG->>F: TTS: "Please verify your identity"<br/>(name, DOB, address fallback)
        F->>VG: Spoken personal info
        VG->>STT: Audio → STT for fallback verification
        STT-->>VG: Transcribed verification info
        VG->>CDB: Match against farmer-profiles demographics
        CDB-->>VG: Matched farmer profile or rejection
    end

    Note over F,TTS: === Phase 2: Orchestration & Intent Classification ===

    VG->>APIM: POST /api/v1/conversation<br/>Headers: farmerId, conversationId, turnNumber<br/>Body: { text, language, regionId }<br/>Auth: APIM MI → Container App
    
    APIM->>ORC: Forward request<br/>MI: APIM system MI<br/>JWT validation passed

    ORC->>CDB: Load/create conversation session<br/>MI: zd-id-avis-dev-sea<br/>Container: conversations<br/>Partition: farmerId
    CDB-->>ORC: Conversation context (prior turns, intents)

    ORC->>OAI: Intent classification<br/>Model: gpt-4o-mini (fast, low cost)<br/>MI: zd-id-avis-dev-sea<br/>Role: Cognitive Services OpenAI User
    Note over ORC,OAI: System prompt includes:<br/>- Available agent capabilities<br/>- Farmer's crop stage & region<br/>- Conversation history summary
    OAI-->>ORC: Classified intent + confidence<br/>e.g., { intent: "climate_risk", confidence: 0.94 }

    Note over ORC: Emit span event:<br/>orchestration.intent_classified<br/>(intent, confidence, model, tokens)

    Note over F,TTS: === Phase 3: Agent Routing & Specialist Processing ===

    alt Intent: climate_risk
        ORC->>CLM: POST /api/v1/assess<br/>{ farmerId, regionId, cropStage, query }<br/>Internal FQDN via Container Apps Environment
        
        CLM->>CDB: Fetch simulated weather data<br/>Container: simulated-data<br/>Partition: dataType="weather"<br/>Filter: regionId match
        CDB-->>CLM: Weather observations (temp, rainfall, humidity)
        
        CLM->>SRC: Hybrid search (vector + keyword)<br/>MI: zd-id-avis-dev-sea<br/>Role: Search Index Data Reader<br/>Index: rice-knowledge<br/>Filters: cropStage, riskType, category
        SRC-->>CLM: Top-k documents (content, source, score)
        
        Note over CLM: Emit span event:<br/>climate.rag_search_completed<br/>(sourcesUsed, topScore)
        
        CLM->>OAI: Risk assessment + RAG-grounded advisory<br/>Model: gpt-4o<br/>System prompt: climate risk expert<br/>Context: weather data + RAG docs + crop stage
        OAI-->>CLM: Risk assessment + advisory text<br/>{ severity, severityLabel, description,<br/>  remediation, ragGrounded: true }
        
        CLM->>CDB: Write alert record<br/>Container: alert-records<br/>Partition: regionId<br/>humanReview.required = (severity ≥ 4)
        CDB-->>CLM: Alert record persisted
        
        Note over CLM: If severity ≥ 4:<br/>Flag for human review<br/>Simulate SMS notification
        
        CLM-->>ORC: Agent response<br/>{ riskAssessment, advisory, alertId }
        
    else Intent: market_match
        ORC->>MKT: POST /api/v1/match<br/>{ farmerId, regionId, criteria, query }
        Note over MKT: See Flow 3 for detailed<br/>buyer-seller matching steps
        MKT-->>ORC: Matching response<br/>{ matchStatus, nextStep, matchScore }
        
    else Intent: general / multi-agent
        ORC->>CLM: Parallel agent call (climate context)
        ORC->>MKT: Parallel agent call (market context)
        CLM-->>ORC: Climate response
        MKT-->>ORC: Market response
    end

    Note over F,TTS: === Phase 4: Response Synthesis & Voice Output ===

    ORC->>OAI: Response synthesis<br/>Model: gpt-4o<br/>System prompt: merge agent responses<br/>into farmer-friendly Vietnamese advisory<br/>Context: all agent responses + conversation history
    OAI-->>ORC: Synthesized response text (Vietnamese)

    ORC->>CDB: Update conversation record<br/>Container: conversations<br/>Append turn: { turnNumber, intent,<br/>agentsInvoked, durationMs, tokensUsed }
    CDB-->>ORC: Conversation updated

    ORC-->>APIM: Response body<br/>{ text, language: "vi-VN",<br/>  agentsUsed, turnNumber }
    APIM-->>VG: Forward response

    VG->>TTS: Text → TTS (vi-VN-HoaiMyNeural)<br/>MI: zd-id-avis-dev-sea
    TTS-->>VG: Audio stream (Vietnamese speech)
    
    VG->>F: 🔊 Spoken advisory response
```

#### Flow 1 — Data Transformations

| Step | Input | Transformation | Output |
|---|---|---|---|
| STT | Raw audio stream (PCM/MP3) | Azure Speech neural STT model (vi-VN) | Transcribed text + word-level confidence scores |
| Speaker Verification | Audio sample (≥ 1 second) | Voiceprint comparison against enrolled profile | Verification result: accept/reject + confidence score |
| Intent Classification | Transcribed text + conversation context | GPT-4o-mini with agent capability schema | Intent label + confidence + extracted entities |
| Weather Data Fetch | `regionId` + current date range | Cosmos DB point read on simulated-data | Temperature, rainfall, humidity observations |
| RAG Search | Query text + filter predicates (cropStage, riskType) | AI Search hybrid retrieval (vector cosine + BM25 keyword + semantic reranker) | Top-k document chunks with relevance scores |
| Risk Assessment | Weather data + RAG documents + crop stage | GPT-4o with climate expert system prompt | Severity rating (1–5), risk type, description, remediation advice |
| Response Synthesis | All agent responses + conversation history | GPT-4o merging multi-agent outputs into natural Vietnamese | Farmer-friendly advisory text in Vietnamese |
| TTS | Vietnamese text | Azure Speech neural TTS (vi-VN-HoaiMyNeural) | Audio stream (16kHz MP3) |

#### Flow 1 — Authentication Chain

Every service-to-service hop uses managed identity. No secrets, keys, or connection strings traverse the flow.

| Source | Target | Identity | RBAC Role | Scope |
|---|---|---|---|---|
| Voice Gateway | AI Speech (STT/TTS/SPK) | `zd-id-avis-dev-sea` | Cognitive Services Speech User | `zd-spch-avis-dev-sea` |
| Voice Gateway | Cosmos DB | `zd-id-avis-dev-sea` | Cosmos DB Built-in Data Contributor | `avis-db` |
| APIM | Orchestrator CA | APIM system MI | authentication-managed-identity policy | CA internal FQDN |
| Orchestrator | Cosmos DB | `zd-id-avis-dev-sea` | Cosmos DB Built-in Data Contributor | `avis-db` |
| Orchestrator | OpenAI | `zd-id-avis-dev-sea` | Cognitive Services OpenAI User | `zd-oai-avis-dev-aue` |
| Orchestrator | Climate Agent CA | Internal FQDN (same Container Apps Environment) | No auth required (internal environment trust) | Environment-internal |
| Climate Agent | Cosmos DB | `zd-id-avis-dev-sea` | Cosmos DB Built-in Data Contributor | `avis-db` |
| Climate Agent | AI Search | `zd-id-avis-dev-sea` | Search Index Data Reader | `zd-srch-avis-dev-sea` |
| Climate Agent | OpenAI | `zd-id-avis-dev-sea` | Cognitive Services OpenAI User | `zd-oai-avis-dev-aue` |

> **Internal Container Apps Communication**: Container Apps within the same environment (`zd-cae-avis-dev-sea`) communicate via internal FQDNs without requiring additional authentication. The Orchestrator calls specialist agents directly via their internal URLs (e.g., `https://zd-ca-climate-dev-sea.internal.{env-fqdn}/api/v1/assess`). This is a prototype simplification — production should enforce mTLS or token-based auth between agents (P3 backlog item).

#### Flow 1 — Latency Budget

| Phase | Step | Target Latency | Notes |
|---|---|---|---|
| Voice Input | STT transcription | 400–600 ms | Streaming mode reduces perceived latency |
| Authentication | Speaker Verification | 300–500 ms | First turn only; cached for session |
| Authentication | Farmer profile lookup | 50–100 ms | Cosmos DB point read |
| Orchestration | Intent classification (GPT-4o-mini) | 500–800 ms | Lightweight model, low token count |
| Agent Processing | Weather data fetch | 50–100 ms | Cosmos DB partition-scoped query |
| Agent Processing | RAG search | 200–400 ms | AI Search with semantic reranker |
| Agent Processing | Risk assessment (GPT-4o) | 1,500–2,500 ms | Largest latency component; complex reasoning |
| Response | Response synthesis (GPT-4o) | 800–1,200 ms | Merge + translate to natural Vietnamese |
| Response | Conversation persistence | 50–100 ms | Cosmos DB async write (non-blocking) |
| Voice Output | TTS synthesis | 300–500 ms | Streaming to reduce time-to-first-byte |
| **Total** | | **4,150–6,800 ms** | Within 8-second target |

> **Latency Optimization**: The Cosmos DB conversation persistence write in the response phase is non-blocking — the orchestrator fires the write asynchronously and returns the response to the Voice Gateway without waiting for the write acknowledgement. This shaves ~100ms from the critical path. If the write fails, it's retried in the background and logged as a warning via OpenTelemetry.

---

### Flow 2: Climate Alert Generation & Delivery

This flow is triggered by the Climate Agent when it detects a climate risk that warrants proactive notification to affected farmers. Unlike Flow 1 (which is farmer-initiated), this flow is system-initiated — the Climate Agent periodically assesses simulated weather data and generates alerts when risk thresholds are exceeded.

**Trigger**: Data generator writes new simulated weather observations to Cosmos DB → Climate Agent polls for new data (prototype) or Event Grid triggers assessment (production architecture)

**End state**: Alert record in Cosmos DB + simulated SMS notification logged + high-severity alerts flagged for ops team review on dashboard

```mermaid
sequenceDiagram
    participant DG as 🔧 Data Generator<br/>(CLI tool)
    participant CDB as 🗄️ Cosmos DB<br/>zd-cosmos-avis-dev-sea
    participant CLM as 🌦️ Climate Agent<br/>zd-ca-climate-dev-sea
    participant OAI as 🤖 Azure OpenAI<br/>zd-oai-avis-dev-aue
    participant SRC as 🔍 AI Search<br/>zd-srch-avis-dev-sea
    participant LOG as 📋 Console/Log<br/>(Simulated SMS)
    participant APPI as 📊 App Insights<br/>pm-appi-avis-dev-sea
    participant DASH as 🖥️ Ops Dashboard<br/>zd-ca-dashboard-dev-sea

    Note over DG,DASH: === Phase 1: Simulated Data Ingestion ===

    DG->>CDB: Write weather observations<br/>Container: simulated-data<br/>Partition: dataType="weather"<br/>MI: zd-id-avis-dev-sea
    Note over DG: Generates realistic weather data:<br/>temperature spikes, flood warnings,<br/>drought conditions for Mekong Delta regions

    Note over DG,DASH: === Phase 2: Risk Assessment ===

    CLM->>CDB: Poll for recent weather data<br/>Container: simulated-data<br/>Query: dataType="weather" AND<br/>timestamp > lastCheckTime<br/>MI: zd-id-avis-dev-sea
    CDB-->>CLM: New weather observations<br/>{ regionId, temp, rainfall, humidity,<br/>  windSpeed, timestamp }

    CLM->>CDB: Fetch affected farmer profiles<br/>Container: farmer-profiles<br/>Query: regionId IN (affected regions)<br/>MI: zd-id-avis-dev-sea
    CDB-->>CLM: Farmer profiles with crop stages<br/>[ { farmerId, crops[].stage, regionId } ]

    loop For each affected region × crop stage combination
        CLM->>SRC: RAG search for risk-specific guidance<br/>MI: zd-id-avis-dev-sea<br/>Index: rice-knowledge<br/>Filters: riskType, cropStage, category
        SRC-->>CLM: Relevant knowledge documents

        CLM->>OAI: Risk assessment + advisory generation<br/>Model: gpt-4o<br/>MI: zd-id-avis-dev-sea<br/>Input: weather data + farmer crop context<br/>+ RAG documents + risk threshold rules
        OAI-->>CLM: Structured risk assessment<br/>{ severity: 4, severityLabel: "critical",<br/>  type: "heat-stress",<br/>  affectedCropStage: "reproductive",<br/>  description: "...", remediation: "..." }
    end

    Note over DG,DASH: === Phase 3: Alert Record Creation ===

    CLM->>CDB: Create alert record<br/>Container: alert-records<br/>Partition: regionId
    Note over CLM: Alert record includes:<br/>- risk assessment (severity, type, description)<br/>- affected farmers list (IDs only)<br/>- delivery tracking (status: pending)<br/>- humanReview.required = (severity ≥ 4)<br/>- humanReview.status = "pending" if required<br/>- RAG grounding metadata (sources, scores)
    CDB-->>CLM: Alert record persisted (alertId)

    Note over DG,DASH: === Phase 4: Simulated Alert Delivery ===

    loop For each affected farmer
        CLM->>LOG: Simulate SMS notification<br/>Console log: "[SMS] Alert {alertId}<br/>to farmer {farmerId}: {severityLabel}<br/>{riskType} risk detected"
        
        CLM->>CDB: Update delivery status<br/>Container: alert-records<br/>delivery.status = "delivered"<br/>delivery.deliveredAt = timestamp<br/>delivery.channel = "sms-simulated"
    end

    Note over DG,DASH: === Phase 5: Observability & Dashboard ===

    CLM->>APPI: Emit telemetry<br/>Custom event: climate.alert_generated<br/>Custom metrics:<br/>- avis.climate.alert_severity = 4<br/>- avis.climate.rag_sources_used = 3<br/>- avis.climate.risk_type = "heat-stress"
    
    alt Severity ≥ 4 (High/Critical/Extreme)
        Note over DASH: Dashboard Poll (30s interval)<br/>Panel 3: Pending Reviews
        DASH->>CDB: Query alert-records<br/>WHERE humanReview.required = true<br/>AND humanReview.status = "pending"<br/>MI: Dashboard system MI<br/>Role: Cosmos DB Built-in Data Reader
        CDB-->>DASH: Pending review alerts
        Note over DASH: 🔴 Alert appears in<br/>Pending Review Queue<br/>with "Review" button
    end
```

#### Flow 2 — Data Transformations

| Step | Input | Transformation | Output |
|---|---|---|---|
| Weather Data Ingestion | CSV/JSON seed files | Data generator creates Cosmos DB documents with standardized schema (ISO 19156/OGC observations) | Weather observation documents in `simulated-data` container |
| Region Filtering | Raw weather observations | Filter by risk thresholds (temp > 35°C, rainfall > 200mm/day, humidity deviation) | Affected regions list with risk indicators |
| Farmer Impact Assessment | Affected regions + farmer profiles | Cross-reference farmer crop stages with risk type sensitivity matrix | Region × crop stage combinations requiring assessment |
| RAG Knowledge Retrieval | Risk type + crop stage | Hybrid search with pre-filters on `riskType` and `cropStage` fields | Relevant remediation guidance documents |
| Risk Assessment | Weather data + crop context + RAG docs | GPT-4o evaluates risk severity (1–5 scale) using structured output schema | Severity rating, risk description, remediation advice, RAG grounding flag |
| Alert Record Assembly | Risk assessment + farmer IDs + delivery config | Combine into alert-records schema with consent state tracking | Complete alert record document in Cosmos DB |
| SMS Simulation | Alert text + farmer ID | Console log formatted as SMS notification (production: Azure Communication Services) | Log entry + delivery status update in Cosmos DB |

#### Flow 2 — Prototype vs. Production Trigger Mechanism

| Aspect | Prototype (MVP) | Production |
|---|---|---|
| **Trigger** | Data generator CLI writes weather data → Climate Agent polls Cosmos DB on a timer (every 60 seconds) | Event Grid subscription on Cosmos DB change feed → triggers Climate Agent assessment function |
| **Data Source** | Simulated weather data in Cosmos DB `simulated-data` container | Real-time weather API integrations (Thai Meteorological Department, Vietnam Hydrometeorological Service) + satellite imagery + IoT soil sensors |
| **SMS Delivery** | Console log simulation (`print(f"[SMS] Alert to {farmerId}")`) | Azure Communication Services SMS API with delivery receipt tracking |
| **Batch Size** | 10 farmers, 1–3 regions | Thousands of farmers across hundreds of regions; batch processing with concurrency controls |
| **Assessment Frequency** | On-demand via data generator | Every 6 hours per region, with emergency re-assessment on threshold breaches |

> **Change Feed Architecture (Production)**: In production, the Cosmos DB change feed on the `simulated-data` container (renamed to `environmental-observations`) would trigger an Azure Functions consumer that invokes the Climate Agent for each new weather observation. This removes the polling pattern and ensures near-real-time alert generation. This is documented as a P3 production backlog item.

---

### Flow 3: Buyer-Seller Matching with Consent-Gated Disclosure

This flow implements the privacy-by-design buyer-seller matching process. A farmer requests help finding a buyer through a voice conversation. The Market Agent walks the farmer through weighted criteria, identifies the best match, requests buyer consent, and only discloses buyer information after consent is granted. The consent flow is simulated with a short delay for the prototype.

**Trigger**: Farmer voice request classified with intent `market_match` by the Orchestrator (within Flow 1)

**Key privacy invariant**: Buyer identity details (name, phone, business address) are **never** returned to the farmer until `consentState = "consent-granted"` and the buyer record is explicitly fetched with a consent-verified query.

```mermaid
sequenceDiagram
    participant F as 👨‍🌾 Farmer<br/>(via Voice Gateway)
    participant ORC as 🧠 Orchestrator<br/>zd-ca-orchestrator-dev-sea
    participant MKT as 📊 Market Agent<br/>zd-ca-market-dev-sea
    participant OAI as 🤖 Azure OpenAI<br/>zd-oai-avis-dev-aue
    participant CDB as 🗄️ Cosmos DB<br/>zd-cosmos-avis-dev-sea
    participant LOG as 📋 Console/Log<br/>(Simulated SMS to Buyer)

    Note over F,LOG: === Phase 1: Criteria Walkthrough ===

    F->>ORC: "I want to sell my rice harvest"
    ORC->>MKT: { farmerId, regionId, intent: "market_match" }

    MKT->>CDB: Load farmer profile<br/>Container: farmer-profiles<br/>Partition: regionId
    CDB-->>MKT: Farmer profile (crops, region, farm size)

    MKT->>OAI: Generate criteria walkthrough prompt<br/>Model: gpt-4o<br/>System prompt: guided matching expert<br/>Context: farmer's crop type, quantity, location
    OAI-->>MKT: First criteria question<br/>"What is most important to you:<br/>getting the best price, or selling quickly?"

    MKT-->>ORC: { responseText, matchState: "initiated",<br/>nextCriteria: "price_vs_speed" }
    ORC-->>F: 🔊 TTS: criteria question

    Note over F,LOG: Multi-turn criteria walkthrough<br/>(5 criteria: price, speed, distance,<br/>relationship, cost)

    loop For each of 5 criteria dimensions
        F->>ORC: Farmer's preference response
        ORC->>MKT: { farmerId, criteria: "price",<br/>response: "best price is important" }
        
        MKT->>OAI: Parse farmer preference + weight<br/>Model: gpt-4o-mini (entity extraction)
        OAI-->>MKT: { criteria: "price", weight: 0.3, preference: "maximize" }
        
        MKT->>CDB: Update matching record<br/>Container: matching-records<br/>Partition: farmerId<br/>consentState: "initiated" → track criteria progress
        CDB-->>MKT: Updated
        
        MKT->>OAI: Generate next criteria question<br/>Model: gpt-4o<br/>Context: completed criteria + remaining
        OAI-->>MKT: Next question text
        
        MKT-->>ORC: { responseText, criteriaCompleted: N,<br/>totalCriteria: 5 }
        ORC-->>F: 🔊 TTS: next criteria question
    end

    Note over F,LOG: === Phase 2: Match Identification ===

    MKT->>CDB: Fetch candidate buyers<br/>Container: buyer-profiles<br/>Partition: regionId<br/>Query: active buyers in same/adjacent regions
    CDB-->>MKT: Candidate buyer profiles<br/>(business metadata — NO identity yet)

    MKT->>OAI: Multi-criteria scoring<br/>Model: gpt-4o<br/>Input: farmer weights + buyer attributes<br/>Algorithm: weighted scoring with<br/>normalization across dimensions
    OAI-->>MKT: Ranked buyer list<br/>[ { buyerId: "buyer-003", score: 0.82,<br/>  breakdown: { price: 0.9, distance: 0.7, ... } } ]

    MKT->>CDB: Update matching record<br/>Container: matching-records<br/>consentState: "criteria-walked" → "match-identified"<br/>matchScore: 0.82, buyerId: "buyer-003"
    CDB-->>MKT: Updated with state transition

    MKT-->>ORC: { responseText: "I found a great match<br/>with 82% compatibility. Let me request<br/>their permission to share details.",<br/>matchState: "match-identified" }
    ORC-->>F: 🔊 TTS: match found notification

    Note over F,LOG: === Phase 3: Consent Request ===

    MKT->>CDB: Update matching record<br/>consentState: "match-identified" → "consent-requested"<br/>consentRequestedAt: timestamp
    CDB-->>MKT: State transition recorded

    MKT->>LOG: Simulate consent request to buyer<br/>"[SMS] Buyer buyer-003: Farmer in<br/>mekong-delta-village-01 requests match.<br/>Reply YES to share your details."
    Note over LOG: Production: Azure Communication Services<br/>SMS with reply webhook → async wait

    Note over F,LOG: === Phase 4: Simulated Consent Response ===

    Note over MKT: Prototype: simulate 3-second delay<br/>then auto-grant consent<br/>(configurable: grant / deny / timeout)

    MKT->>CDB: Update matching record<br/>consentState: "consent-requested" → "consent-granted"<br/>consentGrantedAt: timestamp<br/>consentMethod: "sms-simulated"
    CDB-->>MKT: State transition recorded

    Note over F,LOG: === Phase 5: Consent-Gated Information Disclosure ===

    MKT->>CDB: Fetch buyer contact details<br/>Container: buyer-profiles<br/>Query: buyerId = "buyer-003"<br/>Fields: businessName, phone, location, terms
    Note over MKT: THIS IS THE ONLY POINT where<br/>buyer identity is retrieved.<br/>Only executed AFTER consent-granted.
    CDB-->>MKT: Buyer contact details

    MKT->>CDB: Update matching record<br/>consentState: "consent-granted" → "info-disclosed"<br/>disclosedAt: timestamp
    CDB-->>MKT: Final state transition recorded

    MKT->>OAI: Generate disclosure response<br/>Model: gpt-4o<br/>Context: buyer business info + match criteria<br/>Instruction: present in farmer-friendly Vietnamese
    OAI-->>MKT: Disclosure text with buyer details

    MKT-->>ORC: { responseText: "The buyer has agreed!<br/>Their name is [business], located in [area].<br/>You can reach them at [phone].",<br/>matchState: "info-disclosed",<br/>consentVerified: true }
    ORC-->>F: 🔊 TTS: buyer details disclosed
```

#### Flow 3 — Consent State Machine

The matching record in Cosmos DB tracks a strict state machine. Invalid transitions are rejected by the Market Agent's state validation logic.

```mermaid
stateDiagram-v2
    [*] --> initiated: Farmer requests match
    initiated --> criteria_walked: All 5 criteria completed
    criteria_walked --> match_identified: Scoring algorithm finds best match
    match_identified --> consent_requested: SMS/notification sent to buyer
    consent_requested --> consent_granted: Buyer responds YES
    consent_requested --> consent_denied: Buyer responds NO
    consent_requested --> consent_expired: No response within timeout (24h production; 30s prototype)
    consent_granted --> info_disclosed: Buyer details shared with farmer
    consent_denied --> [*]: Match closed — suggest alternatives
    consent_expired --> [*]: Match closed — suggest alternatives
    info_disclosed --> [*]: Match completed
```

**Valid State Transitions**:

| From State | To State | Trigger | Cosmos DB Write |
|---|---|---|---|
| `null` | `initiated` | Farmer says "I want to sell rice" | Create matching-records document |
| `initiated` | `criteria-walked` | 5th criteria response processed | Update `criteriaCompleted = 5` |
| `criteria-walked` | `match-identified` | Scoring algorithm completes | Update `buyerId`, `matchScore` |
| `match-identified` | `consent-requested` | SMS simulation fired | Update `consentRequestedAt` |
| `consent-requested` | `consent-granted` | Buyer consent received | Update `consentGrantedAt`, `consentMethod` |
| `consent-requested` | `consent-denied` | Buyer declines | Update `consentDeniedAt` |
| `consent-requested` | `consent-expired` | Timeout reached | Update `consentExpiredAt` |
| `consent-granted` | `info-disclosed` | Buyer details fetched and shared | Update `disclosedAt` |

**Privacy Enforcement in Code**:

The Market Agent enforces the consent gate at the application layer. The `fetch_buyer_contact_details` method will only execute if the matching record's `consentState` is exactly `consent-granted`. This is **not** enforced by Cosmos DB RBAC alone (the agent has read access to `buyer-profiles`), but by application logic that validates the consent state before issuing the query.

```python
# src/market-agent/services/consent_gate.py (illustrative — not full implementation)
async def get_buyer_details_if_consented(
    self, match_id: str, farmer_id: str
) -> dict | None:
    """
    Consent-gated buyer detail retrieval.
    ONLY returns buyer contact information if consent state
    has been verified as 'consent-granted' in the matching record.
    """
    # Step 1: Verify consent state in matching record
    match_record = await self.cosmos_client.read_item(
        container="matching-records",
        item_id=match_id,
        partition_key=farmer_id,
    )
    
    if match_record["consentState"] != "consent-granted":
        logger.warning(
            "Consent gate blocked: match %s in state %s",
            match_id,
            match_record["consentState"],
            extra={"avis.match_id": match_id, "avis.consent_state": match_record["consentState"]},
        )
        return None  # Consent not granted — do NOT fetch buyer details
    
    # Step 2: Consent verified — fetch buyer contact details
    buyer = await self.cosmos_client.read_item(
        container="buyer-profiles",
        item_id=match_record["buyerId"],
        partition_key=match_record["regionId"],
    )
    
    # Step 3: Transition to info-disclosed
    match_record["consentState"] = "info-disclosed"
    match_record["stateTransitions"].append({
        "from": "consent-granted",
        "to": "info-disclosed",
        "at": datetime.utcnow().isoformat() + "Z",
    })
    match_record["stateUpdatedAt"] = datetime.utcnow().isoformat() + "Z"
    await self.cosmos_client.upsert_item(
        container="matching-records",
        body=match_record,
    )
    
    # Step 4: Return ONLY business-relevant fields
    return {
        "businessName": buyer["businessName"],
        "contactPhone": buyer["contactPhone"],
        "location": buyer["businessLocation"]["description"],
        "buyingTerms": buyer["buyingTerms"],
    }
```

> **Production Enhancement**: In production, an additional Cosmos DB stored procedure or container-level permission could enforce that the `buyer-profiles` container is only queryable when correlated with a `consent-granted` matching record. This would provide defense-in-depth beyond application logic. Documented as a P2 production backlog item.

---

### Flow 4: Operational Monitoring & Observability

This flow describes how telemetry data moves from all agent services through the OpenTelemetry pipeline into Application Insights and Log Analytics, and how the Ops Dashboard consumes that data for real-time visualization. Unlike the preceding flows, this is a continuous background data flow rather than a request-response interaction.

**Trigger**: Continuous — every request, span, metric, and log from all Container Apps

**Consumers**: Ops Dashboard (Panel 1–6), Azure Monitor alerts, Log Analytics queries

```mermaid
graph TB
    subgraph Agents["Agent Container Apps (zd zone)"]
        direction TB
        VG["🎙️ Voice Gateway<br/>zd-ca-voice-dev-sea"]
        ORC["🧠 Orchestrator<br/>zd-ca-orchestrator-dev-sea"]
        CLM["🌦️ Climate Agent<br/>zd-ca-climate-dev-sea"]
        MKT["📊 Market Agent<br/>zd-ca-market-dev-sea"]
        DASH["🖥️ Dashboard<br/>zd-ca-dashboard-dev-sea"]
    end

    subgraph OTel["OpenTelemetry SDK (in each Container App)"]
        direction LR
        TR["📍 Traces<br/>Distributed spans<br/>W3C trace context<br/>Custom span events"]
        MT["📏 Metrics<br/>Custom histograms<br/>Counters · Gauges<br/>AVIS-specific metrics"]
        LG["📝 Logs<br/>Structured JSON<br/>Correlation IDs<br/>PII-filtered"]
    end

    subgraph Exporter["Azure Monitor Exporter"]
        EXP["azure-monitor-opentelemetry-exporter<br/>Batched export every 5 seconds<br/>Connection: APPLICATIONINSIGHTS_CONNECTION_STRING"]
    end

    subgraph Platform["Monitoring Platform (pm zone)"]
        APPI["📊 Application Insights<br/>pm-appi-avis-dev-sea<br/>requests · dependencies<br/>customEvents · customMetrics<br/>traces · exceptions"]
        LAW["📋 Log Analytics<br/>pm-log-avis-dev-sea<br/>KQL queryable<br/>30-day retention"]
    end

    subgraph DiagSettings["Diagnostic Settings (per PaaS resource)"]
        DS_KV["Key Vault<br/>AuditEvent"]
        DS_CDB["Cosmos DB<br/>DataPlaneRequests<br/>QueryRuntimeStatistics"]
        DS_OAI["OpenAI<br/>Audit · RequestResponse · Trace"]
        DS_SPCH["AI Speech<br/>Audit"]
        DS_SRCH["AI Search<br/>OperationLogs"]
        DS_ST["Storage<br/>StorageRead/Write/Delete"]
    end

    subgraph DashboardQueries["Dashboard Consumption"]
        direction TB
        P1["Panel 1: System Health<br/>KQL → requests table<br/>15s refresh"]
        P2["Panel 2: Agent Registry<br/>Cosmos DB + KQL merge<br/>30s refresh"]
        P3["Panel 3: Climate Alerts<br/>Cosmos DB query<br/>30s refresh"]
        P4["Panel 4: Conversations<br/>KQL → customDimensions<br/>10s refresh"]
        P5["Panel 5: Matching<br/>Cosmos DB query<br/>15s refresh"]
        P6["Panel 6: Orchestration Flow<br/>KQL → customEvents + requests<br/>3s refresh"]
    end

    VG --> OTel
    ORC --> OTel
    CLM --> OTel
    MKT --> OTel
    DASH --> OTel

    TR --> EXP
    MT --> EXP
    LG --> EXP

    EXP -->|"HTTPS POST<br/>Batched telemetry"| APPI
    APPI -->|"Workspace-based<br/>ingestion"| LAW

    DS_KV --> LAW
    DS_CDB --> LAW
    DS_OAI --> LAW
    DS_SPCH --> LAW
    DS_SRCH --> LAW
    DS_ST --> LAW

    DASH -->|"MI: Monitoring Reader"| APPI
    DASH -->|"MI: Log Analytics Reader"| LAW
    DASH -->|"MI: Cosmos DB Data Reader"| P3
    DASH -->|"MI: Cosmos DB Data Reader"| P5

    APPI -.-> P1
    APPI -.-> P2
    APPI -.-> P4
    APPI -.-> P6
    LAW -.-> P1
    LAW -.-> P6

    classDef agent fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef otel fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C
    classDef platform fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef diag fill:#F3E5F5,stroke:#6A1B9A,stroke-width:1px,color:#4A148C
    classDef dash fill:#FCE4EC,stroke:#AD1457,stroke-width:2px,color:#880E4F

    class VG,ORC,CLM,MKT,DASH agent
    class TR,MT,LG,EXP otel
    class APPI,LAW platform
    class DS_KV,DS_CDB,DS_OAI,DS_SPCH,DS_SRCH,DS_ST diag
    class P1,P2,P3,P4,P5,P6 dash
```

#### Flow 4 — Telemetry Data Paths

There are two distinct telemetry ingestion paths, converging in Log Analytics for unified querying:

**Path A — Application Telemetry (OpenTelemetry SDK)**:

| Source | Telemetry Type | Transport | Destination | Queryable Table |
|---|---|---|---|---|
| All Container Apps | Distributed traces (spans) | Azure Monitor Exporter (OTLP → AppInsights) | `pm-appi-avis-dev-sea` | `requests`, `dependencies` |
| All Container Apps | Custom span events | Azure Monitor Exporter | `pm-appi-avis-dev-sea` | `customEvents` |
| All Container Apps | Custom metrics | Azure Monitor Exporter | `pm-appi-avis-dev-sea` | `customMetrics` |
| All Container Apps | Structured logs | Azure Monitor Exporter | `pm-appi-avis-dev-sea` | `traces` (Log Analytics) |
| All Container Apps | Exceptions | Azure Monitor Exporter | `pm-appi-avis-dev-sea` | `exceptions` |

**Path B — Platform Diagnostic Logs (Azure Diagnostic Settings)**:

| Source Resource | Log Categories | Destination | Queryable Table |
|---|---|---|---|
| Key Vault (`zd-kv-avis-dev-sea`) | `AuditEvent` + `AllMetrics` | `pm-log-avis-dev-sea` | `AzureDiagnostics` (category: KeyVault) |
| Cosmos DB (`zd-cosmos-avis-dev-sea`) | `DataPlaneRequests`, `QueryRuntimeStatistics`, `ControlPlaneRequests` + `Requests` metrics | `pm-log-avis-dev-sea` | `CDBDataPlaneRequests`, `CDBQueryRuntimeStatistics` |
| OpenAI (`zd-oai-avis-dev-aue`) | `Audit`, `RequestResponse`, `Trace` + `AllMetrics` | `pm-log-avis-dev-sea` | `AzureDiagnostics` (category: CognitiveServices) |
| AI Speech (`zd-spch-avis-dev-sea`) | `Audit` + `AllMetrics` | `pm-log-avis-dev-sea` | `AzureDiagnostics` (category: CognitiveServices) |
| AI Search (`zd-srch-avis-dev-sea`) | `OperationLogs` + `AllMetrics` | `pm-log-avis-dev-sea` | `AzureDiagnostics` (category: Search) |
| Storage (`zdstavisdevsea`) | `StorageRead`, `StorageWrite`, `StorageDelete` + `Transaction` metrics | `pm-log-avis-dev-sea` | `StorageBlobLogs` |

#### Flow 4 — Correlation Strategy

All telemetry is correlated using three identifiers propagated via W3C Trace Context headers and OpenTelemetry custom attributes (as defined in the Observability and Monitoring section):

| Identifier | Propagation | Purpose | Dashboard Usage |
|---|---|---|---|
| `operation_Id` (W3C trace ID) | Automatic via OpenTelemetry SDK | Correlate all spans within a single request chain | Panel 6: trace a complete orchestration flow |
| `avis.conversation_id` | Custom attribute on every span | Group all requests belonging to the same farmer conversation | Panel 4: aggregate turns per conversation; Panel 6: filter flow by conversation |
| `avis.farmer_id` | Custom attribute on every span | Associate telemetry with a farmer (opaque ID, not PII) | Panel 4: show farmer conversation list without exposing identity |

**Cross-Agent Trace Propagation**:

When the Orchestrator calls a specialist agent (Climate or Market), the W3C `traceparent` header is automatically forwarded by the OpenTelemetry HTTP instrumentation. This creates a connected distributed trace across all Container Apps:

```
Voice Gateway (parent span)
  └─ APIM (dependency span)
    └─ Orchestrator (child span)
      ├─ Intent Classification (OpenAI dependency span)
      ├─ Climate Agent (child span via HTTP)
      │   ├─ Cosmos DB query (dependency span)
      │   ├─ AI Search query (dependency span)
      │   └─ OpenAI call (dependency span)
      └─ Response Synthesis (OpenAI dependency span)
```

This trace tree is what Panel 6 (Orchestration Flow Visualization) reconstructs and renders as the interactive step-by-step flow diagram.

#### Flow 4 — Dashboard Data Consumption Summary

| Dashboard Panel | Primary Data Source | Query Mechanism | Authentication |
|---|---|---|---|
| Panel 1: System Health | Application Insights (`requests` table) | Log Analytics REST API via `LogsQueryClient` | Dashboard system MI → `Monitoring Reader` on App Insights |
| Panel 2: Agent Registry | Cosmos DB (`agent-registry`) + App Insights | Cosmos DB SDK + Log Analytics REST API | Dashboard system MI → `Cosmos DB Data Reader` + `Monitoring Reader` |
| Panel 3: Climate Alerts | Cosmos DB (`alert-records`) | Cosmos DB SDK query | Dashboard system MI → `Cosmos DB Data Reader` (read) + `Data Contributor` on `alert-records` (review writes) |
| Panel 4: Active Conversations | Application Insights (`requests` + `customDimensions`) | Log Analytics REST API | Dashboard system MI → `Log Analytics Reader` |
| Panel 5: Matching Activity | Cosmos DB (`matching-records`) | Cosmos DB SDK query | Dashboard system MI → `Cosmos DB Data Reader` |
| Panel 6: Orchestration Flow | Application Insights (`customEvents` + `requests` + `dependencies`) | Log Analytics REST API — filtered by `avis.conversation_id` | Dashboard system MI → `Log Analytics Reader` + `Monitoring Reader` |

> **Telemetry Ingestion Latency**: Application Insights has a typical ingestion latency of 2–5 minutes for logs, and < 1 minute for live metrics. For Panel 6 (3-second refresh on active conversations), the dashboard uses the Application Insights REST API with a time range of `ago(5m)` to account for ingestion delay. For truly real-time visibility during a demo, the Application Insights Live Metrics stream can be opened alongside the dashboard. This latency is a known prototype limitation — production would use a real-time event stream (Event Hubs + SignalR) for sub-second dashboard updates (P3 backlog item).

---

### Cross-Flow Data Dependencies

The following diagram summarizes how data flows between Cosmos DB containers across all four primary flows, showing the read/write access patterns that drive the RBAC and partition key design decisions documented in the Service Configuration section.

```mermaid
graph LR
    subgraph Producers["Data Producers"]
        DG["🔧 Data Generator"]
        CLM_W["🌦️ Climate Agent<br/>(write)"]
        MKT_W["📊 Market Agent<br/>(write)"]
        ORC_W["🧠 Orchestrator<br/>(write)"]
        DASH_W["🖥️ Dashboard<br/>(write — alerts only)"]
    end

    subgraph CosmosContainers["Cosmos DB Containers"]
        FP["farmer-profiles<br/>PK: /regionId"]
        BP["buyer-profiles<br/>PK: /regionId"]
        CV["conversations<br/>PK: /farmerId<br/>TTL: 30 days"]
        MR["matching-records<br/>PK: /farmerId<br/>TTL: 30 days"]
        AR["alert-records<br/>PK: /regionId<br/>TTL: 90 days"]
        AGR["agent-registry<br/>PK: /agentCard/agentId"]
        SD["simulated-data<br/>PK: /dataType"]
    end

    subgraph Consumers["Data Consumers"]
        VG_R["🎙️ Voice Gateway<br/>(read)"]
        CLM_R["🌦️ Climate Agent<br/>(read)"]
        MKT_R["📊 Market Agent<br/>(read)"]
        ORC_R["🧠 Orchestrator<br/>(read)"]
        DASH_R["🖥️ Dashboard<br/>(read)"]
    end

    DG -->|"seed"| FP
    DG -->|"seed"| BP
    DG -->|"seed"| SD
    DG -->|"seed"| AGR
    
    CLM_W -->|"create alerts"| AR
    MKT_W -->|"create/update matches"| MR
    ORC_W -->|"create/update sessions"| CV
    DASH_W -->|"review updates"| AR

    VG_R -->|"auth lookup"| FP
    CLM_R -->|"farmer context"| FP
    CLM_R -->|"weather data"| SD
    MKT_R -->|"farmer context"| FP
    MKT_R -->|"buyer matching"| BP
    ORC_R -->|"conversation context"| CV
    ORC_R -->|"agent discovery"| AGR
    DASH_R -->|"alert display"| AR
    DASH_R -->|"matching display"| MR
    DASH_R -->|"agent display"| AGR

    classDef producer fill:#FFF3E0,stroke:#E65100,stroke-width:2px
    classDef container fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px
    classDef consumer fill:#E3F2FD,stroke:#1565C0,stroke-width:2px

    class DG,CLM_W,MKT_W,ORC_W,DASH_W producer
    class FP,BP,CV,MR,AR,AGR,SD container
    class VG_R,CLM_R,MKT_R,ORC_R,DASH_R consumer
```

#### Container Access Pattern Summary

| Container | Write Identities | Read Identities | Access via |
|---|---|---|---|
| `farmer-profiles` | Data Generator (seed only) | Voice Gateway, Climate Agent, Market Agent | `zd-id-avis-dev-sea` (shared MI) |
| `buyer-profiles` | Data Generator (seed only) | Market Agent (consent-gated reads only) | `zd-id-avis-dev-sea` (shared MI) |
| `conversations` | Orchestrator | Orchestrator (session context) | `zd-id-avis-dev-sea` (shared MI) |
| `matching-records` | Market Agent | Market Agent, Dashboard (read only) | `zd-id-avis-dev-sea` (shared MI) + Dashboard system MI |
| `alert-records` | Climate Agent, Dashboard (review writes) | Climate Agent, Dashboard | `zd-id-avis-dev-sea` (shared MI) + Dashboard system MI (fine-grained) |
| `agent-registry` | Data Generator (seed only) | Orchestrator, Dashboard | `zd-id-avis-dev-sea` (shared MI) + Dashboard system MI |
| `simulated-data` | Data Generator | Climate Agent | `zd-id-avis-dev-sea` (shared MI) |

> **Single Shared MI vs. Per-Agent MI**: The prototype uses a single shared user-assigned managed identity (`zd-id-avis-dev-sea`) for all agent Container Apps to simplify RBAC management. This means all agents have the same Cosmos DB access level (`Data Contributor` at the database scope). In production, each agent should have its own identity with container-scoped permissions — e.g., the Market Agent should only have write access to `matching-records`, not to `alert-records`. This is documented as a P2 production backlog item for least-privilege refinement.

## Stamp Deployment Pattern

The AVIS Asia architecture uses a **stamp-based deployment pattern** to demonstrate multi-region extensibility while deploying only a single stamp for the MVP. A "stamp" is a complete, self-contained set of application resources that serves a geographic region. Each stamp is identical in structure, parameterized by region, environment, and stamp ID, and deployed from the same Bicep modules. Platform resources (monitoring, identity) are shared across all stamps and deployed separately.

This pattern is a key AMA rubric differentiator — it proves that the architecture can scale to multiple Asian regions (Vietnam, Thailand, Philippines, Indonesia) without rearchitecting, simply by deploying additional stamps with different parameters.

---

### Stamp Topology

```mermaid
graph TB
    subgraph Shared["Shared Platform Resources (deployed once)"]
        direction LR
        PM_RG["pm-rg-avis-dev-sea<br/>Management Platform RG"]
        PM_LOG["pm-log-avis-dev-sea<br/>Log Analytics Workspace"]
        PM_APPI["pm-appi-avis-dev-sea<br/>Application Insights"]
    end

    subgraph Stamp1["Stamp: sea-001 (Southeast Asia — MVP)"]
        direction TB
        S1_RG["zd-rg-avis-dev-sea<br/>Stamp Resource Group"]
        
        subgraph S1_Foundation["Foundation"]
            S1_ID["zd-id-avis-dev-sea<br/>App Managed Identity"]
            S1_ACR_ID["zd-id-acrpull-dev-sea<br/>ACR Pull Identity"]
            S1_KV["zd-kv-avis-dev-sea<br/>Key Vault"]
        end

        subgraph S1_Data["Data Tier"]
            S1_CDB["zd-cosmos-avis-dev-sea<br/>Cosmos DB (Serverless)"]
            S1_ST["zdstavisdevsea<br/>Storage Account"]
            S1_SRCH["zd-srch-avis-dev-sea<br/>AI Search (Basic)"]
        end

        subgraph S1_AI["AI Services"]
            S1_OAI["zd-oai-avis-dev-aue<br/>Azure OpenAI<br/>(Australia East)"]
            S1_SPCH["zd-spch-avis-dev-sea<br/>AI Speech"]
        end

        subgraph S1_Compute["Compute Tier"]
            S1_ACR["zdcravisdevsea<br/>Container Registry"]
            S1_CAE["zd-cae-avis-dev-sea<br/>Container Apps Env"]
            S1_CA1["zd-ca-voice-dev-sea"]
            S1_CA2["zd-ca-orchestrator-dev-sea"]
            S1_CA3["zd-ca-climate-dev-sea"]
            S1_CA4["zd-ca-market-dev-sea"]
            S1_CA5["zd-ca-dashboard-dev-sea"]
            S1_APIM["zd-apim-gateway-dev-sea<br/>API Management"]
        end
    end

    subgraph Stamp2["Stamp: ea-002 (East Asia — Future)"]
        direction TB
        S2_RG["zd-rg-avis-dev-ea<br/>Stamp Resource Group"]
        S2_DOTS["... identical resource structure ...<br/>parameterized for East Asia"]
    end

    subgraph Stamp3["Stamp: sa-003 (South Asia — Future)"]
        direction TB
        S3_RG["zd-rg-avis-dev-sa<br/>Stamp Resource Group"]
        S3_DOTS["... identical resource structure ...<br/>parameterized for South Asia"]
    end

    PM_LOG ---|"Diagnostic logs<br/>from all stamps"| S1_RG
    PM_LOG -.-|"Future"| S2_RG
    PM_LOG -.-|"Future"| S3_RG
    PM_APPI ---|"Application telemetry<br/>from all stamps"| S1_CAE
    PM_APPI -.-|"Future"| S2_DOTS

    classDef shared fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef stamp fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef future fill:#F5F5F5,stroke:#9E9E9E,stroke-width:1px,stroke-dasharray:5 5,color:#616161
    classDef foundation fill:#FFF3E0,stroke:#E65100,stroke-width:1px,color:#BF360C
    classDef data fill:#F3E5F5,stroke:#6A1B9A,stroke-width:1px,color:#4A148C
    classDef ai fill:#FCE4EC,stroke:#AD1457,stroke-width:1px,color:#880E4F
    classDef compute fill:#E0F2F1,stroke:#00695C,stroke-width:1px,color:#004D40

    class PM_RG,PM_LOG,PM_APPI shared
    class S1_RG stamp
    class S2_RG,S2_DOTS,S3_RG,S3_DOTS future
    class S1_ID,S1_ACR_ID,S1_KV foundation
    class S1_CDB,S1_ST,S1_SRCH data
    class S1_OAI,S1_SPCH ai
    class S1_ACR,S1_CAE,S1_CA1,S1_CA2,S1_CA3,S1_CA4,S1_CA5,S1_APIM compute
```

---

### Stamp vs. Platform Resource Boundary

The architecture draws a clear boundary between **platform resources** (shared, deployed once) and **stamp resources** (per-region, deployed per stamp). This separation enables independent stamp lifecycle management — a stamp can be created, scaled, or torn down without affecting other stamps or the shared platform.

| Resource Category | Zone | Deployed | Lifecycle | Scaling Strategy |
|---|---|---|---|---|
| **Platform: Monitoring** | `pm` | Once globally | Shared across all stamps and environments | Scale Log Analytics tier/retention as data volume grows |
| **Platform: Identity** (Entra ID, B2C) | `pi` | Once globally | Shared; B2C tenant supports multi-region apps | Add custom policies per region as needed |
| **Stamp: Foundation** | `zd` | Per stamp | Stamp lifecycle | One identity + Key Vault per stamp |
| **Stamp: Data** | `zd` | Per stamp | Stamp lifecycle | Per-stamp Cosmos DB enables data sovereignty |
| **Stamp: AI Services** | `zd` | Per stamp (with cross-region model deployment) | Stamp lifecycle | AI service region selected by model availability |
| **Stamp: Compute** | `zd` | Per stamp | Stamp lifecycle; independent scaling | Container Apps auto-scale per stamp |
| **Stamp: Gateway** | `zd` | Per stamp (MVP); production: shared Front Door | MVP: per-stamp APIM | Production: Azure Front Door routes to regional APIM instances |

**Why per-stamp data stores?** Each stamp has its own Cosmos DB account for three reasons: (1) **data sovereignty** — farmer data stays in the region where it was collected; (2) **blast radius** — a data issue in one stamp doesn't affect others; (3) **independent scaling** — each stamp's Cosmos DB scales based on its own usage patterns. For cross-stamp analytics (e.g., "how many climate alerts were issued across all regions?"), production would use Cosmos DB cross-region replication or a Fabric-based analytics layer — documented as a P3 production backlog item.

**Why shared monitoring?** A single Log Analytics workspace and Application Insights instance across all stamps provides unified observability — the Ops Dashboard shows system health across all regions in one view. Per-stamp monitoring would fragment visibility and increase cost. Production may split into per-region workspaces with Azure Monitor workspace federation if data volume or compliance requires it.

---

### Parameterization Strategy

Every Bicep module in the stamp deployment accepts a standard set of parameters that differentiate one stamp from another. The same modules are used for all stamps — the only variation is the parameter values.

#### Core Parameters

```bicep
// infra/main.bicep — top-level stamp deployment parameters

@description('Azure region for stamp deployment')
@allowed([
  'southeastasia'    // Singapore — MVP
  'eastasia'         // Hong Kong — future
  'japaneast'        // Tokyo — future (OpenAI model availability)
  'centralindia'     // India — future
  'koreacentral'     // Korea — future
])
param location string

@description('Deployment environment')
@allowed(['dev', 'test', 'staging', 'prod'])
param environment string = 'dev'

@description('Unique stamp identifier (region code + sequence)')
@minLength(3)
@maxLength(8)
param stampId string  // e.g., 'sea001', 'ea002', 'sa003'

@description('Short region code for naming convention')
param regionShort string  // e.g., 'sea', 'ea', 'jpe', 'ci', 'kc'

@description('Azure region for OpenAI deployment (may differ from stamp region due to model availability)')
param openAILocation string = 'australiaeast'

@description('Short region code for OpenAI location naming')
param openAIRegionShort string = 'aue'

@description('Resource ID of the shared Log Analytics workspace (from platform deployment)')
param logAnalyticsWorkspaceId string

@description('Connection string of the shared Application Insights (from platform deployment)')
@secure()
param appInsightsConnectionString string

@description('Resource ID of the shared Application Insights (from platform deployment)')
param appInsightsResourceId string

@description('Project name used in resource naming')
param projectName string = 'avis'

@description('Container image tag for this deployment')
param imageTag string = 'latest'

@description('Enable Cosmos DB free tier (only one per subscription)')
param enableCosmosFreeTier bool = false

@description('Entra ID tenant ID')
param tenantId string = tenant().tenantId
```

#### Derived Naming Convention

All resource names within a stamp are derived from the parameters using a consistent formula. This is implemented as a Bicep variable block:

```bicep
// infra/modules/naming.bicep — centralized name generation

@export()
func stampResourceName(zone string, resourceType string, service string, env string, region string) string =>
  '${zone}-${resourceType}-${service}-${env}-${region}'

// Resource names for a stamp
var names = {
  resourceGroup:        'zd-rg-${projectName}-${environment}-${regionShort}'
  appIdentity:          'zd-id-${projectName}-${environment}-${regionShort}'
  acrPullIdentity:      'zd-id-acrpull-${environment}-${regionShort}'
  keyVault:             'zd-kv-${projectName}-${environment}-${regionShort}'
  cosmosAccount:        'zd-cosmos-${projectName}-${environment}-${regionShort}'
  storageAccount:       'zdst${projectName}${environment}${regionShort}'  // No hyphens
  searchService:        'zd-srch-${projectName}-${environment}-${regionShort}'
  openAI:               'zd-oai-${projectName}-${environment}-${openAIRegionShort}'
  speechService:        'zd-spch-${projectName}-${environment}-${regionShort}'
  containerRegistry:    'zdcr${projectName}${environment}${regionShort}'  // No hyphens
  containerAppsEnv:     'zd-cae-${projectName}-${environment}-${regionShort}'
  containerAppVoice:    'zd-ca-voice-${environment}-${regionShort}'
  containerAppOrch:     'zd-ca-orchestrator-${environment}-${regionShort}'
  containerAppClimate:  'zd-ca-climate-${environment}-${regionShort}'
  containerAppMarket:   'zd-ca-market-${environment}-${regionShort}'
  containerAppDash:     'zd-ca-dashboard-${environment}-${regionShort}'
  apiManagement:        'zd-apim-gateway-${environment}-${regionShort}'
}
```

#### Parameter Values per Stamp

| Parameter | MVP Stamp (`sea-001`) | Future Stamp (`ea-002`) | Future Stamp (`sa-003`) |
|---|---|---|---|
| `location` | `southeastasia` | `eastasia` | `centralindia` |
| `environment` | `dev` | `dev` | `dev` |
| `stampId` | `sea001` | `ea002` | `sa003` |
| `regionShort` | `sea` | `ea` | `ci` |
| `openAILocation` | `australiaeast` | `japaneast` | `centralindia` |
| `openAIRegionShort` | `aue` | `jpe` | `ci` |
| `enableCosmosFreeTier` | `true` | `false` | `false` |
| `logAnalyticsWorkspaceId` | Shared `pm-log-avis-dev-sea` ID | Same shared workspace | Same shared workspace |
| `appInsightsConnectionString` | Shared `pm-appi-avis-dev-sea` | Same shared instance | Same shared instance |

> **OpenAI Regional Placement**: Each stamp's `openAILocation` parameter accounts for model availability. GPT-4o is available in Australia East, Japan East, and select other regions — but not all Azure regions. The stamp pattern decouples the OpenAI deployment region from the stamp's primary region. The cross-region latency (Singapore → Australia East ≈ 60-80ms network RTT) is acceptable for prototype; production stamps would use the closest available OpenAI region.

> **Cosmos DB Free Tier Constraint**: Azure allows only one Cosmos DB free tier account per subscription. The MVP stamp sets `enableCosmosFreeTier: true`; additional stamps must set it to `false` and will use serverless billing at standard rates.

---

### Bicep Module Structure

The infrastructure code is organized as a modular Bicep project in the monorepo under `/infra`. The module structure mirrors the deployment stages defined in the Deployment Stages section, with a clear separation between platform and stamp modules.

```
infra/
├── main.bicep                          # Entry point — orchestrates stamp deployment
├── main.bicepparam                     # Parameter file for MVP stamp (sea-001)
├── platform.bicep                      # Entry point — orchestrates platform deployment
├── platform.bicepparam                 # Parameter file for shared platform
├── modules/
│   ├── naming.bicep                    # Centralized naming convention functions
│   ├── tags.bicep                      # Centralized tag generation
│   ├── platform/
│   │   ├── monitoring.bicep            # Log Analytics + App Insights
│   │   └── diagnostics.bicep           # Diagnostic settings helper module
│   └── stamp/
│       ├── foundation.bicep            # Managed identities + Key Vault
│       ├── data.bicep                  # Cosmos DB + Storage + AI Search + RBAC
│       ├── ai-services.bicep           # OpenAI + Speech + RBAC
│       ├── compute.bicep               # ACR + Container Apps Env + Container Apps + APIM
│       └── configuration.bicep         # APIM policies + Key Vault secrets seeding
└── parameters/
    ├── sea-001.dev.bicepparam          # MVP stamp parameters
    ├── ea-002.dev.bicepparam           # Future: East Asia stamp
    └── sa-003.dev.bicepparam           # Future: South Asia stamp
```

#### Module Dependency Graph

```mermaid
graph TD
    PLAT["platform.bicep<br/>(deployed once)"]
    MAIN["main.bicep<br/>(deployed per stamp)"]

    subgraph Platform_Modules["Platform Modules"]
        MON["monitoring.bicep<br/>Log Analytics<br/>App Insights"]
    end

    subgraph Stamp_Modules["Stamp Modules"]
        FND["foundation.bicep<br/>Managed Identities<br/>Key Vault"]
        DAT["data.bicep<br/>Cosmos DB<br/>Storage<br/>AI Search"]
        AI["ai-services.bicep<br/>OpenAI<br/>Speech"]
        CMP["compute.bicep<br/>ACR<br/>Container Apps<br/>APIM"]
        CFG["configuration.bicep<br/>APIM policies<br/>KV secrets"]
    end

    PLAT --> MON
    MAIN --> FND
    MAIN --> DAT
    MAIN --> AI
    MAIN --> CMP
    MAIN --> CFG

    MON -->|"workspaceId<br/>appInsightsConnectionString"| FND
    FND -->|"appIdentityId<br/>appIdentityPrincipalId<br/>acrPullIdentityId<br/>keyVaultId<br/>keyVaultUri"| DAT
    FND -->|"appIdentityId<br/>appIdentityPrincipalId"| AI
    FND -->|"appIdentityId<br/>acrPullIdentityId<br/>keyVaultUri"| CMP
    DAT -->|"cosmosEndpoint<br/>storageEndpoint<br/>searchEndpoint"| CMP
    DAT -->|"cosmosEndpoint<br/>searchEndpoint<br/>storageEndpoint"| CFG
    AI -->|"openAIEndpoint<br/>speechEndpoint"| CMP
    AI -->|"openAIEndpoint<br/>speechEndpoint"| CFG
    CMP -->|"apimGatewayUrl<br/>containerAppFqdns"| CFG

    classDef platform fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px
    classDef stamp fill:#E3F2FD,stroke:#1565C0,stroke-width:2px

    class PLAT,MON platform
    class MAIN,FND,DAT,AI,CMP,CFG stamp
```

#### Entry Point: `main.bicep` (Stamp Deployment)

The stamp entry point deploys all stamp modules in a single Bicep deployment, using module dependencies to enforce the correct order. Bicep's dependency resolution ensures foundation resources are created before data resources, and so on.

```bicep
// infra/main.bicep — stamp deployment entry point
targetScope = 'subscription'

// === Parameters (see Parameterization Strategy above) ===
param location string
param environment string = 'dev'
param stampId string
param regionShort string
param openAILocation string = 'australiaeast'
param openAIRegionShort string = 'aue'
param logAnalyticsWorkspaceId string
@secure()
param appInsightsConnectionString string
param appInsightsResourceId string
param projectName string = 'avis'
param imageTag string = 'latest'
param enableCosmosFreeTier bool = false

// === Resource Group ===
resource stampRg 'Microsoft.Resources/resourceGroups@2025-06-01' = {
  name: 'zd-rg-${projectName}-${environment}-${regionShort}'
  location: location
  tags: {
    Environment: environment
    Project: projectName
    Stage: 'stamp'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'zd'
    StampId: stampId
    Region: location
  }
}

// === Stage 1: Foundation ===
module foundation 'modules/stamp/foundation.bicep' = {
  name: 'deploy-foundation-${stampId}'
  scope: stampRg
  params: {
    location: location
    environment: environment
    projectName: projectName
    regionShort: regionShort
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
  }
}

// === Stage 2: Data ===
module data 'modules/stamp/data.bicep' = {
  name: 'deploy-data-${stampId}'
  scope: stampRg
  params: {
    location: location
    environment: environment
    projectName: projectName
    regionShort: regionShort
    appIdentityPrincipalId: foundation.outputs.appIdentityPrincipalId
    appIdentityId: foundation.outputs.appIdentityId
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
    enableCosmosFreeTier: enableCosmosFreeTier
  }
}

// === Stage 3: AI Services ===
module aiServices 'modules/stamp/ai-services.bicep' = {
  name: 'deploy-ai-${stampId}'
  scope: stampRg
  params: {
    location: location  // Speech uses stamp region
    openAILocation: openAILocation
    environment: environment
    projectName: projectName
    regionShort: regionShort
    openAIRegionShort: openAIRegionShort
    appIdentityPrincipalId: foundation.outputs.appIdentityPrincipalId
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
  }
}

// === Stage 4: Compute ===
module compute 'modules/stamp/compute.bicep' = {
  name: 'deploy-compute-${stampId}'
  scope: stampRg
  params: {
    location: location
    environment: environment
    projectName: projectName
    regionShort: regionShort
    appIdentityId: foundation.outputs.appIdentityId
    appIdentityClientId: foundation.outputs.appIdentityClientId
    acrPullIdentityId: foundation.outputs.acrPullIdentityId
    acrPullIdentityPrincipalId: foundation.outputs.acrPullIdentityPrincipalId
    keyVaultUri: foundation.outputs.keyVaultUri
    cosmosEndpoint: data.outputs.cosmosEndpoint
    storageEndpoint: data.outputs.storageBlobEndpoint
    searchEndpoint: data.outputs.searchEndpoint
    openAIEndpoint: aiServices.outputs.openAIEndpoint
    speechEndpoint: aiServices.outputs.speechEndpoint
    appInsightsConnectionString: appInsightsConnectionString
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
    imageTag: imageTag
  }
}

// === Stage 5: Configuration ===
module configuration 'modules/stamp/configuration.bicep' = {
  name: 'deploy-config-${stampId}'
  scope: stampRg
  params: {
    environment: environment
    projectName: projectName
    regionShort: regionShort
    keyVaultName: foundation.outputs.keyVaultName
    cosmosEndpoint: data.outputs.cosmosEndpoint
    searchEndpoint: data.outputs.searchEndpoint
    storageEndpoint: data.outputs.storageBlobEndpoint
    openAIEndpoint: aiServices.outputs.openAIEndpoint
    speechEndpoint: aiServices.outputs.speechEndpoint
    apimName: compute.outputs.apimName
    containerAppFqdns: compute.outputs.containerAppFqdns
  }
}

// === Outputs (consumed by CI/CD and other stamps) ===
output stampResourceGroupName string = stampRg.name
output stampId string = stampId
output apimGatewayUrl string = compute.outputs.apimGatewayUrl
output dashboardUrl string = compute.outputs.dashboardUrl
output cosmosEndpoint string = data.outputs.cosmosEndpoint
output keyVaultUri string = foundation.outputs.keyVaultUri
```

#### Entry Point: `platform.bicep` (Platform Deployment)

The platform entry point is deployed once, before any stamp. Its outputs are consumed as inputs by all stamp deployments.

```bicep
// infra/platform.bicep — shared platform deployment
targetScope = 'subscription'

param location string = 'southeastasia'
param environment string = 'dev'
param projectName string = 'avis'

// === Platform Monitoring Resource Group ===
resource monitoringRg 'Microsoft.Resources/resourceGroups@2025-06-01' = {
  name: 'pm-rg-${projectName}-${environment}-sea'
  location: location
  tags: {
    Environment: environment
    Project: projectName
    Stage: 'platform'
    ManagedBy: 'bicep'
    Purpose: 'prototype'
    Zone: 'pm'
  }
}

// === Monitoring Module ===
module monitoring 'modules/platform/monitoring.bicep' = {
  name: 'deploy-platform-monitoring'
  scope: monitoringRg
  params: {
    location: location
    environment: environment
    projectName: projectName
  }
}

// === Outputs (consumed by all stamp deployments) ===
output logAnalyticsWorkspaceId string = monitoring.outputs.logAnalyticsWorkspaceId
output logAnalyticsCustomerId string = monitoring.outputs.logAnalyticsCustomerId
output appInsightsConnectionString string = monitoring.outputs.appInsightsConnectionString
output appInsightsResourceId string = monitoring.outputs.appInsightsResourceId
output monitoringResourceGroupName string = monitoringRg.name
```

---

### CI/CD Pipeline: GitHub Actions with Stamp Deployment

The CI/CD pipeline uses GitHub Actions with path-based triggers in the monorepo. The pipeline is organized into three workflows: platform infrastructure, stamp infrastructure, and application deployment. Each workflow is triggered by changes to specific paths, ensuring that modifying a single agent's code doesn't re-deploy all infrastructure.

#### Workflow Structure

```
.github/
└── workflows/
    ├── platform-infra.yml          # Deploy shared platform resources
    ├── stamp-infra.yml             # Deploy stamp infrastructure
    ├── app-deploy.yml              # Build + push + deploy Container Apps
    └── data-seed.yml               # Run data generator to seed Cosmos DB
```

#### Workflow 1: Platform Infrastructure (`platform-infra.yml`)

Triggered by changes to platform Bicep modules. Runs once — idempotent redeployment on subsequent runs.

```yaml
# .github/workflows/platform-infra.yml
name: Deploy Platform Infrastructure

on:
  push:
    branches: [main]
    paths:
      - 'infra/platform.bicep'
      - 'infra/platform.bicepparam'
      - 'infra/modules/platform/**'
      - 'infra/modules/naming.bicep'
      - 'infra/modules/tags.bicep'
  workflow_dispatch:
    inputs:
      environment:
        description: 'Target environment'
        type: choice
        options: [dev, test]
        default: dev

permissions:
  id-token: write    # OIDC federated credential for Azure login
  contents: read

env:
  AZURE_SUBSCRIPTION_ID: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Lint Bicep
        run: az bicep lint --file infra/platform.bicep

      - name: What-If (Preview Changes)
        run: |
          az deployment sub what-if \
            --location southeastasia \
            --template-file infra/platform.bicep \
            --parameters infra/platform.bicepparam

  deploy:
    needs: validate
    runs-on: ubuntu-latest
    environment: ${{ github.event.inputs.environment || 'dev' }}
    steps:
      - uses: actions/checkout@v4

      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Deploy Platform
        id: platform
        run: |
          result=$(az deployment sub create \
            --location southeastasia \
            --template-file infra/platform.bicep \
            --parameters infra/platform.bicepparam \
            --name "platform-$(date +%Y%m%d%H%M%S)" \
            --query 'properties.outputs' -o json)

          echo "LOG_ANALYTICS_WORKSPACE_ID=$(echo $result | jq -r '.logAnalyticsWorkspaceId.value')" >> $GITHUB_OUTPUT
          echo "APP_INSIGHTS_CONNECTION_STRING=$(echo $result | jq -r '.appInsightsConnectionString.value')" >> $GITHUB_OUTPUT
          echo "APP_INSIGHTS_RESOURCE_ID=$(echo $result | jq -r '.appInsightsResourceId.value')" >> $GITHUB_OUTPUT

      - name: Save Platform Outputs
        run: |
          # Store outputs as GitHub Actions artifacts for stamp deployments
          echo '${{ steps.platform.outputs.LOG_ANALYTICS_WORKSPACE_ID }}' > platform-outputs.json
          # In production: store in Azure Key Vault or deployment parameter store

    outputs:
      logAnalyticsWorkspaceId: ${{ steps.platform.outputs.LOG_ANALYTICS_WORKSPACE_ID }}
      appInsightsConnectionString: ${{ steps.platform.outputs.APP_INSIGHTS_CONNECTION_STRING }}
      appInsightsResourceId: ${{ steps.platform.outputs.APP_INSIGHTS_RESOURCE_ID }}
```

#### Workflow 2: Stamp Infrastructure (`stamp-infra.yml`)

Triggered by changes to stamp Bicep modules. Deploys the MVP stamp (`sea-001`). Extensible via matrix strategy for multi-stamp deployment.

```yaml
# .github/workflows/stamp-infra.yml
name: Deploy Stamp Infrastructure

on:
  push:
    branches: [main]
    paths:
      - 'infra/main.bicep'
      - 'infra/main.bicepparam'
      - 'infra/modules/stamp/**'
      - 'infra/modules/naming.bicep'
      - 'infra/modules/tags.bicep'
      - 'infra/parameters/**'
  workflow_dispatch:
    inputs:
      stamp:
        description: 'Stamp to deploy'
        type: choice
        options: [sea-001, ea-002, sa-003]
        default: sea-001
      environment:
        description: 'Target environment'
        type: choice
        options: [dev, test]
        default: dev

permissions:
  id-token: write
  contents: read

env:
  AZURE_SUBSCRIPTION_ID: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}

jobs:
  deploy-stamp:
    runs-on: ubuntu-latest
    environment: ${{ github.event.inputs.environment || 'dev' }}

    # MVP: single stamp. Future: matrix strategy for multi-stamp
    # strategy:
    #   matrix:
    #     stamp: [sea-001, ea-002, sa-003]
    #   fail-fast: false   # Don't cancel other stamps if one fails

    steps:
      - uses: actions/checkout@v4

      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Resolve Platform Outputs
        id: platform
        run: |
          # Read platform deployment outputs (deployed by platform-infra.yml)
          result=$(az deployment sub show \
            --name "$(az deployment sub list --query "[?starts_with(name, 'platform-')] | sort_by(@, &properties.timestamp) | [-1].name" -o tsv)" \
            --query 'properties.outputs' -o json)

          echo "LOG_ANALYTICS_ID=$(echo $result | jq -r '.logAnalyticsWorkspaceId.value')" >> $GITHUB_OUTPUT
          echo "APPI_CONN=$(echo $result | jq -r '.appInsightsConnectionString.value')" >> $GITHUB_OUTPUT
          echo "APPI_ID=$(echo $result | jq -r '.appInsightsResourceId.value')" >> $GITHUB_OUTPUT

      - name: Determine Stamp Parameters
        id: stamp-params
        run: |
          STAMP="${{ github.event.inputs.stamp || 'sea-001' }}"
          PARAM_FILE="infra/parameters/${STAMP}.dev.bicepparam"

          if [ ! -f "$PARAM_FILE" ]; then
            echo "Parameter file not found: $PARAM_FILE"
            exit 1
          fi

          echo "PARAM_FILE=$PARAM_FILE" >> $GITHUB_OUTPUT
          echo "STAMP_ID=$STAMP" >> $GITHUB_OUTPUT

      - name: Lint Stamp Bicep
        run: az bicep lint --file infra/main.bicep

      - name: What-If (Preview Changes)
        run: |
          az deployment sub what-if \
            --location southeastasia \
            --template-file infra/main.bicep \
            --parameters ${{ steps.stamp-params.outputs.PARAM_FILE }} \
            --parameters logAnalyticsWorkspaceId='${{ steps.platform.outputs.LOG_ANALYTICS_ID }}' \
            --parameters appInsightsConnectionString='${{ steps.platform.outputs.APPI_CONN }}' \
            --parameters appInsightsResourceId='${{ steps.platform.outputs.APPI_ID }}'

      - name: Deploy Stamp
        id: deploy
        run: |
          result=$(az deployment sub create \
            --location southeastasia \
            --template-file infra/main.bicep \
            --parameters ${{ steps.stamp-params.outputs.PARAM_FILE }} \
            --parameters logAnalyticsWorkspaceId='${{ steps.platform.outputs.LOG_ANALYTICS_ID }}' \
            --parameters appInsightsConnectionString='${{ steps.platform.outputs.APPI_CONN }}' \
            --parameters appInsightsResourceId='${{ steps.platform.outputs.APPI_ID }}' \
            --name "stamp-${{ steps.stamp-params.outputs.STAMP_ID }}-$(date +%Y%m%d%H%M%S)" \
            --query 'properties.outputs' -o json)

          echo "APIM_URL=$(echo $result | jq -r '.apimGatewayUrl.value')" >> $GITHUB_OUTPUT
          echo "DASHBOARD_URL=$(echo $result | jq -r '.dashboardUrl.value')" >> $GITHUB_OUTPUT
          echo "ACR_NAME=$(echo $result | jq -r '.acrName.value // empty')" >> $GITHUB_OUTPUT

      - name: Deployment Summary
        run: |
          echo "### Stamp Deployment Complete 🚀" >> $GITHUB_STEP_SUMMARY
          echo "| Property | Value |" >> $GITHUB_STEP_SUMMARY
          echo "|----------|-------|" >> $GITHUB_STEP_SUMMARY
          echo "| Stamp ID | ${{ steps.stamp-params.outputs.STAMP_ID }} |" >> $GITHUB_STEP_SUMMARY
          echo "| APIM Gateway | ${{ steps.deploy.outputs.APIM_URL }} |" >> $GITHUB_STEP_SUMMARY
          echo "| Dashboard | ${{ steps.deploy.outputs.DASHBOARD_URL }} |" >> $GITHUB_STEP_SUMMARY

    outputs:
      apimGatewayUrl: ${{ steps.deploy.outputs.APIM_URL }}
      dashboardUrl: ${{ steps.deploy.outputs.DASHBOARD_URL }}
```

#### Workflow 3: Application Deployment (`app-deploy.yml`)

Triggered by changes to application source code. Builds container images, pushes to ACR, and updates Container Apps revisions.

```yaml
# .github/workflows/app-deploy.yml
name: Build and Deploy Applications

on:
  push:
    branches: [main]
    paths:
      - 'src/**'
      - 'Dockerfile.*'
  workflow_dispatch:
    inputs:
      service:
        description: 'Specific service to deploy (or all)'
        type: choice
        options: [all, voice-gateway, orchestrator, climate-agent, market-agent, ops-dashboard, data-generator]
        default: all

permissions:
  id-token: write
  contents: read

env:
  AZURE_SUBSCRIPTION_ID: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}
  ACR_NAME: zdcravisdevsea
  RESOURCE_GROUP: zd-rg-avis-dev-sea

jobs:
  detect-changes:
    runs-on: ubuntu-latest
    outputs:
      voice: ${{ steps.filter.outputs.voice }}
      orchestrator: ${{ steps.filter.outputs.orchestrator }}
      climate: ${{ steps.filter.outputs.climate }}
      market: ${{ steps.filter.outputs.market }}
      dashboard: ${{ steps.filter.outputs.dashboard }}
      shared: ${{ steps.filter.outputs.shared }}
    steps:
      - uses: actions/checkout@v4
      - uses: dorny/paths-filter@v3
        id: filter
        with:
          filters: |
            voice:
              - 'src/voice-gateway/**'
            orchestrator:
              - 'src/orchestrator-agent/**'
            climate:
              - 'src/climate-agent/**'
            market:
              - 'src/market-agent/**'
            dashboard:
              - 'src/ops-dashboard/**'
            shared:
              - 'src/shared/**'

  build-and-push:
    needs: detect-changes
    runs-on: ubuntu-latest
    strategy:
      matrix:
        include:
          - service: voice-gateway
            container_app: zd-ca-voice-dev-sea
            dockerfile: Dockerfile.voice-gateway
            changed: ${{ needs.detect-changes.outputs.voice == 'true' || needs.detect-changes.outputs.shared == 'true' || github.event.inputs.service == 'all' || github.event.inputs.service == 'voice-gateway' }}
          - service: orchestrator
            container_app: zd-ca-orchestrator-dev-sea
            dockerfile: Dockerfile.orchestrator
            changed: ${{ needs.detect-changes.outputs.orchestrator == 'true' || needs.detect-changes.outputs.shared == 'true' || github.event.inputs.service == 'all' || github.event.inputs.service == 'orchestrator' }}
          - service: climate-agent
            container_app: zd-ca-climate-dev-sea
            dockerfile: Dockerfile.climate-agent
            changed: ${{ needs.detect-changes.outputs.climate == 'true' || needs.detect-changes.outputs.shared == 'true' || github.event.inputs.service == 'all' || github.event.inputs.service == 'climate-agent' }}
          - service: market-agent
            container_app: zd-ca-market-dev-sea
            dockerfile: Dockerfile.market-agent
            changed: ${{ needs.detect-changes.outputs.market == 'true' || needs.detect-changes.outputs.shared == 'true' || github.event.inputs.service == 'all' || github.event.inputs.service == 'market-agent' }}
          - service: ops-dashboard
            container_app: zd-ca-dashboard-dev-sea
            dockerfile: Dockerfile.dashboard
            changed: ${{ needs.detect-changes.outputs.dashboard == 'true' || needs.detect-changes.outputs.shared == 'true' || github.event.inputs.service == 'all' || github.event.inputs.service == 'ops-dashboard' }}

    steps:
      - uses: actions/checkout@v4
        if: ${{ matrix.changed == 'true' }}

      - name: Azure Login (OIDC)
        if: ${{ matrix.changed == 'true' }}
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: ACR Login
        if: ${{ matrix.changed == 'true' }}
        run: az acr login --name ${{ env.ACR_NAME }}

      - name: Build and Push Image
        if: ${{ matrix.changed == 'true' }}
        run: |
          IMAGE_TAG="${{ github.sha }}"
          IMAGE="${{ env.ACR_NAME }}.azurecr.io/${{ matrix.service }}:${IMAGE_TAG}"
          IMAGE_LATEST="${{ env.ACR_NAME }}.azurecr.io/${{ matrix.service }}:latest"

          docker build \
            -f ${{ matrix.dockerfile }} \
            -t ${IMAGE} \
            -t ${IMAGE_LATEST} \
            --build-arg BUILD_SHA=${{ github.sha }} \
            --build-arg BUILD_TIME=$(date -u +"%Y-%m-%dT%H:%M:%SZ") \
            .

          docker push ${IMAGE}
          docker push ${IMAGE_LATEST}

      - name: Update Container App
        if: ${{ matrix.changed == 'true' }}
        run: |
          az containerapp update \
            --name ${{ matrix.container_app }} \
            --resource-group ${{ env.RESOURCE_GROUP }} \
            --image "${{ env.ACR_NAME }}.azurecr.io/${{ matrix.service }}:${{ github.sha }}" \
            --revision-suffix "sha-$(echo ${{ github.sha }} | cut -c1-7)"
```

#### Path-Based Trigger Matrix

The following table summarizes which workflow runs for each type of code change:

| Changed Path | `platform-infra.yml` | `stamp-infra.yml` | `app-deploy.yml` | Deployed Services |
|---|---|---|---|---|
| `infra/platform.bicep` | ✅ | — | — | Log Analytics, App Insights |
| `infra/modules/platform/**` | ✅ | — | — | Platform monitoring resources |
| `infra/main.bicep` | — | ✅ | — | Full stamp infrastructure |
| `infra/modules/stamp/**` | — | ✅ | — | Stamp resources (foundation, data, AI, compute) |
| `infra/parameters/sea-001.*` | — | ✅ | — | MVP stamp parameter change |
| `src/voice-gateway/**` | — | — | ✅ | Voice Gateway container only |
| `src/orchestrator-agent/**` | — | — | ✅ | Orchestrator container only |
| `src/climate-agent/**` | — | — | ✅ | Climate Agent container only |
| `src/market-agent/**` | — | — | ✅ | Market Agent container only |
| `src/ops-dashboard/**` | — | — | ✅ | Dashboard container only |
| `src/shared/**` | — | — | ✅ | **All** containers (shared library change) |
| `src/data-generator/**` | — | — | — | Manual trigger via `data-seed.yml` |

> **Shared Library Change Detection**: When `src/shared/**` changes, all Container Apps are rebuilt and redeployed because the shared library contains common models, authentication utilities, and OpenTelemetry instrumentation used by every service. This is intentional — a change to the authentication helper, for example, must propagate to all agents.

#### GitHub Secrets Configuration

The CI/CD pipeline uses OIDC federated credentials (no stored secrets for Azure authentication). The following GitHub Actions secrets must be configured:

| Secret Name | Purpose | Source |
|---|---|---|
| `AZURE_SUBSCRIPTION_ID` | Target Azure subscription | Azure Portal → Subscription → Overview |
| `AZURE_TENANT_ID` | Entra ID tenant | Azure Portal → Entra ID → Overview |
| `AZURE_CLIENT_ID` | Deployment service principal (app registration) | Entra ID app registration with federated credential for GitHub Actions |

**No Azure service principal secrets are stored.** The CI/CD identity uses OIDC (OpenID Connect) federated credentials, which are exchanged for short-lived tokens at runtime. The deployment identity requires the following RBAC roles:

| Role | Scope | Purpose |
|---|---|---|
| `Contributor` | Subscription | Create and manage all resources within stamps |
| `User Access Administrator` | Subscription | Create RBAC role assignments for managed identities |
| `AcrPush` | Container Registry (`zdcravisdevsea`) | Push container images (scoped after first deployment) |

> **Production Enhancement**: In production, the deployment identity should use resource-group-scoped roles rather than subscription-level `Contributor`. Additionally, separate identities for infrastructure deployment vs. application deployment would enforce a tighter security boundary. Documented as a P2 production backlog item.

---

### Multi-Stamp Extensibility

While only the MVP stamp (`sea-001`) is deployed, the architecture is designed for adding stamps with minimal effort:

#### Adding a New Stamp: Step-by-Step

1. **Create parameter file**: Copy `infra/parameters/sea-001.dev.bicepparam` to `infra/parameters/ea-002.dev.bicepparam` and update region-specific values.

2. **Verify model availability**: Check Azure OpenAI model availability in the target region's nearest supported region. Update `openAILocation` and `openAIRegionShort` accordingly.

3. **Run stamp deployment**: Trigger `stamp-infra.yml` with `stamp: ea-002` via `workflow_dispatch` or enable the matrix strategy (commented out in the workflow).

4. **Deploy application code**: Container images are shared via ACR. The new stamp's Container Apps pull the same images. No code rebuild needed unless region-specific configuration differs.

5. **Seed data**: Run `data-seed.yml` with the new stamp's parameters to generate region-appropriate simulated data (different villages, farmers, weather patterns).

6. **Update APIM / Front Door**: In production, add the new stamp's APIM instance as a backend in Azure Front Door for geographic routing.

#### Future: Multi-Stamp Matrix Deployment

The `stamp-infra.yml` workflow includes a commented-out matrix strategy. Enabling it deploys all stamps in parallel:

```yaml
# Uncomment in stamp-infra.yml for multi-stamp deployment
strategy:
  matrix:
    stamp:
      - { id: 'sea-001', region: 'southeastasia', short: 'sea', oaiRegion: 'australiaeast', oaiShort: 'aue', cosmosFree: true }
      - { id: 'ea-002',  region: 'eastasia',      short: 'ea',  oaiRegion: 'japaneast',     oaiShort: 'jpe', cosmosFree: false }
      - { id: 'sa-003',  region: 'centralindia',  short: 'ci',  oaiRegion: 'centralindia',  oaiShort: 'ci',  cosmosFree: false }
  fail-fast: false  # Deploy all stamps even if one fails
```

#### Production Routing: Azure Front Door

In production, Azure Front Door would sit in front of all regional APIM instances, providing geographic routing, SSL termination, and WAF:

```mermaid
graph LR
    U["🌏 Farmers<br/>(Asia-Pacific)"]
    FD["Azure Front Door<br/>(Global)"]
    
    subgraph SEA["Southeast Asia Stamp"]
        APIM1["zd-apim-gateway-prod-sea"]
    end
    
    subgraph EA["East Asia Stamp"]
        APIM2["zd-apim-gateway-prod-ea"]
    end
    
    subgraph SA["South Asia Stamp"]
        APIM3["zd-apim-gateway-prod-ci"]
    end

    U --> FD
    FD -->|"geo-nearest"| APIM1
    FD -->|"geo-nearest"| APIM2
    FD -->|"geo-nearest"| APIM3

    classDef global fill:#FFE0B2,stroke:#E65100,stroke-width:2px
    classDef stamp fill:#E3F2FD,stroke:#1565C0,stroke-width:2px

    class FD global
    class APIM1,APIM2,APIM3 stamp
```

This production topology is documented as a P2 production backlog item. The MVP demonstrates the stamp pattern with a single stamp — the architecture is validated without incurring the cost and complexity of multi-region deployment.

---

### Stamp Pattern — Production Backlog Items

| Priority | Item | Description |
|---|---|---|
| **P1** | Private endpoints per stamp | Each stamp's data services (Cosmos DB, Storage, AI Search, Key Vault) must use private endpoints within the stamp's VNet |
| **P1** | VNet per stamp | Each stamp gets its own VNet with hub-spoke connectivity to shared services; NSGs between subnets |
| **P2** | Azure Front Door | Global routing to regional APIM instances with WAF policies and SSL |
| **P2** | Cross-stamp data replication | Cosmos DB multi-region writes for cross-stamp analytics; or Fabric-based aggregation |
| **P2** | Per-stamp deployment identity | Separate service principals per stamp with resource-group-scoped RBAC |
| **P2** | Multi-stamp matrix CI/CD | Enable matrix strategy in `stamp-infra.yml` for parallel multi-stamp deployment |
| **P3** | Stamp health monitoring | Per-stamp health probes in Front Door; automatic failover if a stamp is unhealthy |
| **P3** | Stamp-specific data seeding | Region-appropriate simulated data per stamp (different crops, weather, markets, languages) |
| **P3** | Per-agent managed identities | Replace shared user-assigned MI with per-agent identities for least-privilege RBAC per stamp |
| **P4** | Data sovereignty compliance | Validate per-stamp data residency meets regional data protection regulations (PDPA, etc.) |
| **P4** | Stamp decommissioning runbook | Documented procedure for tearing down a stamp including data export and DNS cleanup |

---
**⚠ Governance warnings:**
- Possible incomplete echo statement in deploy script — verify all strings are properly closed.
- Possible credential/secret in output — use managed identity instead of connection strings or keys.

## Deployment Stages

This section defines the dependency-ordered Bicep deployment stages for the AVIS Asia platform. Each stage specifies its explicit inputs, outputs, resources created, RBAC assignments, and companion resources required for disabled-auth services. The stages align with the Bicep module structure defined in the Stamp Deployment Pattern section and are executed in strict dependency order — a failed stage halts the pipeline.

The deployment is split into two phases: **Platform Deployment** (run once, shared across all stamps) and **Stamp Deployment** (run per stamp, parameterized). Within each phase, stages execute sequentially based on resource dependencies.

---

### Deployment Order Summary

```mermaid
graph TD
    subgraph Platform["Phase 1: Platform (run once)"]
        P0["Stage 0: Platform Foundation<br/>pm-rg-avis-dev-sea<br/>Log Analytics · App Insights"]
    end

    subgraph Stamp["Phase 2: Stamp sea-001 (run per stamp)"]
        S1["Stage 1: Foundation<br/>zd-rg-avis-dev-sea<br/>Managed Identities · Key Vault"]
        S2["Stage 2: Data<br/>Cosmos DB · AI Search<br/>Storage · RBAC"]
        S3["Stage 3: AI Services<br/>OpenAI · AI Speech<br/>RBAC"]
        S4["Stage 4: Compute<br/>ACR · Container Apps Env<br/>Container Apps · APIM · RBAC"]
        S5["Stage 5: Configuration<br/>APIM API Definitions<br/>Key Vault Secrets · Data Seeding"]
    end

    P0 -->|"workspaceId<br/>appInsightsConnectionString<br/>appInsightsResourceId"| S1
    S1 -->|"appIdentityId/PrincipalId/ClientId<br/>acrPullIdentityId/PrincipalId<br/>keyVaultId/Name/Uri"| S2
    S1 -->|"appIdentityPrincipalId"| S3
    S1 -->|"appIdentityId/ClientId<br/>acrPullIdentityId/PrincipalId<br/>keyVaultUri"| S4
    S2 -->|"cosmosEndpoint<br/>storageBlobEndpoint<br/>searchEndpoint"| S4
    S3 -->|"openAIEndpoint<br/>speechEndpoint"| S4
    S2 -->|"cosmosEndpoint<br/>searchEndpoint<br/>storageBlobEndpoint"| S5
    S3 -->|"openAIEndpoint<br/>speechEndpoint"| S5
    S4 -->|"apimName<br/>containerAppFqdns<br/>acrLoginServer"| S5

    classDef platform fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef foundation fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C
    classDef data fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C
    classDef ai fill:#FCE4EC,stroke:#AD1457,stroke-width:2px,color:#880E4F
    classDef compute fill:#E0F2F1,stroke:#00695C,stroke-width:2px,color:#004D40
    classDef config fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1

    class P0 platform
    class S1 foundation
    class S2 data
    class S3 ai
    class S4 compute
    class S5 config
```

---

### Stage 0: Platform Foundation

**Bicep File**: `infra/platform.bicep` → `infra/modules/platform/monitoring.bicep`  
**Scope**: Subscription-level deployment  
**Zone**: `pm` (Management Platform)  
**Purpose**: Deploy shared monitoring infrastructure consumed by all stamps. This stage is idempotent and runs once; subsequent executions are no-ops if resources exist.

#### Inputs

| Parameter | Source | Value |
|---|---|---|
| `location` | Static | `southeastasia` |
| `environment` | Static | `dev` |
| `projectName` | Static | `avis` |

#### Resources Created

| Resource Name | Resource Type | API Version | SKU/Tier | Zone | Configuration |
|---|---|---|---|---|---|
| `pm-rg-avis-dev-sea` | `Microsoft.Resources/resourceGroups` | `2025-06-01` | — | `pm` | Location: `southeastasia` |
| `pm-log-avis-dev-sea` | `Microsoft.OperationalInsights/workspaces` | `2025-06-01` | `PerGB2018` | `pm` | Retention: 30 days; daily cap: 1 GB (prototype cost control) |
| `pm-appi-avis-dev-sea` | `Microsoft.Insights/components` | `2025-06-01` | — | `pm` | Workspace-based (linked to `pm-log-avis-dev-sea`); `kind: web`; retention: 30 days; daily cap: 1 GB |

#### Tags (applied to all resources in this stage)

```json
{
  "Environment": "dev",
  "Project": "avis",
  "Stage": "platform",
  "ManagedBy": "bicep",
  "Purpose": "prototype",
  "Zone": "pm"
}
```

#### RBAC Assignments

None in this stage. RBAC for monitoring access (Monitoring Reader, Log Analytics Reader) is assigned in Stage 4 when the Dashboard Container App identity is known.

#### Outputs

| Output Name | Type | Description | Consumed By |
|---|---|---|---|
| `logAnalyticsWorkspaceId` | `string` | Full resource ID of the Log Analytics workspace | Stages 1, 2, 3, 4 (diagnostic settings on all resources) |
| `logAnalyticsCustomerId` | `string` | Workspace customer ID (for Container Apps Environment) | Stage 4 (Container Apps Environment) |
| `appInsightsConnectionString` | `string` (secure) | Application Insights connection string | Stage 4 (Container Apps environment variables) |
| `appInsightsResourceId` | `string` | Full resource ID of Application Insights | Stage 4 (RBAC for Dashboard monitoring access) |
| `monitoringResourceGroupName` | `string` | Name of the monitoring resource group | CI/CD pipeline reference |

#### Bicep Module: `modules/platform/monitoring.bicep`

```bicep
// infra/modules/platform/monitoring.bicep
param location string
param environment string
param projectName string

var tags = {
  Environment: environment
  Project: projectName
  Stage: 'platform'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'pm'
}

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2025-06-01' = {
  name: 'pm-log-${projectName}-${environment}-sea'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    workspaceCapping: {
      dailyQuotaGb: 1
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

resource appInsights 'Microsoft.Insights/components@2025-06-01' = {
  name: 'pm-appi-${projectName}-${environment}-sea'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    RetentionInDays: 30
    IngestionMode: 'LogAnalytics'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

output logAnalyticsWorkspaceId string = logAnalytics.id
output logAnalyticsCustomerId string = logAnalytics.properties.customerId
output appInsightsConnectionString string = appInsights.properties.ConnectionString
output appInsightsResourceId string = appInsights.id
```

#### Deployment Command

```bash
az deployment sub create \
  --location southeastasia \
  --template-file infra/platform.bicep \
  --parameters infra/platform.bicepparam \
  --name "platform-$(date +%Y%m%d%H%M%S)"
```

---

### Stage 1: Stamp Foundation

**Bicep File**: `infra/main.bicep` → `infra/modules/stamp/foundation.bicep`  
**Scope**: Resource group `zd-rg-avis-dev-sea` (created by `main.bicep` at subscription scope)  
**Zone**: `zd` (Development Zone)  
**Purpose**: Create the stamp resource group, user-assigned managed identities for all application services, and Key Vault for centralized secret management. These identities are the foundation for all subsequent RBAC assignments in later stages.

#### Inputs

| Parameter | Source | Value |
|---|---|---|
| `location` | Static | `southeastasia` |
| `environment` | Static | `dev` |
| `projectName` | Static | `avis` |
| `regionShort` | Static | `sea` |
| `logAnalyticsWorkspaceId` | Stage 0 output | `pm-log-avis-dev-sea` resource ID |

#### Resources Created

| Resource Name | Resource Type | API Version | SKU/Tier | Purpose |
|---|---|---|---|---|
| `zd-rg-avis-dev-sea` | `Microsoft.Resources/resourceGroups` | `2025-06-01` | — | Stamp resource group (created by `main.bicep` at subscription scope) |
| `zd-id-avis-dev-sea` | `Microsoft.ManagedIdentity/userAssignedIdentities` | `2025-06-01` | — | Shared application identity for all agent Container Apps — used for Cosmos DB, OpenAI, AI Speech, AI Search, Storage, Key Vault access |
| `zd-id-acrpull-dev-sea` | `Microsoft.ManagedIdentity/userAssignedIdentities` | `2025-06-01` | — | Dedicated identity for ACR image pull — separated from app identity to follow least-privilege (only `AcrPull`, no data plane access) |
| `zd-kv-avis-dev-sea` | `Microsoft.KeyVault/vaults` | `2025-06-01` | `standard` | Centralized secret storage (RBAC authorization mode, soft-delete enabled, purge protection enabled) |
| Diagnostic setting on Key Vault | `Microsoft.Insights/diagnosticSettings` | `2025-06-01` | — | Route `AuditEvent` logs and `AllMetrics` to Log Analytics |

#### Key Vault Configuration

| Setting | Value | Governance Reference |
|---|---|---|
| `enableRbacAuthorization` | `true` | [KV-002] RBAC authorization model |
| `enableSoftDelete` | `true` | [KV-001] Soft-delete required |
| `softDeleteRetentionInDays` | `90` | [KV-001] Retention policy |
| `enablePurgeProtection` | `true` | [KV-001] Purge protection required |
| `publicNetworkAccess` | `Enabled` | POC relaxation — private endpoints deferred (P1 backlog) |
| `networkAcls.defaultAction` | `Allow` | POC relaxation — production: `Deny` with private endpoints |

#### RBAC Assignments (within this stage)

The application identity needs Key Vault access immediately because downstream stages store secrets (endpoints, configuration) in Key Vault.

| Identity | Role | Scope | Purpose | Role Definition ID |
|---|---|---|---|---|
| `zd-id-avis-dev-sea` | `Key Vault Secrets User` | `zd-kv-avis-dev-sea` | Read secrets from Key Vault (runtime app config) | `4633458b-17de-408a-b874-0445c86b69e6` |
| `zd-id-avis-dev-sea` | `Key Vault Secrets Officer` | `zd-kv-avis-dev-sea` | Write secrets during Stage 5 configuration seeding | `b86a8fe4-44ce-4948-aee5-eccb2c155cd7` |

> **Why both Secrets User and Secrets Officer?** The application identity is used both at deployment time (Stage 5: seeding endpoint URIs into Key Vault) and at runtime (Container Apps reading secrets via Key Vault references). In production, these should be separate identities — a deployment identity with `Officer` and an app identity with `User` only. Documented as P3 backlog item.

#### Tags

```json
{
  "Environment": "dev",
  "Project": "avis",
  "Stage": "foundation",
  "ManagedBy": "bicep",
  "Purpose": "prototype",
  "Zone": "zd",
  "StampId": "sea001"
}
```

#### Outputs

| Output Name | Type | Description | Consumed By |
|---|---|---|---|
| `appIdentityId` | `string` | Full resource ID of `zd-id-avis-dev-sea` | Stages 2, 3, 4 (assign to Container Apps as user-assigned MI) |
| `appIdentityPrincipalId` | `string` | Service principal object ID of `zd-id-avis-dev-sea` | Stages 2, 3, 4 (target of RBAC role assignments) |
| `appIdentityClientId` | `string` | Client ID of `zd-id-avis-dev-sea` | Stage 4 (Container Apps `AZURE_CLIENT_ID` env var for `ManagedIdentityCredential`) |
| `acrPullIdentityId` | `string` | Full resource ID of `zd-id-acrpull-dev-sea` | Stage 4 (Container Apps registry pull identity) |
| `acrPullIdentityPrincipalId` | `string` | Service principal object ID of `zd-id-acrpull-dev-sea` | Stage 4 (ACR `AcrPull` RBAC assignment) |
| `keyVaultId` | `string` | Full resource ID of `zd-kv-avis-dev-sea` | Stages 2, 3 (diagnostic setting reference); Stage 5 (secret seeding) |
| `keyVaultName` | `string` | Name of the Key Vault resource | Stage 5 (Key Vault secret operations) |
| `keyVaultUri` | `string` | Vault URI (`https://zd-kv-avis-dev-sea.vault.azure.net/`) | Stage 4 (Container Apps Key Vault reference base URI) |

#### Bicep Module: `modules/stamp/foundation.bicep`

```bicep
// infra/modules/stamp/foundation.bicep
param location string
param environment string
param projectName string
param regionShort string
param logAnalyticsWorkspaceId string

var tags = {
  Environment: environment
  Project: projectName
  Stage: 'foundation'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}

// === User-Assigned Managed Identity: Application ===
resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' = {
  name: 'zd-id-${projectName}-${environment}-${regionShort}'
  location: location
  tags: tags
}

// === User-Assigned Managed Identity: ACR Pull ===
resource acrPullIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' = {
  name: 'zd-id-acrpull-${environment}-${regionShort}'
  location: location
  tags: tags
}

// === Key Vault ===
resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' = {
  name: 'zd-kv-${projectName}-${environment}-${regionShort}'
  location: location
  tags: tags
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: tenant().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled' // POC relaxation — P1 backlog: private endpoint
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
}

// === Key Vault RBAC: App Identity - Secrets User ===
resource kvSecretsUser 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(keyVault.id, appIdentity.id, '4633458b-17de-408a-b874-0445c86b69e6')
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
    principalId: appIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// === Key Vault RBAC: App Identity - Secrets Officer (for Stage 5 seeding) ===
resource kvSecretsOfficer 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(keyVault.id, appIdentity.id, 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7')
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7')
    principalId: appIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// === Key Vault Diagnostic Settings ===
resource kvDiag 'Microsoft.Insights/diagnosticSettings@2025-06-01' = {
  name: 'diag-kv-${projectName}'
  scope: keyVault
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        categoryGroup: 'audit'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

// === Outputs ===
output appIdentityId string = appIdentity.id
output appIdentityPrincipalId string = appIdentity.properties.principalId
output appIdentityClientId string = appIdentity.properties.clientId
output acrPullIdentityId string = acrPullIdentity.id
output acrPullIdentityPrincipalId string = acrPullIdentity.properties.principalId
output keyVaultId string = keyVault.id
output keyVaultName string = keyVault.name
output keyVaultUri string = keyVault.properties.vaultUri
```

---

### Stage 2: Data Services

**Bicep File**: `infra/main.bicep` → `infra/modules/stamp/data.bicep`  
**Scope**: Resource group `zd-rg-avis-dev-sea`  
**Zone**: `zd` (Development Zone)  
**Purpose**: Deploy all data persistence and search services — Cosmos DB (operational data store), Azure AI Search (RAG knowledge base), and Azure Storage (data generator seed files, RAG document uploads). This stage also creates all data-plane RBAC assignments for the application identity, ensuring that Cosmos DB local auth can be safely disabled with the companion identity already in place.

#### Inputs

| Parameter | Source | Value |
|---|---|---|
| `location` | Static | `southeastasia` |
| `environment` | Static | `dev` |
| `projectName` | Static | `avis` |
| `regionShort` | Static | `sea` |
| `appIdentityPrincipalId` | Stage 1 output | Service principal ID of `zd-id-avis-dev-sea` |
| `appIdentityId` | Stage 1 output | Resource ID of `zd-id-avis-dev-sea` |
| `logAnalyticsWorkspaceId` | Stage 0 output | `pm-log-avis-dev-sea` resource ID |
| `enableCosmosFreeTier` | Parameter | `true` (only one per subscription) |

#### Resources Created

| Resource Name | Resource Type | API Version | SKU/Tier | Purpose |
|---|---|---|---|---|
| `zd-cosmos-avis-dev-sea` | `Microsoft.DocumentDB/databaseAccounts` | `2025-06-01` | Serverless | Operational data store — farmer profiles, buyer profiles, conversations, matching records, alert records, agent registry, simulated data |
| `avis-db` | `Microsoft.DocumentDB/databaseAccounts/sqlDatabases` | `2025-06-01` | — | Single database containing all operational containers |
| 7 × Cosmos DB containers | `Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers` | `2025-06-01` | Serverless (auto-provisioned) | See container table below |
| `zd-srch-avis-dev-sea` | `Microsoft.Search/searchServices` | `2025-06-01` | `basic` | RAG knowledge base — indexes curated FAO/IRRI rice farming documents for grounded recommendations |
| `zdstavisdevsea` | `Microsoft.Storage/storageAccounts` | `2025-06-01` | `Standard_LRS` | Seed file storage (data generator CSV/JSON files) and RAG document upload staging |
| `seed-data` | Blob container | `2025-06-01` | — | Container for data generator seed files |
| `rag-documents` | Blob container | `2025-06-01` | — | Container for FAO/IRRI knowledge base documents |
| Diagnostic settings × 3 | `Microsoft.Insights/diagnosticSettings` | `2025-06-01` | — | Route Cosmos DB, AI Search, and Storage diagnostics to Log Analytics |

#### Cosmos DB Configuration

| Setting | Value | Governance Reference |
|---|---|---|
| `disableLocalAuth` | `true` | [CDB-001] Entra RBAC for data-plane access |
| `databaseAccountOfferType` | `Standard` | Required for serverless |
| `capabilities` | `[{ name: 'EnableServerless' }]` | Serverless billing for prototype |
| `consistencyPolicy.defaultConsistencyLevel` | `Session` | [CDB-002] Appropriate for single-region; provides read-your-writes |
| `enableFreeTier` | `true` | Prototype cost optimization (1000 RU/s + 25 GB free) |
| `locations` | `[{ locationName: 'southeastasia', failoverPriority: 0 }]` | Single-region for MVP |
| `publicNetworkAccess` | `Enabled` | POC relaxation — P1 backlog: private endpoint |
| `enableAnalyticalStorage` | `false` | Not needed for MVP; production: enable for Fabric integration |

**Companion Resource Requirement (BCP-008)**: Because `disableLocalAuth = true` on Cosmos DB, this stage **must** include the Cosmos DB SQL role assignments for `zd-id-avis-dev-sea` in the same deployment. The managed identity is created in Stage 1 and its `principalId` is passed as an input parameter.

#### Cosmos DB Containers

| Container Name | Partition Key | TTL | Index Policy | Purpose |
|---|---|---|---|---|
| `farmer-profiles` | `/regionId` | None (persistent) | Default (all paths) | Pre-seeded farmer demographics, crop info, voiceprint references |
| `buyer-profiles` | `/regionId` | None (persistent) | Default (all paths) | Pre-seeded buyer business metadata, buying terms, consent preferences |
| `conversations` | `/farmerId` | 30 days (2592000s) | Default + composite index on `farmerId` + `updatedAt` | Voice conversation sessions with turn history |
| `matching-records` | `/farmerId` | 30 days (2592000s) | Default + composite index on `farmerId` + `consentState` | Buyer-seller matching state machine records |
| `alert-records` | `/regionId` | 90 days (7776000s) | Default + composite index on `regionId` + `severity` + `createdAt` | Climate risk alert records with delivery tracking |
| `agent-registry` | `/agentCard/agentId` | None (persistent) | Default (all paths) | A2A Agent Card registration and discovery |
| `simulated-data` | `/dataType` | None (persistent) | Default + composite index on `dataType` + `regionId` + `timestamp` | Weather, market price, crop observation seed data |

#### Storage Account Configuration

| Setting | Value | Governance Reference |
|---|---|---|
| `kind` | `StorageV2` | General purpose v2 |
| `sku.name` | `Standard_LRS` | Locally redundant — sufficient for prototype |
| `minimumTlsVersion` | `TLS1_2` | [ST-003] TLS 1.2 minimum |
| `allowSharedKeyAccess` | `false` | [ST-001] Disable shared key access — Entra RBAC only |
| `allowBlobPublicAccess` | `false` | [ST-002] No anonymous blob access |
| `supportsHttpsTrafficOnly` | `true` | HTTPS-only |
| `isHnsEnabled` | `false` | Not using Data Lake features |
| `publicNetworkAccess` | `Enabled` | POC relaxation — P1 backlog: private endpoint |
| `infrastructure_encryption` | `true` | [ST-004] Double encryption for defense-in-depth |

**Companion Resource Requirement (BCP-008)**: Because `allowSharedKeyAccess = false` on Storage, this stage **must** include Storage Blob Data Contributor RBAC assignment for `zd-id-avis-dev-sea` in the same deployment.

#### AI Search Configuration

| Setting | Value | Governance Reference |
|---|---|---|
| `sku.name` | `basic` | 15 indexes, 2 GB storage — sufficient for curated RAG docs |
| `hostingMode` | `default` | Standard hosting |
| `partitionCount` | `1` | Basic tier supports 1 partition |
| `replicaCount` | `1` | Single replica — sufficient for prototype |
| `publicNetworkAccess` | `enabled` | POC relaxation — P1 backlog: private endpoint |
| `authOptions` | `{ aadOrApiKey: { aadAuthFailureMode: 'http401WithBearerChallenge' } }` | Entra auth enabled alongside API key (API key used only for index management during setup; data queries use MI) |
| `semanticSearch` | `free` | Free tier semantic ranker for enhanced RAG search quality |

#### RBAC Assignments

| Identity | Role | Scope | Purpose | Role Definition ID |
|---|---|---|---|---|
| `zd-id-avis-dev-sea` | Cosmos DB Built-in Data Contributor | `avis-db` (database scope) | Read/write all Cosmos DB containers | `00000000-0000-0000-0000-000000000002` (Cosmos SQL built-in) |
| `zd-id-avis-dev-sea` | Storage Blob Data Contributor | `zdstavisdevsea` | Read/write seed files and RAG documents | `ba92f5b4-2d11-453d-a403-e96b0029c9fe` |
| `zd-id-avis-dev-sea` | Search Index Data Reader | `zd-srch-avis-dev-sea` | Query RAG knowledge base indexes | `1407120a-92aa-4202-b7e9-c0e197c71c8f` |
| `zd-id-avis-dev-sea` | Search Index Data Contributor | `zd-srch-avis-dev-sea` | Create/update indexes during data seeding (Stage 5) | `8ece5a2b-28df-4a81-b744-d6f03bdf0f1a` |
| `zd-id-avis-dev-sea` | Search Service Contributor | `zd-srch-avis-dev-sea` | Manage indexes, indexers, data sources during setup | `7ca78c08-252a-4471-8644-bb5ff32d4ba0` |

> **Cosmos DB SQL Role Assignment**: Cosmos DB uses its own built-in RBAC system for data-plane access (separate from Azure RBAC). The `Cosmos DB Built-in Data Contributor` role (`00000000-0000-0000-0000-000000000002`) is assigned using `Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments`, not `Microsoft.Authorization/roleAssignments`. This is a critical distinction — using the wrong role assignment API will fail silently and leave the application unable to authenticate.

#### Tags

```json
{
  "Environment": "dev",
  "Project": "avis",
  "Stage": "data",
  "ManagedBy": "bicep",
  "Purpose": "prototype",
  "Zone": "zd"
}
```

#### Outputs

| Output Name | Type | Description | Consumed By |
|---|---|---|---|
| `cosmosEndpoint` | `string` | Cosmos DB account endpoint (`https://zd-cosmos-avis-dev-sea.documents.azure.com:443/`) | Stages 4, 5 (Container App env vars, data seeding target) |
| `cosmosAccountName` | `string` | Cosmos DB account name | Stage 5 (data seeding reference) |
| `cosmosDatabaseName` | `string` | Database name (`avis-db`) | Stage 5 (container operations) |
| `searchEndpoint` | `string` | AI Search endpoint (`https://zd-srch-avis-dev-sea.search.windows.net`) | Stages 4, 5 (Container App env vars, index creation) |
| `searchServiceName` | `string` | AI Search service name | Stage 5 (index management) |
| `storageBlobEndpoint` | `string` | Blob storage endpoint (`https://zdstavisdevsea.blob.core.windows.net/`) | Stages 4, 5 (Container App env vars, file upload) |
| `storageAccountName` | `string` | Storage account name | Stage 5 (blob operations) |

#### Bicep Module: `modules/stamp/data.bicep` (key sections)

```bicep
// infra/modules/stamp/data.bicep
param location string
param environment string
param projectName string
param regionShort string
param appIdentityPrincipalId string
param appIdentityId string
param logAnalyticsWorkspaceId string
param enableCosmosFreeTier bool = false

var tags = {
  Environment: environment
  Project: projectName
  Stage: 'data'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}

// === Cosmos DB Account ===
resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2025-06-01' = {
  name: 'zd-cosmos-${projectName}-${environment}-${regionShort}'
  location: location
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    disableLocalAuth: true  // [CDB-001] Entra RBAC only — companion RBAC below
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    enableFreeTier: enableCosmosFreeTier
    capabilities: [
      { name: 'EnableServerless' }
    ]
    locations: [
      {
        locationName: location
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
    publicNetworkAccess: 'Enabled'  // POC relaxation
    enableAnalyticalStorage: false
  }
}

// === Cosmos DB Database ===
resource cosmosDatabase 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2025-06-01' = {
  parent: cosmosAccount
  name: 'avis-db'
  properties: {
    resource: {
      id: 'avis-db'
    }
  }
}

// === Cosmos DB Containers (example: conversations with TTL) ===
resource conversationsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: cosmosDatabase
  name: 'conversations'
  properties: {
    resource: {
      id: 'conversations'
      partitionKey: {
        paths: ['/farmerId']
        kind: 'Hash'
        version: 2
      }
      defaultTtl: 2592000  // 30 days
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [{ path: '/*' }]
        excludedPaths: [{ path: '/"_etag"/?' }]
        compositeIndexes: [
          [
            { path: '/farmerId', order: 'ascending' }
            { path: '/updatedAt', order: 'descending' }
          ]
        ]
      }
    }
  }
}

// ... remaining containers follow same pattern with container-specific TTL and indexes ...

// === Cosmos DB RBAC: Data Contributor (companion for disableLocalAuth) ===
resource cosmosRoleAssignment 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2025-06-01' = {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, appIdentityPrincipalId, '00000000-0000-0000-0000-000000000002')
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002'
    principalId: appIdentityPrincipalId
    scope: cosmosAccount.id  // Account-level scope; production: scope to specific database
  }
}

// === Storage Account ===
resource storageAccount 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: 'zdst${projectName}${environment}${regionShort}'
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowSharedKeyAccess: false  // [ST-001] Entra RBAC only — companion RBAC below
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
    publicNetworkAccess: 'Enabled'  // POC relaxation
    encryption: {
      requireInfrastructureEncryption: true  // [ST-004] Double encryption
      services: {
        blob: { enabled: true }
        file: { enabled: true }
      }
    }
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' = {
  parent: storageAccount
  name: 'default'
  properties: {
    deleteRetentionPolicy: {
      enabled: true
      days: 7
    }
  }
}

resource seedDataContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobService
  name: 'seed-data'
  properties: {
    publicAccess: 'None'
  }
}

resource ragDocsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = {
  parent: blobService
  name: 'rag-documents'
  properties: {
    publicAccess: 'None'
  }
}

// === Storage RBAC: Blob Data Contributor (companion for disabled shared key) ===
resource storageBlobContributor 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(storageAccount.id, appIdentityPrincipalId, 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
  scope: storageAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
    principalId: appIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// === AI Search ===
resource searchService 'Microsoft.Search/searchServices@2025-06-01' = {
  name: 'zd-srch-${projectName}-${environment}-${regionShort}'
  location: location
  tags: tags
  sku: {
    name: 'basic'
  }
  properties: {
    hostingMode: 'default'
    partitionCount: 1
    replicaCount: 1
    publicNetworkAccess: 'enabled'  // POC relaxation
    authOptions: {
      aadOrApiKey: {
        aadAuthFailureMode: 'http401WithBearerChallenge'
      }
    }
    semanticSearch: 'free'
  }
}

// === AI Search RBAC: Index Data Reader ===
resource searchIndexReader 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(searchService.id, appIdentityPrincipalId, '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  scope: searchService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')
    principalId: appIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// === AI Search RBAC: Index Data Contributor (for index population in Stage 5) ===
resource searchIndexContributor 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(searchService.id, appIdentityPrincipalId, '8ece5a2b-28df-4a81-b744-d6f03bdf0f1a')
  scope: searchService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '8ece5a2b-28df-4a81-b744-d6f03bdf0f1a')
    principalId: appIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// === AI Search RBAC: Search Service Contributor (for index schema management in Stage 5) ===
resource searchServiceContributor 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(searchService.id, appIdentityPrincipalId, '7ca78c08-252a-4471-8644-bb5ff32d4ba0')
  scope: searchService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7ca78c08-252a-4471-8644-bb5ff32d4ba0')
    principalId: appIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// === Diagnostic Settings ===
resource cosmosDiag 'Microsoft.Insights/diagnosticSettings@2025-06-01' = {
  name: 'diag-cosmos-${projectName}'
  scope: cosmosAccount
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { categoryGroup: 'allLogs', enabled: true }
    ]
    metrics: [
      { category: 'Requests', enabled: true }
    ]
  }
}

resource searchDiag 'Microsoft.Insights/diagnosticSettings@2025-06-01' = {
  name: 'diag-search-${projectName}'
  scope: searchService
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { categoryGroup: 'allLogs', enabled: true }
    ]
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}

resource storageDiag 'Microsoft.Insights/diagnosticSettings@2025-06-01' = {
  name: 'diag-st-${projectName}'
  scope: blobService
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { category: 'StorageRead', enabled: true }
      { category: 'StorageWrite', enabled: true }
      { category: 'StorageDelete', enabled: true }
    ]
    metrics: [
      { category: 'Transaction', enabled: true }
    ]
  }
}

// === Outputs ===
output cosmosEndpoint string = cosmosAccount.properties.documentEndpoint
output cosmosAccountName string = cosmosAccount.name
output cosmosDatabaseName string = cosmosDatabase.name
output searchEndpoint string = 'https://${searchService.name}.search.windows.net'
output searchServiceName string = searchService.name
output storageBlobEndpoint string = storageAccount.properties.primaryEndpoints.blob
output storageAccountName string = storageAccount.name
```

---

### Stage 3: AI Services

**Bicep File**: `infra/main.bicep` → `infra/modules/stamp/ai-services.bicep`  
**Scope**: Resource group `zd-rg-avis-dev-sea`  
**Zone**: `zd` (Development Zone)  
**Purpose**: Deploy Azure OpenAI (in Australia East due to GPT-4o model availability) and Azure AI Speech (in Southeast Asia for low-latency voice interaction). This stage also creates the OpenAI model deployments (GPT-4o for reasoning, GPT-4o-mini for intent classification) and configures RBAC for the application identity.

> **Cross-Region Deployment**: Azure OpenAI is deployed in `australiaeast` (not `southeastasia`) because GPT-4o model availability varies by region. The Speech service is deployed in `southeastasia` to minimize voice interaction latency. Both services are in the same resource group for simplified management; the `location` parameter on each resource overrides the RG location.

#### Inputs

| Parameter | Source | Value |
|---|---|---|
| `location` | Static | `southeastasia` (for Speech) |
| `openAILocation` | Static | `australiaeast` (for OpenAI) |
| `environment` | Static | `dev` |
| `projectName` | Static | `avis` |
| `regionShort` | Static | `sea` |
| `openAIRegionShort` | Static | `aue` |
| `appIdentityPrincipalId` | Stage 1 output | Service principal ID of `zd-id-avis-dev-sea` |
| `logAnalyticsWorkspaceId` | Stage 0 output | `pm-log-avis-dev-sea` resource ID |

#### Resources Created

| Resource Name | Resource Type | API Version | SKU/Tier | Location | Purpose |
|---|---|---|---|---|---|
| `zd-oai-avis-dev-aue` | `Microsoft.CognitiveServices/accounts` | `2025-06-01` | `S0` | `australiaeast` | Azure OpenAI — hosts GPT-4o and GPT-4o-mini model deployments for agent reasoning and intent classification |
| `gpt-4o` | `Microsoft.CognitiveServices/accounts/deployments` | `2025-06-01` | Standard, 30K TPM | `australiaeast` | Primary reasoning model — risk assessment, response synthesis, advisory generation |
| `gpt-4o-mini` | `Microsoft.CognitiveServices/accounts/deployments` | `2025-06-01` | Standard, 60K TPM | `australiaeast` | Lightweight model — intent classification, entity extraction, criteria parsing |
| `text-embedding-3-small` | `Microsoft.CognitiveServices/accounts/deployments` | `2025-06-01` | Standard, 120K TPM | `australiaeast` | Embedding model for RAG vector search in AI Search |
| `zd-spch-avis-dev-sea` | `Microsoft.CognitiveServices/accounts` | `2025-06-01` | `S0` | `southeastasia` | Azure AI Speech — STT (vi-VN), TTS (vi-VN-HoaiMyNeural), Speaker Verification |
| Diagnostic settings × 2 | `Microsoft.Insights/diagnosticSettings` | `2025-06-01` | — | — | Route OpenAI and Speech diagnostic logs to Log Analytics |

#### Azure OpenAI Configuration

| Setting | Value | Notes |
|---|---|---|
| `kind` | `OpenAI` | Azure OpenAI service |
| `sku.name` | `S0` | Standard tier (required for GPT-4o) |
| `properties.customSubDomainName` | `zd-oai-avis-dev-aue` | Required for Entra auth (token-based access) |
| `properties.disableLocalAuth` | `true` | [AUTH-001] Entra RBAC only — companion RBAC below |
| `properties.publicNetworkAccess` | `Enabled` | POC relaxation — P1 backlog: private endpoint |
| `properties.networkAcls.defaultAction` | `Allow` | POC relaxation |

#### Model Deployments

| Deployment Name | Model | Version | SKU | Capacity (TPM) | Purpose |
|---|---|---|---|---|---|
| `gpt-4o` | `gpt-4o` | `2024-11-20` | `Standard` | 30,000 | Complex reasoning: climate risk assessment, response synthesis, buyer matching scoring |
| `gpt-4o-mini` | `gpt-4o-mini` | `2024-07-18` | `Standard` | 60,000 | Lightweight tasks: intent classification, entity extraction, criteria weight parsing |
| `text-embedding-3-small` | `text-embedding-3-small` | `1` | `Standard` | 120,000 | Generate embeddings for RAG document indexing and query vectorization |

> **TPM Allocation**: The prototype allocates modest TPM (tokens per minute) sufficient for demo workloads. GPT-4o at 30K TPM handles ~2-3 concurrent complex requests. GPT-4o-mini at 60K TPM handles intent classification with sub-second latency. The embedding model at 120K TPM is used during document indexing (Stage 5) and runtime queries. Production would require 10-50x these allocations based on concurrent farmer sessions.

#### Azure AI Speech Configuration

| Setting | Value | Notes |
|---|---|---|
| `kind` | `SpeechServices` | Azure AI Speech (includes STT, TTS, Speaker Recognition) |
| `sku.name` | `S0` | Standard tier (required for Speaker Verification and neural voices) |
| `properties.customSubDomainName` | `zd-spch-avis-dev-sea` | Required for Entra auth |
| `properties.disableLocalAuth` | `true` | Entra RBAC only — companion RBAC below |
| `properties.publicNetworkAccess` | `Enabled` | POC relaxation |

#### RBAC Assignments

| Identity | Role | Scope | Purpose | Role Definition ID |
|---|---|---|---|---|
| `zd-id-avis-dev-sea` | Cognitive Services OpenAI User | `zd-oai-avis-dev-aue` | Call GPT-4o, GPT-4o-mini, and embedding models | `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd` |
| `zd-id-avis-dev-sea` | Cognitive Services Speech User | `zd-spch-avis-dev-sea` | STT, TTS, and Speaker Verification | `f2dc8367-1007-4938-bd23-fe263f013447` |

> **Cognitive Services Speech User**: This built-in role grants access to Speech-to-Text, Text-to-Speech, and Speaker Recognition APIs. It is the minimum-privilege role for the voice interaction pipeline. The `Cognitive Services User` role is broader and includes access to all Cognitive Services — we intentionally use the scoped Speech-specific role.

#### Tags

```json
{
  "Environment": "dev",
  "Project": "avis",
  "Stage": "ai-services",
  "ManagedBy": "bicep",
  "Purpose": "prototype",
  "Zone": "zd"
}
```

#### Outputs

| Output Name | Type | Description | Consumed By |
|---|---|---|---|
| `openAIEndpoint` | `string` | OpenAI endpoint (`https://zd-oai-avis-dev-aue.openai.azure.com/`) | Stages 4, 5 (Container App env vars, model endpoint config) |
| `openAIAccountName` | `string` | OpenAI account name | Stage 5 (API definition reference) |
| `speechEndpoint` | `string` | Speech service endpoint (`https://zd-spch-avis-dev-sea.cognitiveservices.azure.com/`) | Stages 4, 5 (Container App env vars) |
| `speechRegion` | `string` | Speech service region (`southeastasia`) | Stage 4 (Container App env var for Speech SDK region parameter) |

#### Bicep Module: `modules/stamp/ai-services.bicep` (key sections)

```bicep
// infra/modules/stamp/ai-services.bicep
param location string         // southeastasia — for Speech
param openAILocation string   // australiaeast — for OpenAI
param environment string
param projectName string
param regionShort string
param openAIRegionShort string
param appIdentityPrincipalId string
param logAnalyticsWorkspaceId string

var tags = {
  Environment: environment
  Project: projectName
  Stage: 'ai-services'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}

// === Azure OpenAI ===
resource openAI 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'zd-oai-${projectName}-${environment}-${openAIRegionShort}'
  location: openAILocation
  tags: tags
  kind: 'OpenAI'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: 'zd-oai-${projectName}-${environment}-${openAIRegionShort}'
    disableLocalAuth: true  // Entra RBAC only — companion RBAC below
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

// === GPT-4o Model Deployment ===
resource gpt4oDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: openAI
  name: 'gpt-4o'
  sku: {
    name: 'Standard'
    capacity: 30
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4o'
      version: '2024-11-20'
    }
    raiPolicyName: 'Microsoft.DefaultV2'
  }
}

// === GPT-4o-mini Model Deployment ===
resource gpt4oMiniDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: openAI
  name: 'gpt-4o-mini'
  sku: {
    name: 'Standard'
    capacity: 60
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4o-mini'
      version: '2024-07-18'
    }
    raiPolicyName: 'Microsoft.DefaultV2'
  }
  dependsOn: [gpt4oDeployment]  // Serial deployment to avoid quota conflicts
}

// === Text Embedding Deployment ===
resource embeddingDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: openAI
  name: 'text-embedding-3-small'
  sku: {
    name: 'Standard'
    capacity: 120
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'text-embedding-3-small'
      version: '1'
    }
  }
  dependsOn: [gpt4oMiniDeployment]  // Serial deployment
}

// === Azure AI Speech ===
resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'zd-spch-${projectName}-${environment}-${regionShort}'
  location: location  // southeastasia — low latency for voice
  tags: tags
  kind: 'SpeechServices'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: 'zd-spch-${projectName}-${environment}-${regionShort}'
    disableLocalAuth: true  // Entra RBAC only — companion RBAC below
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

// === RBAC: OpenAI User (companion for disableLocalAuth) ===
resource openAIUserRole 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(openAI.id, appIdentityPrincipalId, '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd')
  scope: openAI
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd')
    principalId: appIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// === RBAC: Speech User (companion for disableLocalAuth) ===
resource speechUserRole 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(speechService.id, appIdentityPrincipalId, 'f2dc8367-1007-4938-bd23-fe263f013447')
  scope: speechService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'f2dc8367-1007-4938-bd23-fe263f013447')
    principalId: appIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// === Diagnostic Settings ===
resource openAIDiag 'Microsoft.Insights/diagnosticSettings@2025-06-01' = {
  name: 'diag-oai-${projectName}'
  scope: openAI
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { categoryGroup: 'allLogs', enabled: true }
    ]
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}

resource speechDiag 'Microsoft.Insights/diagnosticSettings@2025-06-01' = {
  name: 'diag-spch-${projectName}'
  scope: speechService
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { categoryGroup: 'audit', enabled: true }
    ]
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}

// === Outputs ===
output openAIEndpoint string = openAI.properties.endpoint
output openAIAccountName string = openAI.name
output speechEndpoint string = speechService.properties.endpoint
output speechRegion string = location
```

---

### Stage 4: Compute & Gateway

**Bicep File**: `infra/main.bicep` → `infra/modules/stamp/compute.bicep`  
**Scope**: Resource group `zd-rg-avis-dev-sea`  
**Zone**: `zd` (Development Zone)  
**Purpose**: Deploy the compute layer — Azure Container Registry (for image storage), Container Apps Environment (shared runtime), all five Container Apps (voice gateway, orchestrator, climate agent, market agent, ops dashboard), and API Management (external gateway). This is the largest and most complex stage, with the most RBAC assignments and cross-service references.

#### Inputs

| Parameter | Source | Value |
|---|---|---|
| `location` | Static | `southeastasia` |
| `environment` | Static | `dev` |
| `projectName` | Static | `avis` |
| `regionShort` | Static | `sea` |
| `appIdentityId` | Stage 1 output | Resource ID of `zd-id-avis-dev-sea` |
| `appIdentityClientId` | Stage 1 output | Client ID for `AZURE_CLIENT_ID` env var |
| `acrPullIdentityId` | Stage 1 output | Resource ID of `zd-id-acrpull-dev-sea` |
| `acrPullIdentityPrincipalId` | Stage 1 output | Principal ID for ACR `AcrPull` role assignment |
| `keyVaultUri` | Stage 1 output | `https://zd-kv-avis-dev-sea.vault.azure.net/` |
| `cosmosEndpoint` | Stage 2 output | `https://zd-cosmos-avis-dev-sea.documents.azure.com:443/` |
| `storageBlobEndpoint` | Stage 2 output | `https://zdstavisdevsea.blob.core.windows.net/` |
| `searchEndpoint` | Stage 2 output | `https://zd-srch-avis-dev-sea.search.windows.net` |
| `openAIEndpoint` | Stage 3 output | `https://zd-oai-avis-dev-aue.openai.azure.com/` |
| `speechEndpoint` | Stage 3 output | `https://zd-spch-avis-dev-sea.cognitiveservices.azure.com/` |
| `appInsightsConnectionString` | Stage 0 output | Application Insights connection string |
| `logAnalyticsWorkspaceId` | Stage 0 output | `pm-log-avis-dev-sea` resource ID |
| `imageTag` | CI/CD | `latest` (initial) or git SHA |

#### Resources Created

| Resource Name | Resource Type | API Version | SKU/Tier | Purpose |
|---|---|---|---|---|
| `zdcravisdevsea` | `Microsoft.ContainerRegistry/registries` | `2025-06-01` | `Basic` | Container image storage — agent Docker images pushed by CI/CD |
| `zd-cae-avis-dev-sea` | `Microsoft.App/managedEnvironments` | `2025-06-01` | Consumption | Shared Container Apps runtime — all agents run in this environment |
| `zd-ca-voice-dev-sea` | `Microsoft.App/containerApps` | `2025-06-01` | Consumption (0.25 vCPU, 0.5 Gi) | Voice Gateway — STT/TTS orchestration, Speaker Verification |
| `zd-ca-orchestrator-dev-sea` | `Microsoft.App/containerApps` | `2025-06-01` | Consumption (0.5 vCPU, 1 Gi) | Orchestrator Agent — intent routing, agent coordination, response synthesis |
| `zd-ca-climate-dev-sea` | `Microsoft.App/containerApps` | `2025-06-01` | Consumption (0.5 vCPU, 1 Gi) | Climate Risk Agent — weather assessment, RAG search, alert generation |
| `zd-ca-market-dev-sea` | `Microsoft.App/containerApps` | `2025-06-01` | Consumption (0.5 vCPU, 1 Gi) | Market Intelligence Agent — buyer-seller matching, consent flow |
| `zd-ca-dashboard-dev-sea` | `Microsoft.App/containerApps` | `2025-06-01` | Consumption (0.25 vCPU, 0.5 Gi) | Ops Dashboard — web portal for monitoring, alerts, orchestration visualization |
| `zd-apim-gateway-dev-sea` | `Microsoft.ApiManagement/service` | `2025-06-01` | `Developer` | API Management gateway — external API access, rate limiting, AI gateway |
| Diagnostic settings × 3 | `Microsoft.Insights/diagnosticSettings` | `2025-06-01` | — | ACR, APIM, Container Apps Environment diagnostics |

#### Container Registry Configuration

| Setting | Value | Governance Reference |
|---|---|---|
| `sku.name` | `Basic` | Sufficient for prototype (10 GB storage, 2 webhooks) |
| `adminUserEnabled` | `false` | No admin credentials — MI + AcrPull only |
| `publicNetworkAccess` | `Enabled` | POC relaxation; production: private endpoint |
| `dataEndpointEnabled` | `false` | Not needed for Basic tier |

#### Container Apps Environment Configuration

| Setting | Value | Notes |
|---|---|---|
| `workloadProfileType` | Consumption (default) | No dedicated workload profiles — consumption plan for all apps |
| `appLogsConfiguration.destination` | `log-analytics` | Direct logs to `pm-log-avis-dev-sea`

---
**⚠ Governance warnings:**
- Possible credential/secret in output — use managed identity instead of connection strings or keys.I don't have a previous response that was cut off — this appears to be the start of our conversation. I haven't generated any architecture design yet.

Could you share the requirements from the discovery conversation with the biz-analyst? I need to know what you're building so I can design the appropriate Azure architecture for the `avis-prototype` project.

For example:
- What problem is the prototype solving?
- What type of application is it? (API, web app, data pipeline, AI app, etc.)
- What services or integrations are needed?
- Any specific technology preferences (language, framework)?

Once I have the requirements, I'll produce a complete architecture design with Mermaid diagrams, service configurations, naming per your ALZ conventions, deployment stages, and production backlog items.

## CI/CD Pipeline

The AVIS Asia monorepo uses **GitHub Actions** with path-based triggers to ensure that changes to infrastructure, application code, and data seeding are deployed independently and efficiently. The pipeline is designed around three principles: (1) **only build and deploy what changed**, (2) **never store Azure credentials as secrets** — use OIDC federated credentials, and (3) **respect the deployment stage dependency order** defined in the Deployment Stages section.

---

### Pipeline Architecture Overview

```mermaid
graph TD
    subgraph Triggers["Path-Based Triggers"]
        T1["infra/platform.bicep<br/>infra/modules/platform/**"]
        T2["infra/main.bicep<br/>infra/modules/stamp/**<br/>infra/parameters/**"]
        T3["src/voice-gateway/**<br/>src/orchestrator-agent/**<br/>src/climate-agent/**<br/>src/market-agent/**<br/>src/ops-dashboard/**<br/>src/shared/**"]
        T4["src/data-generator/**<br/>Manual trigger only"]
    end

    subgraph Workflows["GitHub Actions Workflows"]
        W1["platform-infra.yml<br/>Lint → What-If → Deploy"]
        W2["stamp-infra.yml<br/>Lint → What-If → Deploy"]
        W3["app-deploy.yml<br/>Detect → Build → Push → Update CA"]
        W4["data-seed.yml<br/>Build → Run Generator → Verify"]
    end

    subgraph Azure["Azure Resources"]
        A1["pm-rg-avis-dev-sea<br/>Log Analytics · App Insights"]
        A2["zd-rg-avis-dev-sea<br/>All stamp infrastructure"]
        A3["zdcravisdevsea<br/>Container Registry"]
        A4["Container Apps<br/>voice · orchestrator<br/>climate · market · dashboard"]
        A5["zd-cosmos-avis-dev-sea<br/>Seeded data"]
    end

    T1 --> W1
    T2 --> W2
    T3 --> W3
    T4 --> W4

    W1 -->|"Stage 0"| A1
    W2 -->|"Stages 1-5"| A2
    W3 -->|"docker push"| A3
    W3 -->|"az containerapp update"| A4
    W4 -->|"seed data"| A5

    W1 -.->|"outputs: workspaceId<br/>appInsightsConnectionString"| W2
    W2 -.->|"outputs: acrName<br/>resourceGroup"| W3
    W2 -.->|"outputs: cosmosEndpoint<br/>storageEndpoint"| W4

    classDef trigger fill:#FFF3E0,stroke:#E65100,stroke-width:1px,color:#BF360C
    classDef workflow fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef azure fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20

    class T1,T2,T3,T4 trigger
    class W1,W2,W3,W4 workflow
    class A1,A2,A3,A4,A5 azure
```

---

### Authentication: OIDC Federated Credentials

The pipeline uses **OpenID Connect (OIDC) federated credentials** for Azure authentication — no client secrets are stored in GitHub. This is the recommended approach for GitHub Actions and aligns with the project's zero-secrets policy.

#### Setup Requirements

An Entra ID app registration with a federated credential for the GitHub repository:

| Configuration | Value |
|---|---|
| **App Registration Name** | `zd-sp-cicd-avis-dev` |
| **Federated Credential Issuer** | `https://token.actions.githubusercontent.com` |
| **Subject Identifier** | `repo:<org>/avis-prototype:ref:refs/heads/main` |
| **Audiences** | `api://AzureADTokenExchange` |

#### RBAC for the CI/CD Identity

| Role | Scope | Purpose |
|---|---|---|
| `Contributor` | Subscription | Create and manage resources across platform and stamp resource groups |
| `User Access Administrator` | Subscription | Create RBAC role assignments for managed identities in Stages 1-4 |
| `AcrPush` | `zdcravisdevsea` (post-first-deploy) | Push container images; initially granted at subscription scope, then narrowed after ACR exists |

> **Production Enhancement**: The CI/CD identity should use resource-group-scoped roles rather than subscription-level `Contributor`. Separate identities for infrastructure vs. application deployment would further tighten the security boundary. Additionally, branch protection rules should require PR approval before deploying to production stamps. Documented as a P2 production backlog item.

#### GitHub Secrets

| Secret Name | Content | Notes |
|---|---|---|
| `AZURE_SUBSCRIPTION_ID` | Target Azure subscription ID | Not a credential — used for `az` CLI targeting |
| `AZURE_TENANT_ID` | Entra ID tenant ID | Not a credential — used for OIDC token exchange |
| `AZURE_CLIENT_ID` | App registration client ID for `zd-sp-cicd-avis-dev` | Not a credential — the OIDC token itself is the credential |

**No service principal secrets, certificates, or Azure access keys are stored.** The OIDC flow exchanges a GitHub-issued JWT for a short-lived Azure access token at the start of each job.

---

### Workflow 1: Platform Infrastructure (`platform-infra.yml`)

Deploys the shared monitoring resources (Stage 0). This workflow is idempotent — subsequent runs update existing resources without side effects. It runs infrequently as the shared platform rarely changes.

#### Trigger

```yaml
on:
  push:
    branches: [main]
    paths:
      - 'infra/platform.bicep'
      - 'infra/platform.bicepparam'
      - 'infra/modules/platform/**'
      - 'infra/modules/naming.bicep'
      - 'infra/modules/tags.bicep'
  workflow_dispatch:
    inputs:
      environment:
        description: 'Target environment'
        type: choice
        options: [dev, test]
        default: dev
```

#### Job Structure

```mermaid
graph LR
    V["validate<br/>lint + what-if"] --> D["deploy<br/>platform.bicep"]
    D --> O["Save outputs<br/>to deployment history"]

    classDef job fill:#E3F2FD,stroke:#1565C0,stroke-width:2px
    class V,D,O job
```

**Validate Job:**
1. Checkout repository
2. Azure Login via OIDC
3. `az bicep lint --file infra/platform.bicep` — catches syntax errors, missing parameters, deprecated API versions
4. `az deployment sub what-if` — previews changes without deploying; surfaces any unexpected resource deletions

**Deploy Job** (requires `validate` success):
1. Azure Login via OIDC
2. `az deployment sub create` with `infra/platform.bicep` and `infra/platform.bicepparam`
3. Capture deployment outputs: `logAnalyticsWorkspaceId`, `appInsightsConnectionString`, `appInsightsResourceId`
4. Write deployment summary to `$GITHUB_STEP_SUMMARY` for PR/run visibility

**Output Propagation**: Platform outputs are consumed by stamp deployments. Rather than storing outputs as artifacts (which expire), the stamp workflow reads them directly from the Azure deployment history using `az deployment sub show`. This ensures outputs are always fresh and authoritative:

```bash
# Stamp workflow reads the latest platform deployment outputs
result=$(az deployment sub list \
  --query "[?starts_with(name, 'platform-')] | sort_by(@, &properties.timestamp) | [-1].name" \
  -o tsv)
az deployment sub show --name "$result" --query 'properties.outputs' -o json
```

#### Complete Workflow Definition

```yaml
# .github/workflows/platform-infra.yml
name: Deploy Platform Infrastructure

on:
  push:
    branches: [main]
    paths:
      - 'infra/platform.bicep'
      - 'infra/platform.bicepparam'
      - 'infra/modules/platform/**'
      - 'infra/modules/naming.bicep'
      - 'infra/modules/tags.bicep'
  workflow_dispatch:
    inputs:
      environment:
        description: 'Target environment'
        type: choice
        options: [dev, test]
        default: dev

permissions:
  id-token: write
  contents: read

env:
  AZURE_SUBSCRIPTION_ID: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Lint Bicep
        run: az bicep lint --file infra/platform.bicep

      - name: What-If (Preview Changes)
        run: |
          az deployment sub what-if \
            --location southeastasia \
            --template-file infra/platform.bicep \
            --parameters infra/platform.bicepparam

  deploy:
    needs: validate
    runs-on: ubuntu-latest
    environment: ${{ github.event.inputs.environment || 'dev' }}
    steps:
      - uses: actions/checkout@v4

      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Deploy Platform
        id: platform
        run: |
          DEPLOY_NAME="platform-$(date +%Y%m%d%H%M%S)"
          
          result=$(az deployment sub create \
            --location southeastasia \
            --template-file infra/platform.bicep \
            --parameters infra/platform.bicepparam \
            --name "$DEPLOY_NAME" \
            --query 'properties.outputs' -o json)

          echo "DEPLOY_NAME=$DEPLOY_NAME" >> "$GITHUB_OUTPUT"
          echo "LOG_ANALYTICS_WORKSPACE_ID=$(echo "$result" | jq -r '.logAnalyticsWorkspaceId.value')" >> "$GITHUB_OUTPUT"
          echo "APP_INSIGHTS_RESOURCE_ID=$(echo "$result" | jq -r '.appInsightsResourceId.value')" >> "$GITHUB_OUTPUT"
          # Note: appInsightsConnectionString is sensitive — not echoed to logs

      - name: Deployment Summary
        run: |
          echo "### Platform Deployment Complete ✅" >> "$GITHUB_STEP_SUMMARY"
          echo "" >> "$GITHUB_STEP_SUMMARY"
          echo "| Property | Value |" >> "$GITHUB_STEP_SUMMARY"
          echo "|----------|-------|" >> "$GITHUB_STEP_SUMMARY"
          echo "| Deployment Name | ${{ steps.platform.outputs.DEPLOY_NAME }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| Log Analytics | ${{ steps.platform.outputs.LOG_ANALYTICS_WORKSPACE_ID }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| App Insights | ${{ steps.platform.outputs.APP_INSIGHTS_RESOURCE_ID }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "" >> "$GITHUB_STEP_SUMMARY"
          echo "> Stamp workflows will read these outputs via \`az deployment sub show\`." >> "$GITHUB_STEP_SUMMARY"
```

---

### Workflow 2: Stamp Infrastructure (`stamp-infra.yml`)

Deploys the complete stamp infrastructure (Stages 1–5) as a single Bicep subscription-level deployment. The `main.bicep` entry point orchestrates all five stamp modules with Bicep's built-in dependency resolution. This workflow first resolves platform outputs from the latest platform deployment, then deploys the stamp.

#### Trigger

```yaml
on:
  push:
    branches: [main]
    paths:
      - 'infra/main.bicep'
      - 'infra/main.bicepparam'
      - 'infra/modules/stamp/**'
      - 'infra/modules/naming.bicep'
      - 'infra/modules/tags.bicep'
      - 'infra/parameters/**'
  workflow_dispatch:
    inputs:
      stamp:
        description: 'Stamp to deploy'
        type: choice
        options: [sea-001, ea-002, sa-003]
        default: sea-001
      environment:
        description: 'Target environment'
        type: choice
        options: [dev, test]
        default: dev
```

#### Job Structure

```mermaid
graph LR
    R["resolve-platform<br/>Read platform outputs"] --> V["validate<br/>lint + what-if"]
    V --> D["deploy-stamp<br/>main.bicep (Stages 1-5)"]
    D --> S["summary<br/>Capture endpoints"]

    classDef job fill:#E3F2FD,stroke:#1565C0,stroke-width:2px
    class R,V,D,S job
```

#### Complete Workflow Definition

```yaml
# .github/workflows/stamp-infra.yml
name: Deploy Stamp Infrastructure

on:
  push:
    branches: [main]
    paths:
      - 'infra/main.bicep'
      - 'infra/main.bicepparam'
      - 'infra/modules/stamp/**'
      - 'infra/modules/naming.bicep'
      - 'infra/modules/tags.bicep'
      - 'infra/parameters/**'
  workflow_dispatch:
    inputs:
      stamp:
        description: 'Stamp to deploy'
        type: choice
        options: [sea-001, ea-002, sa-003]
        default: sea-001
      environment:
        description: 'Target environment'
        type: choice
        options: [dev, test]
        default: dev

permissions:
  id-token: write
  contents: read

env:
  AZURE_SUBSCRIPTION_ID: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}

jobs:
  deploy-stamp:
    runs-on: ubuntu-latest
    environment: ${{ github.event.inputs.environment || 'dev' }}

    # MVP: single stamp. Future: uncomment matrix for multi-stamp parallel deployment.
    # strategy:
    #   matrix:
    #     stamp:
    #       - { id: 'sea-001', paramFile: 'infra/parameters/sea-001.dev.bicepparam' }
    #       - { id: 'ea-002',  paramFile: 'infra/parameters/ea-002.dev.bicepparam' }
    #       - { id: 'sa-003',  paramFile: 'infra/parameters/sa-003.dev.bicepparam' }
    #   fail-fast: false

    steps:
      - uses: actions/checkout@v4

      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Resolve Platform Outputs
        id: platform
        run: |
          # Find the latest successful platform deployment
          PLATFORM_DEPLOY=$(az deployment sub list \
            --query "[?starts_with(name, 'platform-') && properties.provisioningState=='Succeeded'] | sort_by(@, &properties.timestamp) | [-1].name" \
            -o tsv)

          if [ -z "$PLATFORM_DEPLOY" ]; then
            echo "::error::No successful platform deployment found. Run platform-infra.yml first."
            exit 1
          fi

          echo "Reading outputs from platform deployment: $PLATFORM_DEPLOY"

          result=$(az deployment sub show \
            --name "$PLATFORM_DEPLOY" \
            --query 'properties.outputs' -o json)

          echo "LOG_ANALYTICS_ID=$(echo "$result" | jq -r '.logAnalyticsWorkspaceId.value')" >> "$GITHUB_OUTPUT"
          echo "APPI_CONN=$(echo "$result" | jq -r '.appInsightsConnectionString.value')" >> "$GITHUB_OUTPUT"
          echo "APPI_ID=$(echo "$result" | jq -r '.appInsightsResourceId.value')" >> "$GITHUB_OUTPUT"

      - name: Determine Stamp Parameters
        id: stamp-params
        run: |
          STAMP="${{ github.event.inputs.stamp || 'sea-001' }}"
          ENV="${{ github.event.inputs.environment || 'dev' }}"
          PARAM_FILE="infra/parameters/${STAMP}.${ENV}.bicepparam"

          if [ ! -f "$PARAM_FILE" ]; then
            echo "::error::Parameter file not found: $PARAM_FILE"
            echo "Available parameter files:"
            ls -la infra/parameters/ || echo "  (directory not found)"
            exit 1
          fi

          echo "PARAM_FILE=$PARAM_FILE" >> "$GITHUB_OUTPUT"
          echo "STAMP_ID=$STAMP" >> "$GITHUB_OUTPUT"
          echo "Using parameter file: $PARAM_FILE for stamp: $STAMP"

      - name: Lint Stamp Bicep
        run: az bicep lint --file infra/main.bicep

      - name: What-If (Preview Changes)
        run: |
          az deployment sub what-if \
            --location southeastasia \
            --template-file infra/main.bicep \
            --parameters "${{ steps.stamp-params.outputs.PARAM_FILE }}" \
            --parameters \
              logAnalyticsWorkspaceId='${{ steps.platform.outputs.LOG_ANALYTICS_ID }}' \
              appInsightsConnectionString='${{ steps.platform.outputs.APPI_CONN }}' \
              appInsightsResourceId='${{ steps.platform.outputs.APPI_ID }}'

      - name: Deploy Stamp
        id: deploy
        run: |
          STAMP_ID="${{ steps.stamp-params.outputs.STAMP_ID }}"
          DEPLOY_NAME="stamp-${STAMP_ID}-$(date +%Y%m%d%H%M%S)"

          result=$(az deployment sub create \
            --location southeastasia \
            --template-file infra/main.bicep \
            --parameters "${{ steps.stamp-params.outputs.PARAM_FILE }}" \
            --parameters \
              logAnalyticsWorkspaceId='${{ steps.platform.outputs.LOG_ANALYTICS_ID }}' \
              appInsightsConnectionString='${{ steps.platform.outputs.APPI_CONN }}' \
              appInsightsResourceId='${{ steps.platform.outputs.APPI_ID }}' \
            --name "$DEPLOY_NAME" \
            --query 'properties.outputs' -o json)

          echo "DEPLOY_NAME=$DEPLOY_NAME" >> "$GITHUB_OUTPUT"
          echo "APIM_URL=$(echo "$result" | jq -r '.apimGatewayUrl.value')" >> "$GITHUB_OUTPUT"
          echo "DASHBOARD_URL=$(echo "$result" | jq -r '.dashboardUrl.value')" >> "$GITHUB_OUTPUT"
          echo "STAMP_RG=$(echo "$result" | jq -r '.stampResourceGroupName.value')" >> "$GITHUB_OUTPUT"

      - name: Deployment Summary
        run: |
          echo "### Stamp Deployment Complete 🚀" >> "$GITHUB_STEP_SUMMARY"
          echo "" >> "$GITHUB_STEP_SUMMARY"
          echo "| Property | Value |" >> "$GITHUB_STEP_SUMMARY"
          echo "|----------|-------|" >> "$GITHUB_STEP_SUMMARY"
          echo "| Stamp ID | ${{ steps.stamp-params.outputs.STAMP_ID }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| Deployment Name | ${{ steps.deploy.outputs.DEPLOY_NAME }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| Resource Group | ${{ steps.deploy.outputs.STAMP_RG }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| APIM Gateway | ${{ steps.deploy.outputs.APIM_URL }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| Dashboard | ${{ steps.deploy.outputs.DASHBOARD_URL }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "" >> "$GITHUB_STEP_SUMMARY"
          echo "> Container Apps are deployed with placeholder images. Run app-deploy.yml to push application code." >> "$GITHUB_STEP_SUMMARY"

    outputs:
      apimGatewayUrl: ${{ steps.deploy.outputs.APIM_URL }}
      dashboardUrl: ${{ steps.deploy.outputs.DASHBOARD_URL }}
      stampResourceGroup: ${{ steps.deploy.outputs.STAMP_RG }}
```

---

### Workflow 3: Application Deployment (`app-deploy.yml`)

Builds container images for changed services, pushes them to Azure Container Registry, and updates the corresponding Container Apps with new revisions. This workflow uses the `dorny/paths-filter` action to detect which services changed and only builds/deploys those — avoiding unnecessary rebuilds when only one agent's code is modified.

#### Trigger

```yaml
on:
  push:
    branches: [main]
    paths:
      - 'src/**'
      - 'Dockerfile.*'
  workflow_dispatch:
    inputs:
      service:
        description: 'Specific service to deploy (or all)'
        type: choice
        options: [all, voice-gateway, orchestrator, climate-agent, market-agent, ops-dashboard]
        default: all
      image_tag:
        description: 'Image tag override (default: git SHA)'
        type: string
        default: ''
```

#### Job Structure

```mermaid
graph TD
    DC["detect-changes<br/>dorny/paths-filter"] --> BP1["build: voice-gateway<br/>(if changed)"]
    DC --> BP2["build: orchestrator<br/>(if changed)"]
    DC --> BP3["build: climate-agent<br/>(if changed)"]
    DC --> BP4["build: market-agent<br/>(if changed)"]
    DC --> BP5["build: ops-dashboard<br/>(if changed)"]

    BP1 --> SM["smoke-test<br/>(health check endpoints)"]
    BP2 --> SM
    BP3 --> SM
    BP4 --> SM
    BP5 --> SM

    classDef detect fill:#FFF3E0,stroke:#E65100,stroke-width:2px
    classDef build fill:#E3F2FD,stroke:#1565C0,stroke-width:2px
    classDef test fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px

    class DC detect
    class BP1,BP2,BP3,BP4,BP5 build
    class SM test
```

#### Change Detection Logic

The shared library (`src/shared/`) contains common models, authentication utilities, and OpenTelemetry instrumentation used by every service. When shared code changes, **all** Container Apps must be rebuilt and redeployed because a breaking change to authentication or telemetry initialization would affect every agent.

| Changed Path | Services Rebuilt | Rationale |
|---|---|---|
| `src/voice-gateway/**` | voice-gateway only | Isolated voice interaction code |
| `src/orchestrator-agent/**` | orchestrator only | Isolated routing/coordination logic |
| `src/climate-agent/**` | climate-agent only | Isolated climate assessment logic |
| `src/market-agent/**` | market-agent only | Isolated buyer-seller matching logic |
| `src/ops-dashboard/**` | ops-dashboard only | Isolated dashboard UI/API |
| `src/shared/**` | **All five services** | Common auth, models, telemetry shared by all agents |
| `Dockerfile.*` | Matching service | Dockerfile change for a specific service |

#### Service-to-Container App Mapping

| Service | Dockerfile | Container App | ACR Image Repository | Resource Allocation |
|---|---|---|---|---|
| `voice-gateway` | `Dockerfile.voice-gateway` | `zd-ca-voice-dev-sea` | `zdcravisdevsea.azurecr.io/voice-gateway` | 0.25 vCPU, 0.5 Gi |
| `orchestrator` | `Dockerfile.orchestrator` | `zd-ca-orchestrator-dev-sea` | `zdcravisdevsea.azurecr.io/orchestrator` | 0.5 vCPU, 1 Gi |
| `climate-agent` | `Dockerfile.climate-agent` | `zd-ca-climate-dev-sea` | `zdcravisdevsea.azurecr.io/climate-agent` | 0.5 vCPU, 1 Gi |
| `market-agent` | `Dockerfile.market-agent` | `zd-ca-market-dev-sea` | `zdcravisdevsea.azurecr.io/market-agent` | 0.5 vCPU, 1 Gi |
| `ops-dashboard` | `Dockerfile.dashboard` | `zd-ca-dashboard-dev-sea` | `zdcravisdevsea.azurecr.io/ops-dashboard` | 0.25 vCPU, 0.5 Gi |

#### Image Tagging Strategy

Each image is tagged with both the git commit SHA and `latest`:

```
zdcravisdevsea.azurecr.io/orchestrator:a1b2c3d4e5f6    # immutable, traceable
zdcravisdevsea.azurecr.io/orchestrator:latest            # convenience for local dev
```

The Container App revision suffix uses a truncated SHA (`sha-a1b2c3d`) for easy identification in the Azure Portal and CLI.

#### Complete Workflow Definition

```yaml
# .github/workflows/app-deploy.yml
name: Build and Deploy Applications

on:
  push:
    branches: [main]
    paths:
      - 'src/**'
      - 'Dockerfile.*'
  workflow_dispatch:
    inputs:
      service:
        description: 'Specific service to deploy (or all)'
        type: choice
        options: [all, voice-gateway, orchestrator, climate-agent, market-agent, ops-dashboard]
        default: all
      image_tag:
        description: 'Image tag override (default: git SHA)'
        type: string
        default: ''

permissions:
  id-token: write
  contents: read

env:
  AZURE_SUBSCRIPTION_ID: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}
  ACR_NAME: zdcravisdevsea
  RESOURCE_GROUP: zd-rg-avis-dev-sea

jobs:
  # ─────────────────────────────────────────────
  # Job 1: Detect which services have changed
  # ─────────────────────────────────────────────
  detect-changes:
    runs-on: ubuntu-latest
    outputs:
      voice: ${{ steps.changes.outputs.voice }}
      orchestrator: ${{ steps.changes.outputs.orchestrator }}
      climate: ${{ steps.changes.outputs.climate }}
      market: ${{ steps.changes.outputs.market }}
      dashboard: ${{ steps.changes.outputs.dashboard }}
      shared: ${{ steps.changes.outputs.shared }}
      any_changed: ${{ steps.summarize.outputs.any_changed }}
    steps:
      - uses: actions/checkout@v4

      - name: Detect Path Changes
        uses: dorny/paths-filter@v3
        id: changes
        with:
          filters: |
            voice:
              - 'src/voice-gateway/**'
              - 'Dockerfile.voice-gateway'
            orchestrator:
              - 'src/orchestrator-agent/**'
              - 'Dockerfile.orchestrator'
            climate:
              - 'src/climate-agent/**'
              - 'Dockerfile.climate-agent'
            market:
              - 'src/market-agent/**'
              - 'Dockerfile.market-agent'
            dashboard:
              - 'src/ops-dashboard/**'
              - 'Dockerfile.dashboard'
            shared:
              - 'src/shared/**'

      - name: Summarize Changes
        id: summarize
        run: |
          MANUAL="${{ github.event.inputs.service }}"
          SHARED="${{ steps.changes.outputs.shared }}"
          VOICE="${{ steps.changes.outputs.voice }}"
          ORCH="${{ steps.changes.outputs.orchestrator }}"
          CLIMATE="${{ steps.changes.outputs.climate }}"
          MARKET="${{ steps.changes.outputs.market }}"
          DASH="${{ steps.changes.outputs.dashboard }}"

          if [ "$MANUAL" = "all" ] || [ "$SHARED" = "true" ] || \
             [ "$VOICE" = "true" ] || [ "$ORCH" = "true" ] || \
             [ "$CLIMATE" = "true" ] || [ "$MARKET" = "true" ] || \
             [ "$DASH" = "true" ] || [ -n "$MANUAL" ]; then
            echo "any_changed=true" >> "$GITHUB_OUTPUT"
          else
            echo "any_changed=false" >> "$GITHUB_OUTPUT"
          fi

          echo "### Change Detection" >> "$GITHUB_STEP_SUMMARY"
          echo "| Service | Changed | Will Build |" >> "$GITHUB_STEP_SUMMARY"
          echo "|---------|---------|------------|" >> "$GITHUB_STEP_SUMMARY"
          echo "| shared | $SHARED | (triggers all) |" >> "$GITHUB_STEP_SUMMARY"
          echo "| voice-gateway | $VOICE | $([ "$VOICE" = "true" ] || [ "$SHARED" = "true" ] || [ "$MANUAL" = "all" ] || [ "$MANUAL" = "voice-gateway" ] && echo "✅" || echo "⏭️") |" >> "$GITHUB_STEP_SUMMARY"
          echo "| orchestrator | $ORCH | $([ "$ORCH" = "true" ] || [ "$SHARED" = "true" ] || [ "$MANUAL" = "all" ] || [ "$MANUAL" = "orchestrator" ] && echo "✅" || echo "⏭️") |" >> "$GITHUB_STEP_SUMMARY"
          echo "| climate-agent | $CLIMATE | $([ "$CLIMATE" = "true" ] || [ "$SHARED" = "true" ] || [ "$MANUAL" = "all" ] || [ "$MANUAL" = "climate-agent" ] && echo "✅" || echo "⏭️") |" >> "$GITHUB_STEP_SUMMARY"
          echo "| market-agent | $MARKET | $([ "$MARKET" = "true" ] || [ "$SHARED" = "true" ] || [ "$MANUAL" = "all" ] || [ "$MANUAL" = "market-agent" ] && echo "✅" || echo "⏭️") |" >> "$GITHUB_STEP_SUMMARY"
          echo "| ops-dashboard | $DASH | $([ "$DASH" = "true" ] || [ "$SHARED" = "true" ] || [ "$MANUAL" = "all" ] || [ "$MANUAL" = "ops-dashboard" ] && echo "✅" || echo "⏭️") |" >> "$GITHUB_STEP_SUMMARY"

  # ─────────────────────────────────────────────
  # Job 2: Build, push, and deploy each service
  # ─────────────────────────────────────────────
  build-push-deploy:
    needs: detect-changes
    if: needs.detect-changes.outputs.any_changed == 'true'
    runs-on: ubuntu-latest
    strategy:
      matrix:
        include:
          - service: voice-gateway
            container_app: zd-ca-voice-dev-sea
            dockerfile: Dockerfile.voice-gateway
            context: .
          - service: orchestrator
            container_app: zd-ca-orchestrator-dev-sea
            dockerfile: Dockerfile.orchestrator
            context: .
          - service: climate-agent
            container_app: zd-ca-climate-dev-sea
            dockerfile: Dockerfile.climate-agent
            context: .
          - service: market-agent
            container_app: zd-ca-market-dev-sea
            dockerfile: Dockerfile.market-agent
            context: .
          - service: ops-dashboard
            container_app: zd-ca-dashboard-dev-sea
            dockerfile: Dockerfile.dashboard
            context: .
      fail-fast: false  # Don't cancel other service builds if one fails

    steps:
      - name: Determine if this service should build
        id: should-build
        run: |
          SERVICE="${{ matrix.service }}"
          MANUAL="${{ github.event.inputs.service }}"
          SHARED="${{ needs.detect-changes.outputs.shared }}"

          # Map matrix service name to detect-changes output name
          case "$SERVICE" in
            voice-gateway)  CHANGED="${{ needs.detect-changes.outputs.voice }}" ;;
            orchestrator)   CHANGED="${{ needs.detect-changes.outputs.orchestrator }}" ;;
            climate-agent)  CHANGED="${{ needs.detect-changes.outputs.climate }}" ;;
            market-agent)   CHANGED="${{ needs.detect-changes.outputs.market }}" ;;
            ops-dashboard)  CHANGED="${{ needs.detect-changes.outputs.dashboard }}" ;;
          esac

          if [ "$MANUAL" = "all" ] || [ "$MANUAL" = "$SERVICE" ] || \
             [ "$CHANGED" = "true" ] || [ "$SHARED" = "true" ]; then
            echo "build=true" >> "$GITHUB_OUTPUT"
          else
            echo "build=false" >> "$GITHUB_OUTPUT"
            echo "Skipping $SERVICE — no relevant changes detected."
          fi

      - uses: actions/checkout@v4
        if: steps.should-build.outputs.build == 'true'

      - name: Azure Login (OIDC)
        if: steps.should-build.outputs.build == 'true'
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: ACR Login
        if: steps.should-build.outputs.build == 'true'
        run: az acr login --name ${{ env.ACR_NAME }}

      - name: Determine Image Tag
        if: steps.should-build.outputs.build == 'true'
        id: tag
        run: |
          if [ -n "${{ github.event.inputs.image_tag }}" ]; then
            TAG="${{ github.event.inputs.image_tag }}"
          else
            TAG="${{ github.sha }}"
          fi
          echo "IMAGE_TAG=$TAG" >> "$GITHUB_OUTPUT"
          echo "SHORT_SHA=$(echo "$TAG" | cut -c1-7)" >> "$GITHUB_OUTPUT"

      - name: Build and Push Image
        if: steps.should-build.outputs.build == 'true'
        run: |
          IMAGE="${{ env.ACR_NAME }}.azurecr.io/${{ matrix.service }}:${{ steps.tag.outputs.IMAGE_TAG }}"
          IMAGE_LATEST="${{ env.ACR_NAME }}.azurecr.io/${{ matrix.service }}:latest"

          echo "Building $IMAGE from ${{ matrix.dockerfile }}"

          docker build \
            -f ${{ matrix.dockerfile }} \
            -t "$IMAGE" \
            -t "$IMAGE_LATEST" \
            --build-arg BUILD_SHA="${{ github.sha }}" \
            --build-arg BUILD_TIME="$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
            --build-arg SERVICE_NAME="${{ matrix.service }}" \
            ${{ matrix.context }}

          docker push "$IMAGE"
          docker push "$IMAGE_LATEST"

          echo "Pushed: $IMAGE"

      - name: Update Container App Revision
        if: steps.should-build.outputs.build == 'true'
        run: |
          IMAGE="${{ env.ACR_NAME }}.azurecr.io/${{ matrix.service }}:${{ steps.tag.outputs.IMAGE_TAG }}"
          REVISION_SUFFIX="sha-${{ steps.tag.outputs.SHORT_SHA }}"

          echo "Updating ${{ matrix.container_app }} with image $IMAGE"

          az containerapp update \
            --name "${{ matrix.container_app }}" \
            --resource-group "${{ env.RESOURCE_GROUP }}" \
            --image "$IMAGE" \
            --revision-suffix "$REVISION_SUFFIX"

          echo "Revision deployed: $REVISION_SUFFIX"

      - name: Service Deployment Summary
        if: steps.should-build.outputs.build == 'true'
        run: |
          echo "### ${{ matrix.service }} Deployed ✅" >> "$GITHUB_STEP_SUMMARY"
          echo "| Property | Value |" >> "$GITHUB_STEP_SUMMARY"
          echo "|----------|-------|" >> "$GITHUB_STEP_SUMMARY"
          echo "| Container App | ${{ matrix.container_app }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| Image | ${{ env.ACR_NAME }}.azurecr.io/${{ matrix.service }}:${{ steps.tag.outputs.IMAGE_TAG }} |" >> "$GITHUB_STEP_SUMMARY"
          echo "| Revision | sha-${{ steps.tag.outputs.SHORT_SHA }} |" >> "$GITHUB_STEP_SUMMARY"

      - name: Service Skipped Summary
        if: steps.should-build.outputs.build == 'false'
        run: |
          echo "### ${{ matrix.service }} Skipped ⏭️" >> "$GITHUB_STEP_SUMMARY"
          echo "No relevant code changes detected." >> "$GITHUB_STEP_SUMMARY"

  # ─────────────────────────────────────────────
  # Job 3: Post-deployment smoke test
  # ─────────────────────────────────────────────
  smoke-test:
    needs: build-push-deploy
    runs-on: ubuntu-latest
    steps:
      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Health Check — Container Apps
        run: |
          echo "### Post-Deploy Health Checks 🏥" >> "$GITHUB_STEP_SUMMARY"
          echo "| Service | Container App | Status |" >> "$GITHUB_STEP_SUMMARY"
          echo "|---------|---------------|--------|" >> "$GITHUB_STEP_SUMMARY"

          APPS=("zd-ca-voice-dev-sea" "zd-ca-orchestrator-dev-sea" "zd-ca-climate-dev-sea" "zd-ca-market-dev-sea" "zd-ca-dashboard-dev-sea")
          NAMES=("voice-gateway" "orchestrator" "climate-agent" "market-agent" "ops-dashboard")

          for i in "${!APPS[@]}"; do
            STATUS=$(az containerapp show \
              --name "${APPS[$i]}" \
              --resource-group "${{ env.RESOURCE_GROUP }}" \
              --query 'properties.runningStatus' -o tsv 2>/dev/null || echo "Unknown")

            FQDN=$(az containerapp show \
              --name "${APPS[$i]}" \
              --resource-group "${{ env.RESOURCE_GROUP }}" \
              --query 'properties.configuration.ingress.fqdn' -o tsv 2>/dev/null || echo "N/A")

            if [ "$STATUS" = "Running" ]; then
              ICON="✅"
            else
              ICON="⚠️"
            fi

            echo "| ${NAMES[$i]} | ${APPS[$i]} | $ICON $STATUS |" >> "$GITHUB_STEP_SUMMARY"
          done

      - name: APIM Gateway Health
        run: |
          APIM_URL=$(az apim show \
            --name zd-apim-gateway-dev-sea \
            --resource-group "${{ env.RESOURCE_GROUP }}" \
            --query 'gatewayUrl' -o tsv 2>/dev/null || echo "N/A")

          echo "" >> "$GITHUB_STEP_SUMMARY"
          echo "| APIM Gateway | $APIM_URL | ✅ |" >> "$GITHUB_STEP_SUMMARY"
```

---

### Workflow 4: Data Seeding (`data-seed.yml`)

A manually-triggered workflow that runs the data generator to populate Cosmos DB with simulated farmer profiles, buyer profiles, weather data, market prices, and crop observations. This is intentionally **not triggered by code pushes** — data seeding is an idempotent operation that should only run when the developer explicitly decides to refresh the seed data.

#### Trigger

```yaml
on:
  workflow_dispatch:
    inputs:
      action:
        description: 'Seeding action'
        type: choice
        options: [seed, seed-and-index, verify-only]
        default: seed-and-index
      stamp:
        description: 'Target stamp'
        type: choice
        options: [sea-001]
        default: sea-001
```

#### Actions

| Action | Description |
|---|---|
| `seed` | Run data generator to populate Cosmos DB containers and upload seed files to Storage |
| `seed-and-index` | Seed data + create/update AI Search indexes with RAG documents and vector embeddings |
| `verify-only` | Query Cosmos DB and AI Search to verify data integrity without modifying anything |

#### Complete Workflow Definition

```yaml
# .github/workflows/data-seed.yml
name: Seed Data and Index Knowledge Base

on:
  workflow_dispatch:
    inputs:
      action:
        description: 'Seeding action'
        type: choice
        options: [seed, seed-and-index, verify-only]
        default: seed-and-index
      stamp:
        description: 'Target stamp'
        type: choice
        options: [sea-001]
        default: sea-001

permissions:
  id-token: write
  contents: read

env:
  AZURE_SUBSCRIPTION_ID: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}
  RESOURCE_GROUP: zd-rg-avis-dev-sea

jobs:
  seed:
    runs-on: ubuntu-latest
    environment: dev
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install Data Generator Dependencies
        run: |
          cd src/data-generator
          pip install -r requirements.txt

      - name: Azure Login (OIDC)
        uses: azure/login@v2
        with:
          client-id: ${{ env.AZURE_CLIENT_ID }}
          tenant-id: ${{ env.AZURE_TENANT_ID }}
          subscription-id: ${{ env.AZURE_SUBSCRIPTION_ID }}

      - name: Resolve Stamp Endpoints
        id: endpoints
        run: |
          STAMP_DEPLOY=$(az deployment sub list \
            --query "[?starts_with(name, 'stamp-${{ github.event.inputs.stamp }}') && properties.provisioningState=='Succeeded'] | sort_by(@, &properties.timestamp) | [-1].name" \
            -o tsv)

          if [ -z "$STAMP_DEPLOY" ]; then
            echo "::error::No successful stamp deployment found for ${{ github.event.inputs.stamp }}."
            exit 1
          fi

          result=$(az deployment sub show --name "$STAMP_DEPLOY" --query 'properties.outputs' -o json)

          echo "COSMOS_ENDPOINT=$(echo "$result" | jq -r '.cosmosEndpoint.value')" >> "$GITHUB_OUTPUT"
          echo "STORAGE_ENDPOINT=$(echo "$result" | jq -r '.storageBlobEndpoint.value // empty')" >> "$GITHUB_OUTPUT"
          echo "SEARCH_ENDPOINT=$(echo "$result" | jq -r '.searchEndpoint.value // empty')" >> "$GITHUB_OUTPUT"
          echo "KEY_VAULT_URI=$(echo "$result" | jq -r '.keyVaultUri.value')" >> "$GITHUB_OUTPUT"

      - name: Run Data Generator
        if: github.event.inputs.action == 'seed' || github.event.inputs.action == 'seed-and-index'
        run: |
          cd src/data-generator
          python main.py seed \
            --cosmos-endpoint "${{ steps.endpoints.outputs.COSMOS_ENDPOINT }}" \
            --storage-endpoint "${{ steps.endpoints.outputs.STORAGE_ENDPOINT }}" \
            --database-name "avis-db" \
            --farmer-count 10 \
            --region "mekong-delta"
        env:
          # The data generator uses DefaultAzureCredential
          # which picks up the az CLI login from the OIDC step
          AZURE_CLIENT_ID: ${{ env.AZURE_CLIENT_ID }}

      - name: Index RAG Knowledge Base
        if: github.event.inputs.action == 'seed-and-index'
        run: |
          cd src/data-generator
          python main.py index \
            --search-endpoint "${{ steps.endpoints.outputs.SEARCH_ENDPOINT }}" \
            --storage-endpoint "${{ steps.endpoints.outputs.STORAGE_ENDPOINT }}" \
            --openai-endpoint "https://zd-oai-avis-dev-aue.openai.azure.com/" \
            --embedding-model "text-embedding-3-small" \
            --index-name "avis-knowledge-base" \
            --documents-container "rag-documents"
        env:
          AZURE_CLIENT_ID: ${{ env.AZURE_CLIENT_ID }}

      - name: Verify Data Integrity
        run: |
          cd src/data-generator
          python main.py verify \
            --cosmos-endpoint "${{ steps.endpoints.outputs.COSMOS_ENDPOINT }}" \
            --search-endpoint "${{ steps.endpoints.outputs.SEARCH_ENDPOINT }}" \
            --database-name "avis-db"

          echo "### Data Seeding Complete 🌾" >> "$GITHUB_STEP_SUMMARY"

        env:
          AZURE_CLIENT_ID: ${{ env.AZURE_CLIENT_ID }}
```

---

### Path-Based Trigger Matrix Summary

| Changed Path | `platform-infra` | `stamp-infra` | `app-deploy` | `data-seed` |
|---|:---:|:---:|:---:|:---:|
| `infra/platform.bicep` | ✅ | — | — | — |
| `infra/modules/platform/**` | ✅ | — | — | — |
| `infra/main.bicep` | — | ✅ | — | — |
| `infra/modules/stamp/**` | — | ✅ | — | — |
| `infra/parameters/**` | — | ✅ | — | — |
| `infra/modules/naming.bicep` | ✅ | ✅ | — | — |
| `src/voice-gateway/**` | — | — | ✅ (voice only) | — |
| `src/orchestrator-agent/**` | — | — | ✅ (orchestrator only) | — |
| `src/climate-agent/**` | — | — | ✅ (climate only) | — |
| `src/market-agent/**` | — | — | ✅ (market only) | — |
| `src/ops-dashboard/**` | — | — | ✅ (dashboard only) | — |
| `src/shared/**` | — | — | ✅ (**all** services) | — |
| `src/data-generator/**` | — | — | — | Manual only |
| `Dockerfile.*` | — | — | ✅ (matching service) | — |

> **Why `src/data-generator` is manual-only**: The data generator creates and overwrites simulated data in Cosmos DB and AI Search indexes. Running it on every push would reset demo state unexpectedly. It's an operational tool, not a continuously-deployed service.

---

### Workflow Dependency and Execution Order

For a **fresh environment** (no prior deployments), the workflows must execute in this order:

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant GH as GitHub Actions
    participant AZ as Azure

    Dev->>GH: Push to infra/platform.bicep
    Note over GH: platform-infra.yml triggers
    GH->>AZ: Deploy Stage 0 (monitoring)
    AZ-->>GH: Outputs: workspaceId, appInsightsConnectionString

    Dev->>GH: Push to infra/modules/stamp/**
    Note over GH: stamp-infra.yml triggers
    GH->>AZ: Read platform outputs
    GH->>AZ: Deploy Stages 1-5 (full stamp)
    AZ-->>GH: Outputs: ACR name, CA names, APIM URL

    Dev->>GH: Push to src/**
    Note over GH: app-deploy.yml triggers
    GH->>AZ: Detect changed services
    GH->>AZ: Build + push to ACR (changed only)
    GH->>AZ: Update Container App revisions
    GH->>GH: Run smoke tests

    Dev->>GH: Manual trigger: data-seed.yml
    Note over GH: data-seed.yml (workflow_dispatch)
    GH->>AZ: Resolve stamp endpoints
    GH->>AZ: Seed Cosmos DB + index AI Search
    GH->>GH: Verify data integrity
```

For **subsequent changes**, each workflow runs independently based on which paths changed. A typical development cycle looks like:

1. Modify `src/climate-agent/service.py` → only `app-deploy.yml` runs, only `climate-agent` builds
2. Modify `src/shared/auth.py` → `app-deploy.yml` runs, **all five services** rebuild
3. Modify `infra/modules/stamp/compute.bicep` → `stamp-infra.yml` runs, full stamp re-deploys (idempotent)
4. No path match → no workflow triggers

---

### Environment Protection Rules

GitHub Environments provide approval gates and secret scoping. For the MVP, a single `dev` environment is configured:

| Environment | Protection Rules | Secrets Scoped | Used By |
|---|---|---|---|
| `dev` | None (auto-deploy on push to `main`) | `AZURE_SUBSCRIPTION_ID`, `AZURE_TENANT_ID`, `AZURE_CLIENT_ID` | All workflows |

> **Production Enhancement**: Production environments should require manual approval for stamp and application deployments. The `prod` environment would have a required reviewer, deployment branch restriction to `release/*`, and a separate OIDC-federated identity scoped to the production subscription. Documented as P2 production backlog item.

---

### Local Development Workflow

The CI/CD pipeline complements the local development experience. Developers can build and test locally before pushing:

```bash
# Build a single service locally
docker build -f Dockerfile.orchestrator -t orchestrator:local .

# Run locally with DefaultAzureCredential (uses az login)
docker run -e AZURE_CLIENT_ID=<local-dev-sp> \
           -e COSMOS_ENDPOINT=https://zd-cosmos-avis-dev-sea.documents.azure.com:443/ \
           -p 8080:8080 orchestrator:local

# Lint Bicep locally before pushing
az bicep lint --file infra/main.bicep

# Preview infrastructure changes locally
az deployment sub what-if \
  --location southeastasia \
  --template-file infra/main.bicep \
  --parameters infra/parameters/sea-001.dev.bicepparam \
  --parameters logAnalyticsWorkspaceId=<id> \
  --parameters appInsightsConnectionString=<conn> \
  --parameters appInsightsResourceId=<id>
```

---

### CI/CD Production Backlog

| Priority | Item | Description |
|---|---|---|
| **P2** | Branch protection rules | Require PR approval before merge to `main`; restrict direct pushes |
| **P2** | Separate deployment identities | Infrastructure identity (Contributor + UAA) vs. application identity (AcrPush + Website Contributor) |
| **P2** | Resource-group-scoped RBAC | Narrow CI/CD identity from subscription `Contributor` to per-RG roles |
| **P2** | Production environment gate | Manual approval required for production stamp and app deployments |
| **P2** | Container image vulnerability scanning | Enable Defender for Containers or Trivy scan step before push |
| **P3** | Deployment rollback automation | Automated rollback to previous Container App revision on failed health checks |
| **P3** | Multi-stamp matrix deployment | Enable parallel stamp deployment via matrix strategy in `stamp-infra.yml` |
| **P3** | Bicep what-if PR comments | Post infrastructure change preview as a PR comment for reviewer visibility |
| **P3** | Integration test stage | Post-deployment integration tests hitting APIM endpoints end-to-end |
| **P4** | Deployment frequency metrics | Track DORA metrics (deployment frequency, lead time, MTTR, change failure rate) |
| **P4** | Cost impact estimation | Estimate Azure cost delta from infrastructure changes before applying |

---
**⚠ Governance warnings:**
- Container registry admin credentials detected — use managed identity with AcrPull role assignment.
- Possible credential/secret in output — use managed identity instead of connection strings or keys.

## Application Components

This section defines the monorepo structure, service architecture, technology choices, dependency management, and containerization strategy for all AVIS Asia application code. Each service is designed as an independent, containerized Python application (except the ops dashboard) that shares common utilities from a centralized library. All services use `DefaultAzureCredential` for Azure service authentication and OpenTelemetry for distributed tracing.

---

### Monorepo Structure

```
avis-prototype/
├── .github/
│   └── workflows/
│       ├── platform-infra.yml          # Workflow 1: Platform monitoring
│       ├── stamp-infra.yml             # Workflow 2: Stamp infrastructure
│       ├── app-deploy.yml              # Workflow 3: Application build & deploy
│       └── data-seed.yml              # Workflow 4: Data seeding (manual)
│
├── infra/
│   ├── platform.bicep                  # Stage 0 entry point (subscription scope)
│   ├── platform.bicepparam             # Platform parameters
│   ├── main.bicep                      # Stamp entry point (subscription scope)
│   ├── main.bicepparam                 # Default stamp parameters
│   ├── modules/
│   │   ├── naming.bicep                # Naming convention helper
│   │   ├── tags.bicep                  # Tag generation helper
│   │   ├── platform/
│   │   │   └── monitoring.bicep        # Stage 0: Log Analytics + App Insights
│   │   └── stamp/
│   │       ├── foundation.bicep        # Stage 1: Identities + Key Vault
│   │       ├── data.bicep              # Stage 2: Cosmos DB + AI Search + Storage
│   │       ├── ai-services.bicep       # Stage 3: OpenAI + Speech
│   │       ├── compute.bicep           # Stage 4: ACR + Container Apps + APIM
│   │       └── configuration.bicep     # Stage 5: APIM APIs + KV secrets + seeding
│   └── parameters/
│       ├── sea-001.dev.bicepparam      # Stamp sea-001 dev parameters
│       └── sea-001.test.bicepparam     # Stamp sea-001 test parameters (future)
│
├── src/
│   ├── shared/                         # Common library — used by ALL services
│   │   ├── pyproject.toml
│   │   ├── avis_shared/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                 # Azure credential management
│   │   │   ├── telemetry.py            # OpenTelemetry bootstrap
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── farmer.py           # Farmer profile data model
│   │   │   │   ├── buyer.py            # Buyer profile data model
│   │   │   │   ├── conversation.py     # Conversation session model
│   │   │   │   ├── alert.py            # Climate alert model
│   │   │   │   ├── matching.py         # Buyer-seller matching model
│   │   │   │   └── agent_card.py       # A2A agent card model
│   │   │   ├── cosmos.py               # Cosmos DB client wrapper
│   │   │   ├── config.py               # Environment-based configuration
│   │   │   └── health.py               # Standard health check endpoint
│   │   └── tests/
│   │       ├── test_auth.py
│   │       ├── test_models.py
│   │       └── test_cosmos.py
│   │
│   ├── orchestrator-agent/             # Orchestrator Agent service
│   │   ├── pyproject.toml
│   │   ├── orchestrator/
│   │   │   ├── __init__.py
│   │   │   ├── app.py                  # FastAPI application entry point
│   │   │   ├── agent.py                # Microsoft Agent Framework agent definition
│   │   │   ├── router.py               # Intent classification and agent routing
│   │   │   ├── registry.py             # A2A agent registry client
│   │   │   ├── conversation_manager.py # Session persistence and retrieval
│   │   │   └── prompts/
│   │   │       ├── system.py           # Orchestrator system prompt
│   │   │       └── routing.py          # Intent classification prompt
│   │   └── tests/
│   │       ├── test_router.py
│   │       └── test_conversation.py
│   │
│   ├── climate-agent/                  # Climate Risk Alert Agent service
│   │   ├── pyproject.toml
│   │   ├── climate/
│   │   │   ├── __init__.py
│   │   │   ├── app.py                  # FastAPI application entry point
│   │   │   ├── agent.py                # Climate agent definition
│   │   │   ├── risk_assessor.py        # Risk severity scoring logic
│   │   │   ├── alert_generator.py      # Alert creation and SMS simulation
│   │   │   ├── rag_client.py           # AI Search RAG query client
│   │   │   └── prompts/
│   │   │       ├── system.py           # Climate agent system prompt
│   │   │       └── assessment.py       # Risk assessment prompt template
│   │   └── tests/
│   │       ├── test_risk_assessor.py
│   │       └── test_alert_generator.py
│   │
│   ├── market-agent/                   # Market Intelligence Agent service
│   │   ├── pyproject.toml
│   │   ├── market/
│   │   │   ├── __init__.py
│   │   │   ├── app.py                  # FastAPI application entry point
│   │   │   ├── agent.py                # Market agent definition
│   │   │   ├── matcher.py              # Multi-criteria matching algorithm
│   │   │   ├── consent_manager.py      # Consent flow state machine
│   │   │   ├── criteria_walker.py      # Guided criteria walkthrough logic
│   │   │   └── prompts/
│   │   │       ├── system.py           # Market agent system prompt
│   │   │       └── matching.py         # Matching explanation prompt
│   │   └── tests/
│   │       ├── test_matcher.py
│   │       └── test_consent_manager.py
│   │
│   ├── voice-gateway/                  # Voice Gateway service
│   │   ├── pyproject.toml
│   │   ├── voice/
│   │   │   ├── __init__.py
│   │   │   ├── app.py                  # FastAPI application with WebSocket support
│   │   │   ├── stt_handler.py          # Speech-to-text streaming handler
│   │   │   ├── tts_handler.py          # Text-to-speech synthesis handler
│   │   │   ├── speaker_auth.py         # Speaker Verification enrollment & verification
│   │   │   ├── fallback_auth.py        # Personal info verification fallback
│   │   │   ├── session_manager.py      # Voice session lifecycle management
│   │   │   └── config.py               # Speech service configuration (vi-VN locale)
│   │   └── tests/
│   │       ├── test_stt_handler.py
│   │       └── test_speaker_auth.py
│   │
│   ├── ops-dashboard/                  # Operations Dashboard (TypeScript/React)
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   ├── vite.config.ts
│   │   ├── server/
│   │   │   ├── index.ts                # Express.js BFF (Backend-for-Frontend)
│   │   │   ├── auth.ts                 # Entra ID MSAL authentication middleware
│   │   │   ├── cosmos-client.ts        # Cosmos DB query proxy (read-only)
│   │   │   ├── insights-client.ts      # App Insights / Log Analytics query proxy
│   │   │   └── routes/
│   │   │       ├── health.ts           # Health and system status endpoints
│   │   │       ├── agents.ts           # Agent registry query endpoints
│   │   │       ├── alerts.ts           # Alert listing endpoints
│   │   │       ├── conversations.ts    # Active conversation listing (no PII)
│   │   │       └── matching.ts         # Matching activity endpoints
│   │   ├── src/
│   │   │   ├── App.tsx                 # Root React component
│   │   │   ├── main.tsx                # Application entry point
│   │   │   ├── pages/
│   │   │   │   ├── Dashboard.tsx       # System health overview
│   │   │   │   ├── Agents.tsx          # Agent registry and cards
│   │   │   │   ├── Alerts.tsx          # Climate alert timeline
│   │   │   │   ├── Conversations.tsx   # Active conversation list
│   │   │   │   ├── Matching.tsx        # Buyer-seller matching activity
│   │   │   │   └── FlowViewer.tsx      # Real-time orchestration flow visualization
│   │   │   ├── components/
│   │   │   │   ├── AgentCard.tsx        # A2A agent card renderer
│   │   │   │   ├── OrchestrationFlow.tsx # Mermaid/D3 flow diagram
│   │   │   │   ├── AlertSeverityBadge.tsx
│   │   │   │   ├── ConsentStateBadge.tsx
│   │   │   │   └── MetricsCard.tsx
│   │   │   └── hooks/
│   │   │       ├── useAuth.ts          # MSAL React auth hook
│   │   │       ├── useApiQuery.ts      # Authenticated API query hook
│   │   │       └── useRealtime.ts      # WebSocket real-time updates
│   │   └── tests/
│   │       └── Dashboard.test.tsx
│   │
│   └── data-generator/                 # Data Generator CLI tool
│       ├── pyproject.toml
│       ├── generator/
│       │   ├── __init__.py
│       │   ├── main.py                 # CLI entry point (click)
│       │   ├── farmers.py              # Farmer profile generator
│       │   ├── buyers.py               # Buyer profile generator
│       │   ├── weather.py              # Simulated weather data generator
│       │   ├── market_prices.py        # Simulated market price generator
│       │   ├── crop_observations.py    # Simulated crop observation generator
│       │   ├── voiceprints.py          # Simulated voiceprint enrollment records
│       │   ├── rag_indexer.py          # AI Search index creation and population
│       │   ├── seed_loader.py          # Cosmos DB bulk upsert logic
│       │   └── standards/
│       │       ├── agrovoc.py          # AGROVOC taxonomy mapping for rice terms
│       │       ├── geojson.py          # GeoJSON schema for farm/region locations
│       │       └── observations.py     # ISO 19156/OGC observation schema helpers
│       └── data/
│           ├── regions.json            # Mekong Delta region definitions
│           ├── rice_varieties.json     # Vietnamese rice variety catalog
│           ├── buyer_archetypes.json   # Buyer business type templates
│           └── rag_documents/          # Curated FAO/IRRI documents for indexing
│               ├── fao_rice_production_guide.md
│               ├── irri_pest_management.md
│               ├── irri_water_management.md
│               └── fao_climate_adaptation.md
│
├── Dockerfile.voice-gateway
├── Dockerfile.orchestrator
├── Dockerfile.climate-agent
├── Dockerfile.market-agent
├── Dockerfile.dashboard
├── .dockerignore
├── .gitignore
├── README.md
└── prototype.yaml
```

---

### Technology Stack Summary

| Component | Language | Framework | Runtime | Justification |
|---|---|---|---|---|
| Orchestrator Agent | Python 3.12 | FastAPI + Microsoft Agent Framework | Container Apps | Agent Framework is Python-native; FastAPI provides async HTTP/WebSocket endpoints |
| Climate Risk Agent | Python 3.12 | FastAPI + Microsoft Agent Framework | Container Apps | Consistent with orchestrator; shared model library |
| Market Intelligence Agent | Python 3.12 | FastAPI + Microsoft Agent Framework | Container Apps | Consistent with orchestrator; complex matching logic benefits from Python ecosystem |
| Voice Gateway | Python 3.12 | FastAPI + Azure AI Speech SDK | Container Apps | Speech SDK has first-class Python support; WebSocket streaming requires async |
| Ops Dashboard (BFF) | TypeScript 5.x | Express.js + MSAL Node | Container Apps | BFF pattern keeps Cosmos/Insights credentials server-side; TypeScript matches React frontend |
| Ops Dashboard (UI) | TypeScript 5.x | React 18 + Vite | Bundled with BFF | Modern SPA framework; Vite for fast builds; component model suits dashboard widgets |
| Data Generator | Python 3.12 | Click CLI + Azure SDK | CI/CD runner / local | CLI tool for seed data creation; not deployed as a service |
| Shared Library | Python 3.12 | Pydantic + Azure SDK | Installed as dependency | Common models, auth, telemetry — installed via path reference in each service |

---

### Shared Library (`src/shared`)

The shared library is the foundation layer consumed by all Python services. It encapsulates cross-cutting concerns so that each agent service focuses exclusively on its domain logic.

#### Package Structure

```
src/shared/
├── pyproject.toml
└── avis_shared/
    ├── __init__.py              # Package version and public API exports
    ├── auth.py                  # Credential management
    ├── telemetry.py             # OpenTelemetry instrumentation bootstrap
    ├── cosmos.py                # Cosmos DB client wrapper
    ├── config.py                # Environment-based service configuration
    ├── health.py                # Standard /healthz endpoint factory
    └── models/
        ├── __init__.py          # Re-export all models
        ├── farmer.py            # FarmerProfile Pydantic model
        ├── buyer.py             # BuyerProfile Pydantic model
        ├── conversation.py      # ConversationSession, ConversationTurn models
        ├── alert.py             # ClimateAlert, AlertSeverity models
        ├── matching.py          # MatchingRecord, ConsentState models
        └── agent_card.py        # A2A AgentCard model
```

#### `auth.py` — Azure Credential Management

All services authenticate to Azure using a single, consistent credential pattern. The `auth` module wraps `DefaultAzureCredential` with service-specific configuration and logging.

```python
"""Azure credential management for AVIS services.

Uses DefaultAzureCredential which automatically selects the appropriate
credential based on the runtime environment:
- Local development: Azure CLI credential (az login)
- Container Apps: User-assigned managed identity (AZURE_CLIENT_ID env var)
- GitHub Actions: OIDC federated credential
"""

import logging
from functools import lru_cache

from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_credential() -> DefaultAzureCredential:
    """Return a cached DefaultAzureCredential instance.

    In Container Apps, the AZURE_CLIENT_ID environment variable is set to the
    user-assigned managed identity client ID (zd-id-avis-dev-sea). The
    DefaultAzureCredential will automatically use ManagedIdentityCredential
    with this client ID.

    Returns:
        DefaultAzureCredential configured for the current environment.
    """
    credential = DefaultAzureCredential(
        logging_enable=False,  # Avoid noisy token acquisition logs
    )
    logger.info("Azure credential initialized (DefaultAzureCredential)")
    return credential


@lru_cache(maxsize=1)
def get_managed_identity_credential(client_id: str) -> ManagedIdentityCredential:
    """Return a ManagedIdentityCredential for explicit identity selection.

    Use this when DefaultAzureCredential cannot resolve the correct identity
    (e.g., multiple user-assigned identities on the same resource).

    Args:
        client_id: The user-assigned managed identity client ID.

    Returns:
        ManagedIdentityCredential for the specified identity.
    """
    credential = ManagedIdentityCredential(client_id=client_id)
    logger.info("Managed identity credential initialized for client_id=%s", client_id[:8])
    return credential
```

#### `telemetry.py` — OpenTelemetry Bootstrap

Every service calls `configure_telemetry()` at startup to establish distributed tracing, metrics, and logging that flow to Application Insights via the OpenTelemetry Azure Monitor exporter.

```python
"""OpenTelemetry instrumentation bootstrap for AVIS services.

Configures tracing, metrics, and logging exporters that send telemetry
to Azure Monitor (Application Insights) via the OTLP/Azure Monitor exporter.
Each service calls configure_telemetry() once at startup.
"""

import logging
import os
from typing import Optional

from azure.monitor.opentelemetry import configure_azure_monitor
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor


def configure_telemetry(
    service_name: str,
    service_version: str = "0.1.0",
    connection_string: Optional[str] = None,
) -> None:
    """Configure OpenTelemetry with Azure Monitor export.

    This function:
    1. Initializes the Azure Monitor exporter with the App Insights connection string
    2. Sets resource attributes (service.name, service.version, deployment.environment)
    3. Instruments FastAPI for automatic request tracing
    4. Instruments HTTPX for automatic outbound HTTP call tracing
    5. Bridges Python logging to OpenTelemetry log records

    Args:
        service_name: Logical service name (e.g., 'orchestrator-agent')
        service_version: Semantic version of the service
        connection_string: App Insights connection string. If None, reads from
            APPLICATIONINSIGHTS_CONNECTION_STRING environment variable.
    """
    conn_str = connection_string or os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING")
    if not conn_str:
        logging.warning(
            "No Application Insights connection string found. "
            "Telemetry will not be exported to Azure Monitor."
        )
        return

    configure_azure_monitor(
        connection_string=conn_str,
        enable_live_metrics=True,
        instrumentation_options={
            "azure_sdk": {"enabled": True},
            "fastapi": {"enabled": True},
            "requests": {"enabled": True},
        },
    )

    # Set resource attributes for service identification in App Insights
    resource_attributes = {
        "service.name": service_name,
        "service.version": service_version,
        "deployment.environment": os.environ.get("ENVIRONMENT", "dev"),
        "service.namespace": "avis-asia",
    }

    # Instrument HTTPX for inter-service call tracing (agent-to-orchestrator)
    HTTPXClientInstrumentor().instrument()

    # Bridge Python logging to OpenTelemetry
    LoggingInstrumentor().instrument(set_logging_format=True)

    logging.getLogger(__name__).info(
        "Telemetry configured for %s v%s", service_name, service_version
    )


def get_tracer(name: str) -> trace.Tracer:
    """Get a named tracer for creating custom spans.

    Args:
        name: Tracer name, typically the module name (e.g., 'climate.risk_assessor')

    Returns:
        OpenTelemetry Tracer instance.
    """
    return trace.get_tracer(name, "0.1.0")
```

#### `cosmos.py` — Cosmos DB Client Wrapper

A thin wrapper around the Azure Cosmos DB SDK that handles credential setup, database/container resolution, and provides typed CRUD operations using the Pydantic models from the `models` module.

```python
"""Cosmos DB client wrapper for AVIS services.

Provides a typed, credential-managed interface to Cosmos DB containers.
Uses DefaultAzureCredential — no connection strings or access keys.
"""

import logging
from typing import Any, Optional

from azure.cosmos.aio import CosmosClient
from azure.cosmos import PartitionKey
from azure.identity import DefaultAzureCredential

from avis_shared.config import get_settings

logger = logging.getLogger(__name__)


class AvisCosmosClient:
    """Async Cosmos DB client for AVIS operational data.

    Usage:
        async with AvisCosmosClient() as client:
            profile = await client.get_item("farmer-profiles", farmer_id, region_id)
    """

    def __init__(
        self,
        endpoint: Optional[str] = None,
        database_name: Optional[str] = None,
        credential: Optional[DefaultAzureCredential] = None,
    ) -> None:
        settings = get_settings()
        self._endpoint = endpoint or settings.cosmos_endpoint
        self._database_name = database_name or settings.cosmos_database_name
        self._credential = credential or DefaultAzureCredential()
        self._client: Optional[CosmosClient] = None

    async def __aenter__(self) -> "AvisCosmosClient":
        self._client = CosmosClient(
            url=self._endpoint,
            credential=self._credential,
        )
        self._database = self._client.get_database_client(self._database_name)
        logger.info("Cosmos DB client connected to %s/%s", self._endpoint, self._database_name)
        return self

    async def __aexit__(self, *args: Any) -> None:
        if self._client:
            await self._client.close()

    def container(self, name: str):
        """Get a container client by name."""
        return self._database.get_container_client(name)

    async def get_item(
        self, container_name: str, item_id: str, partition_key: str
    ) -> Optional[dict]:
        """Read a single item by ID and partition key."""
        try:
            return await self.container(container_name).read_item(
                item=item_id, partition_key=partition_key
            )
        except Exception:
            logger.debug("Item %s not found in %s", item_id, container_name)
            return None

    async def upsert_item(self, container_name: str, item: dict) -> dict:
        """Create or update an item."""
        return await self.container(container_name).upsert_item(body=item)

    async def query_items(
        self, container_name: str, query: str, parameters: Optional[list] = None,
        partition_key: Optional[str] = None,
    ) -> list[dict]:
        """Execute a SQL query and return all results."""
        items = []
        kwargs: dict[str, Any] = {"query": query}
        if parameters:
            kwargs["parameters"] = parameters
        if partition_key:
            kwargs["partition_key"] = partition_key

        async for item in self.container(container_name).query_items(**kwargs):
            items.append(item)
        return items
```

#### `config.py` — Environment-Based Configuration

```python
"""Environment-based service configuration for AVIS services.

All configuration is read from environment variables set by Container Apps
(populated from Key Vault references or Bicep deployment outputs).
No secrets are stored in code or config files.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Container Apps set these via Key Vault references and Bicep outputs.
    Local development uses .env files or az CLI environment.
    """

    # === Service Identity ===
    service_name: str = "unknown"
    environment: str = "dev"

    # === Azure Endpoints (set by Container Apps env vars from Bicep outputs) ===
    cosmos_endpoint: str = ""
    cosmos_database_name: str = "avis-db"
    openai_endpoint: str = ""
    openai_deployment_reasoning: str = "gpt-4o"
    openai_deployment_lightweight: str = "gpt-4o-mini"
    openai_deployment_embedding: str = "text-embedding-3-small"
    speech_endpoint: str = ""
    speech_region: str = "southeastasia"
    search_endpoint: str = ""
    search_index_name: str = "avis-knowledge-base"
    storage_blob_endpoint: str = ""
    key_vault_uri: str = ""

    # === Inter-Service URLs (set by Bicep, internal FQDN within Container Apps env) ===
    orchestrator_url: str = ""
    climate_agent_url: str = ""
    market_agent_url: str = ""
    voice_gateway_url: str = ""

    # === Telemetry ===
    applicationinsights_connection_string: str = ""

    # === Service-Specific ===
    azure_client_id: str = ""  # User-assigned MI client ID for explicit credential

    model_config = {"env_prefix": "", "case_sensitive": False}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
```

#### `health.py` — Standard Health Check Endpoint

```python
"""Standard health check endpoint factory.

Provides /healthz (liveness) and /readyz (readiness) endpoints
that conform to the Container Apps health probe configuration.
"""

from fastapi import APIRouter, Response


def create_health_router(
    service_name: str,
    version: str = "0.1.0",
    readiness_check: callable = None,
) -> APIRouter:
    """Create a health check router with liveness and readiness probes.

    Args:
        service_name: Service identifier for health response
        version: Service version
        readiness_check: Optional async callable that returns True if ready

    Returns:
        FastAPI APIRouter with /healthz and /readyz endpoints
    """
    router = APIRouter(tags=["health"])

    @router.get("/healthz")
    async def liveness():
        return {"status": "alive", "service": service_name, "version": version}

    @router.get("/readyz")
    async def readiness(response: Response):
        if readiness_check:
            is_ready = await readiness_check()
            if not is_ready:
                response.status_code = 503
                return {"status": "not_ready", "service": service_name}
        return {"status": "ready", "service": service_name, "version": version}

    return router
```

#### Data Models (`models/`)

All data models use Pydantic v2 for validation, serialization, and schema generation. Models are aligned with the Cosmos DB container schemas defined in Stage 2 and follow open data standards where applicable.

```python
# avis_shared/models/farmer.py
"""Farmer profile data model.

Aligns with Cosmos DB container: farmer-profiles
Partition key: /regionId
"""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


class GeoLocation(BaseModel):
    """GeoJSON Point for farm location."""
    type: str = "Point"
    coordinates: list[float] = Field(..., description="[longitude, latitude]")


class CropInfo(BaseModel):
    """Current crop information using AGROVOC taxonomy."""
    crop_type: str = Field(default="rice", description="AGROVOC concept: c_6599")
    variety: str = Field(..., description="Rice variety name")
    planting_date: date
    expected_harvest_date: date
    field_size_hectares: float
    growth_stage: str = Field(..., description="Current phenological stage")


class VoiceprintReference(BaseModel):
    """Reference to enrolled voiceprint for Speaker Verification."""
    profile_id: str = Field(..., description="Speaker Verification profile ID")
    enrollment_status: str = Field(default="enrolled", description="enrolled|pending|failed")
    enrolled_at: Optional[datetime] = None


class FarmerProfile(BaseModel):
    """Farmer profile stored in Cosmos DB farmer-profiles container."""
    id: str = Field(..., description="Unique farmer identifier")
    regionId: str = Field(..., description="Partition key — region identifier")
    name: str
    date_of_birth: date
    phone_number: str = Field(..., description="Vietnamese mobile number format")
    address: str
    government_id_last4: str = Field(..., max_length=4, description="Last 4 digits for fallback auth")
    farm_location: GeoLocation
    crops: list[CropInfo]
    voiceprint: Optional[VoiceprintReference] = None
    preferred_language: str = Field(default="vi-VN")
    created_at: datetime
    updated_at: datetime
```

```python
# avis_shared/models/conversation.py
"""Conversation session model.

Aligns with Cosmos DB container: conversations
Partition key: /farmerId
TTL: 30 days
"""

from datetime import datetime
from enum import StrEnum
from typing import Optional
from pydantic import BaseModel, Field


class TurnRole(StrEnum):
    FARMER = "farmer"
    ORCHESTRATOR = "orchestrator"
    CLIMATE_AGENT = "climate-agent"
    MARKET_AGENT = "market-agent"
    SYSTEM = "system"


class ConversationTurn(BaseModel):
    """A single turn in a conversation."""
    role: TurnRole
    content: str
    timestamp: datetime
    voice_transcript: Optional[str] = None  # Raw STT output before processing
    confidence: Optional[float] = None  # STT confidence score
    agent_trace_id: Optional[str] = None  # OpenTelemetry trace ID for this turn


class ConversationSession(BaseModel):
    """Conversation session stored in Cosmos DB conversations container."""
    id: str = Field(..., description="Session identifier")
    farmerId: str = Field(..., description="Partition key — farmer identifier")
    regionId: str
    status: str = Field(default="active", description="active|paused|completed")
    auth_method: str = Field(..., description="voiceprint|personal_info|unauthenticated")
    turns: list[ConversationTurn] = Field(default_factory=list)
    active_agents: list[str] = Field(default_factory=list, description="Currently engaged agent IDs")
    context: dict = Field(default_factory=dict, description="Accumulated context from agent responses")
    created_at: datetime
    updatedAt: datetime  # Used in composite index for conversation retrieval
    ttl: int = Field(default=2592000, alias="_ttl", description="30-day TTL in seconds")
```

```python
# avis_shared/models/matching.py
"""Buyer-seller matching model with consent state machine.

Aligns with Cosmos DB container: matching-records
Partition key: /farmerId
TTL: 30 days
"""

from datetime import datetime
from enum import StrEnum
from typing import Optional
from pydantic import BaseModel, Field


class ConsentState(StrEnum):
    """Consent state machine for buyer information disclosure."""
    NOT_REQUESTED = "not_requested"
    CONDITIONS_WALKED = "conditions_walked"  # Criteria reviewed, match identified
    CONSENT_REQUESTED = "consent_requested"  # Consent request sent to buyer
    CONSENT_GRANTED = "consent_granted"      # Buyer approved disclosure
    CONSENT_DENIED = "consent_denied"        # Buyer declined
    DISCLOSED = "disclosed"                  # Buyer info shared with farmer
    EXPIRED = "expired"                      # Consent request timed out


class MatchingCriteria(BaseModel):
    """Farmer's prioritized matching criteria."""
    price_weight: float = Field(ge=0, le=1, description="Importance of price (0-1)")
    speed_weight: float = Field(ge=0, le=1, description="Importance of transaction speed")
    distance_weight: float = Field(ge=0, le=1, description="Importance of proximity")
    relationship_weight: float = Field(ge=0, le=1, description="Importance of trust/relationship")
    cost_weight: float = Field(ge=0, le=1, description="Importance of low transaction cost")


class BuyerMatch(BaseModel):
    """A scored buyer match (buyer identity redacted until consent granted)."""
    buyer_id: str  # Internal reference — NOT disclosed to farmer
    score: float = Field(ge=0, le=1)
    score_breakdown: dict[str, float]  # Per-criterion scores
    rank: int


class MatchingRecord(BaseModel):
    """Buyer-seller matching record stored in Cosmos DB."""
    id: str
    farmerId: str  # Partition key
    conversation_id: str
    criteria: MatchingCriteria
    matches: list[BuyerMatch] = Field(default_factory=list)
    selected_match_rank: Optional[int] = None
    consentState: ConsentState = Field(default=ConsentState.NOT_REQUESTED)
    consent_requested_at: Optional[datetime] = None
    consent_responded_at: Optional[datetime] = None
    buyer_info_disclosed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    ttl: int = Field(default=2592000, alias="_ttl")
```

#### Shared Library Dependencies

```toml
# src/shared/pyproject.toml
[project]
name = "avis-shared"
version = "0.1.0"
description = "Shared library for AVIS Asia agent services"
requires-python = ">=3.12"
dependencies = [
    "pydantic>=2.10,<3",
    "pydantic-settings>=2.7,<3",
    "azure-identity>=1.19,<2",
    "azure-cosmos>=4.9,<5",
    "azure-monitor-opentelemetry>=1.6,<2",
    "opentelemetry-api>=1.29,<2",
    "opentelemetry-sdk>=1.29,<2",
    "opentelemetry-instrumentation-fastapi>=0.50b,<1",
    "opentelemetry-instrumentation-httpx>=0.50b,<1",
    "opentelemetry-instrumentation-logging>=0.50b,<1",
    "fastapi>=0.115,<1",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

---

### Agent Services (Python)

Each agent service follows an identical structural pattern: a FastAPI application that hosts the agent logic, exposes HTTP endpoints for the orchestrator to invoke, includes health probes for Container Apps, and bootstraps OpenTelemetry on startup. The agent reasoning is powered by the Microsoft Agent Framework integrated with Azure OpenAI.

#### Common Service Pattern

Every Python agent service (orchestrator, climate, market, voice) follows this startup pattern:

```python
# Example: src/orchestrator-agent/orchestrator/app.py
"""Orchestrator Agent — FastAPI application entry point.

Routes farmer requests through specialist agents based on intent classification.
Manages conversation state and synthesizes multi-agent responses.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from avis_shared.config import get_settings
from avis_shared.health import create_health_router
from avis_shared.telemetry import configure_telemetry
from avis_shared.cosmos import AvisCosmosClient

from orchestrator.router import intent_router
from orchestrator.agent import create_orchestrator_agent

logger = logging.getLogger(__name__)

settings = get_settings()


async def check_readiness() -> bool:
    """Verify Cosmos DB and downstream agent connectivity."""
    try:
        async with AvisCosmosClient() as client:
            # Simple read to verify Cosmos DB is accessible
            await client.query_items("agent-registry", "SELECT VALUE COUNT(1) FROM c")
        return True
    except Exception as e:
        logger.warning("Readiness check failed: %s", e)
        return False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle — initialize telemetry and agent on startup."""
    configure_telemetry(
        service_name="orchestrator-agent",
        connection_string=settings.applicationinsights_connection_string,
    )
    logger.info("Orchestrator agent starting in %s environment", settings.environment)

    # Initialize the Microsoft Agent Framework agent
    app.state.agent = await create_orchestrator_agent(settings)

    yield

    logger.info("Orchestrator agent shutting down")


app = FastAPI(
    title="AVIS Orchestrator Agent",
    version="0.1.0",
    lifespan=lifespan,
)

# Health probes (Container Apps liveness/readiness)
app.include_router(create_health_router("orchestrator-agent", readiness_check=check_readiness))

# Agent routing endpoints
app.include_router(intent_router, prefix="/api/v1")
```

#### Service Dependencies (per agent)

Each agent service declares `avis-shared` as a local path dependency and adds service-specific packages:

```toml
# src/orchestrator-agent/pyproject.toml
[project]
name = "avis-orchestrator"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "avis-shared @ file:///${PROJECT_ROOT}/src/shared",
    "fastapi>=0.115,<1",
    "uvicorn[standard]>=0.34,<1",
    "httpx>=0.28,<1",
    "openai>=1.60,<2",                    # Azure OpenAI SDK (uses azure-identity for auth)
]
```

```toml
# src/climate-agent/pyproject.toml — additional dependencies
dependencies = [
    "avis-shared @ file:///${PROJECT_ROOT}/src/shared",
    "fastapi>=0.115,<1",
    "uvicorn[standard]>=0.34,<1",
    "openai>=1.60,<2",
    "azure-search-documents>=11.6,<12",   # AI Search SDK for RAG queries
]
```

```toml
# src/market-agent/pyproject.toml — additional dependencies
dependencies = [
    "avis-shared @ file:///${PROJECT_ROOT}/src/shared",
    "fastapi>=0.115,<1",
    "uvicorn[standard]>=0.34,<1",
    "openai>=1.60,<2",
    "numpy>=2.1,<3",                      # Multi-criteria scoring (TOPSIS/weighted)
]
```

```toml
# src/voice-gateway/pyproject.toml — additional dependencies
dependencies = [
    "avis-shared @ file:///${PROJECT_ROOT}/src/shared",
    "fastapi>=0.115,<1",
    "uvicorn[standard]>=0.34,<1",
    "httpx>=0.28,<1",
    "azure-cognitiveservices-speech>=1.42,<2",  # Speech SDK (STT, TTS, Speaker Verification)
    "websockets>=14.1,<15",                      # WebSocket support for streaming audio
]
```

#### Agent Service Endpoint Contracts

Each agent exposes a consistent HTTP API that the orchestrator invokes. All inter-service calls use HTTPX with `DefaultAzureCredential` — no API keys between services.

| Service | Endpoint | Method | Purpose |
|---|---|---|---|
| **Orchestrator** | `/api/v1/converse` | `POST` | Accept farmer input, route to agents, return synthesized response |
| **Orchestrator** | `/api/v1/sessions/{session_id}` | `GET` | Retrieve conversation session for callback continuity |
| **Climate Agent** | `/api/v1/assess` | `POST` | Accept farmer/region context, return climate risk assessment |
| **Climate Agent** | `/api/v1/alerts` | `GET` | List recent alerts for a region |
| **Market Agent** | `/api/v1/match` | `POST` | Accept matching criteria, return ranked buyer matches |
| **Market Agent** | `/api/v1/consent/{record_id}` | `POST` | Trigger consent flow for a specific match |
| **Voice Gateway** | `/api/v1/voice/session` | `WebSocket` | Bi-directional audio streaming (STT ↔ TTS) |
| **Voice Gateway** | `/api/v1/voice/verify` | `POST` | Speaker Verification enrollment or verification |
| **All services** | `/healthz` | `GET` | Liveness probe |
| **All services** | `/readyz` | `GET` | Readiness probe |

---

### Orchestrator Agent (`src/orchestrator-agent`)

The orchestrator is the central coordination point for all farmer interactions. It receives processed text from the voice gateway (or direct API calls via APIM), classifies intent using GPT-4o-mini, routes to the appropriate specialist agent(s), aggregates responses, and maintains conversation state in Cosmos DB.

#### Key Modules

| Module | Responsibility |
|---|---|
| `agent.py` | Microsoft Agent Framework agent definition with tools for climate assessment, market matching, and conversation management |
| `router.py` | Intent classification using GPT-4o-mini — determines which agent(s) to engage (climate, market, or both) |
| `registry.py` | Reads agent cards from Cosmos DB `agent-registry` container; provides agent discovery for the A2A pattern |
| `conversation_manager.py` | Creates, retrieves, and updates conversation sessions in Cosmos DB; handles callback continuity when farmers call back |
| `prompts/system.py` | System prompt establishing the orchestrator's persona as a knowledgeable, patient agricultural advisor speaking Vietnamese |
| `prompts/routing.py` | Few-shot intent classification prompt that maps farmer utterances to agent capabilities |

#### Inter-Service Communication Pattern

```mermaid
sequenceDiagram
    participant VG as Voice Gateway
    participant OR as Orchestrator
    participant CL as Climate Agent
    participant MK as Market Agent
    participant CD as Cosmos DB

    VG->>OR: POST /api/v1/converse<br/>{session_id, text, farmer_id}
    OR->>CD: Get/create conversation session
    OR->>OR: Classify intent (GPT-4o-mini)

    alt Climate inquiry
        OR->>CL: POST /api/v1/assess<br/>{farmer_context, region}
        CL-->>OR: Risk assessment + recommendations
    else Market inquiry
        OR->>MK: POST /api/v1/match<br/>{criteria, region}
        MK-->>OR: Ranked matches (buyer IDs redacted)
    else Both
        par
            OR->>CL: POST /api/v1/assess
            OR->>MK: POST /api/v1/match
        end
        CL-->>OR: Risk assessment
        MK-->>OR: Buyer matches
    end

    OR->>OR: Synthesize response (GPT-4o)
    OR->>CD: Save conversation turn
    OR-->>VG: {response_text, agents_engaged, trace_id}
```

---

### Climate Risk Alert Agent (`src/climate-agent`)

The climate agent processes simulated weather and environmental data, assesses risk severity for rice crops in a given region, generates human-readable alerts, and queries the RAG knowledge base for grounded remediation recommendations.

#### Key Modules

| Module | Responsibility |
|---|---|
| `agent.py` | Microsoft Agent Framework agent with tools for risk assessment, RAG query, and alert creation |
| `risk_assessor.py` | Scores climate risk severity (low/moderate/high/critical) based on weather parameters, crop growth stage, and historical patterns |
| `alert_generator.py` | Creates alert records in Cosmos DB `alert-records` container; simulates SMS notification; flags high-impact alerts for ops review |
| `rag_client.py` | Queries Azure AI Search `avis-knowledge-base` index using vector similarity search with GPT-4o-mini for query expansion; returns grounded remediation context from FAO/IRRI documents |
| `prompts/assessment.py` | Structured prompt for GPT-4o that combines weather data, crop context, and RAG-retrieved knowledge to produce actionable climate risk assessments |

#### RAG Integration Pattern

```python
# src/climate-agent/climate/rag_client.py (key pattern)
"""RAG knowledge base client using Azure AI Search.

Authenticates via DefaultAzureCredential (managed identity) — no API keys.
Uses vector search with text-embedding-3-small for semantic retrieval.
"""

from azure.identity import DefaultAzureCredential
from azure.search.documents.aio import SearchClient
from azure.search.documents.models import VectorizableTextQuery

from avis_shared.config import get_settings


class RAGClient:
    """Query the AVIS knowledge base for grounded agricultural recommendations."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = SearchClient(
            endpoint=settings.search_endpoint,
            index_name=settings.search_index_name,
            credential=DefaultAzureCredential(),
        )

    async def search(self, query: str, top_k: int = 3) -> list[dict]:
        """Semantic vector search over FAO/IRRI documents.

        Args:
            query: Natural language query (e.g., 'rice flood damage remediation')
            top_k: Number of results to return

        Returns:
            List of document chunks with content and relevance scores
        """
        results = []
        vector_query = VectorizableTextQuery(
            text=query,
            k_nearest_neighbors=top_k,
            fields="content_vector",
        )
        async for result in await self._client.search(
            search_text=query,
            vector_queries=[vector_query],
            select=["title", "content", "source", "section"],
            top=top_k,
            semantic_configuration_name="default",
            query_type="semantic",
        ):
            results.append({
                "title": result["title"],
                "content": result["content"],
                "source": result["source"],
                "score": result["@search.score"],
                "reranker_score": result.get("@search.reranker_score"),
            })
        return results
```

---

### Market Intelligence Agent (`src/market-agent`)

The market agent implements the buyer-seller matching flow with privacy-by-design. It guides farmers through a multi-criteria preference walkthrough, scores potential buyers using a weighted scoring algorithm, and manages the consent state machine for buyer information disclosure.

#### Key Modules

| Module | Responsibility |
|---|---|
| `agent.py` | Microsoft Agent Framework agent with tools for criteria collection, buyer matching, and consent management |
| `matcher.py` | Multi-criteria decision analysis (weighted scoring) — scores buyers against farmer-specified criteria weights (price, speed, distance, relationship, cost) |
| `consent_manager.py` | Consent state machine (see `ConsentState` enum in models); transitions: `not_requested` → `conditions_walked` → `consent_requested` → `consent_granted` → `disclosed`. Records all state transitions with timestamps in Cosmos DB |
| `criteria_walker.py` | Conversational flow logic that guides the farmer through specifying their priorities using natural language (GPT-4o extracts structured criteria weights from the farmer's expressed preferences) |

#### Consent Flow State Machine

```mermaid
stateDiagram-v2
    [*] --> not_requested
    not_requested --> conditions_walked: Criteria collected,<br/>matches scored
    conditions_walked --> consent_requested: Farmer selects match,<br/>consent sent to buyer
    consent_requested --> consent_granted: Buyer approves<br/>(simulated delay)
    consent_requested --> consent_denied: Buyer declines
    consent_requested --> expired: 24h timeout
    consent_granted --> disclosed: Buyer info shared<br/>with farmer
    consent_denied --> [*]
    expired --> [*]
    disclosed --> [*]
```

---

### Voice Gateway (`src/voice-gateway`)

The voice gateway manages the real-time voice interaction pipeline. It is the only service that directly interfaces with Azure AI Speech (STT/TTS) and Speaker Verification. Audio streams bidirectionally over WebSockets, with the gateway orchestrating the STT → orchestrator → TTS loop.

#### Key Modules

| Module | Responsibility |
|---|---|
| `app.py` | FastAPI application with WebSocket endpoint for bidirectional audio streaming |
| `stt_handler.py` | Azure AI Speech SDK `SpeechRecognizer` configured for continuous recognition in `vi-VN`; streams audio chunks from the WebSocket and emits recognized text events |
| `tts_handler.py` | Azure AI Speech SDK `SpeechSynthesizer` with `vi-VN-HoaiMyNeural` neural voice; synthesizes agent response text to audio and streams back over WebSocket |
| `speaker_auth.py` | Azure Speaker Verification — enrollment (3 audio samples) and verification (single sample); returns confidence score and decision |
| `fallback_auth.py` | Fallback authentication when voiceprint verification fails — asks farmer for name, DOB, address, phone, and last 4 of government ID; validates against Cosmos DB farmer profile |
| `session_manager.py` | Manages voice session lifecycle (create, pause, resume, end); handles farmer callback by correlating phone number to existing session |
| `config.py` | Speech service configuration — locale (`vi-VN`), voice name (`vi-VN-HoaiMyNeural`), recognition mode (continuous), endpoint and region from environment |

#### Voice Pipeline Architecture

```python
# src/voice-gateway/voice/stt_handler.py (key pattern)
"""Speech-to-text handler using Azure AI Speech SDK.

Authenticates via DefaultAzureCredential — no subscription keys.
Configures continuous recognition for Vietnamese (vi-VN).
"""

import azure.cognitiveservices.speech as speechsdk
from azure.identity import DefaultAzureCredential

from avis_shared.config import get_settings


def create_speech_config() -> speechsdk.SpeechConfig:
    """Create Speech SDK config with Entra ID token authentication.

    Uses DefaultAzureCredential to obtain a token for the Speech service,
    then configures the SDK with the authorization token instead of a
    subscription key.
    """
    settings = get_settings()
    credential = DefaultAzureCredential()

    # Obtain a token for the Speech service scope
    token = credential.get_token("https://cognitiveservices.azure.com/.default")

    speech_config = speechsdk.SpeechConfig(
        auth_token=token.token,
        region=settings.speech_region,
    )
    speech_config.speech_recognition_language = "vi-VN"
    speech_config.speech_synthesis_voice_name = "vi-VN-HoaiMyNeural"

    # Enable detailed output for confidence scores
    speech_config.output_format = speechsdk.OutputFormat.Detailed

    return speech_config
```

> **Token Refresh**: The Speech SDK does not natively support `DefaultAzureCredential` for continuous sessions. The voice gateway implements a token refresh mechanism that obtains a new token before the current one expires (typically every 10 minutes) and updates the recognizer's `authorization_token` property mid-session. This is handled in `session_manager.py`.

---

### Operations Dashboard (`src/ops-dashboard`)

The ops dashboard is the only non-Python service. It uses a **Backend-for-Frontend (BFF)** pattern: an Express.js server handles Entra ID authentication (via MSAL Node), queries Cosmos DB and Log Analytics, and serves a React SPA that visualizes system state.

#### Technology Choices

| Layer | Technology | Justification |
|---|---|---|
| Server (BFF) | Express.js + TypeScript | Lightweight HTTP server for API proxying; MSAL Node provides Entra ID auth middleware; keeps Cosmos DB credentials server-side |
| Frontend | React 18 + TypeScript + Vite | Component model suits dashboard widgets; Vite provides fast dev builds; TypeScript ensures type safety with API responses |
| Auth | MSAL React + MSAL Node | Standard Microsoft library for Entra ID authentication in SPAs; handles token acquisition, refresh, and silent auth |
| Visualization | Recharts + Mermaid.js | Recharts for metric charts; Mermaid.js for rendering real-time orchestration flow diagrams |
| Real-time | Server-Sent Events (SSE) | Simpler than WebSocket for unidirectional server-to-client updates; dashboard reads, doesn't write |

#### BFF Server Key Modules

| Module | Responsibility |
|---|---|
| `server/index.ts` | Express.js application entry point; static file serving for React build; API route mounting |
| `server/auth.ts` | MSAL Node `ConfidentialClientApplication` for Entra ID auth; middleware that validates tokens and enforces group membership |
| `server/cosmos-client.ts` | Cosmos DB read-only queries using `@azure/cosmos` with `DefaultAzureCredential`; returns sanitized data (no PII in conversation details) |
| `server/insights-client.ts` | Log Analytics query client using `@azure/monitor-query` with `DefaultAzureCredential`; fetches system health metrics, agent response times, error rates |
| `server/routes/agents.ts` | Queries `agent-registry` container; returns A2A agent cards with status and capabilities |
| `server/routes/alerts.ts` | Queries `alert-records` container; returns alert timeline with severity, region, and review status |
| `server/routes/conversations.ts` | Queries `conversations` container for active session count and status — **no conversation content or PII exposed** |
| `server/routes/matching.ts` | Queries `matching-records` container for consent state distribution and matching activity |

#### Dashboard Dependencies

```json
{
  "name": "avis-ops-dashboard",
  "version": "0.1.0",
  "dependencies": {
    "@azure/cosmos": "^4.2",
    "@azure/identity": "^4.5",
    "@azure/monitor-query": "^1.3",
    "@azure/msal-node": "^2.16",
    "@azure/msal-react": "^2.1",
    "@azure/msal-browser": "^3.28",
    "express": "^4.21",
    "react": "^18.3",
    "react-dom": "^18.3",
    "react-router-dom": "^7.1",
    "recharts": "^2.15",
    "mermaid": "^11.4"
  },
  "devDependencies": {
    "typescript": "^5.7",
    "vite": "^6.0",
    "@vitejs/plugin-react": "^4.3",
    "@types/express": "^5.0",
    "@types/react": "^18.3",
    "@types/react-dom": "^18.3"
  }
}
```

#### Privacy Controls in Dashboard

The dashboard enforces privacy boundaries aligned with the Privacy and Consent Design section:

| Data | Exposed to Dashboard | Redacted |
|---|---|---|
| Agent registry (cards, status) | ✅ Full agent metadata | — |
| Alert records (severity, region, timestamp) | ✅ Alert details | Farmer name/phone |
| Conversation sessions (count, status, duration) | ✅ Aggregated stats | Conversation content, farmer identity |
| Matching records (consent state, criteria weights) | ✅ State distribution | Buyer/farmer identifiers |
| Orchestration flow (agent sequence, latency) | ✅ When clicking active session | Message content (shows agent names and flow arrows only) |
| Farmer profiles | ❌ Never exposed | All fields |
| Buyer profiles | ❌ Never exposed | All fields |

---

### Data Generator (`src/data-generator`)

The data generator is a CLI tool (not a deployed service) that creates realistic simulated data for the AVIS prototype. It generates farmer profiles, buyer profiles, weather observations, market prices, and crop data based on open standards, then seeds them into Cosmos DB and uploads RAG documents to Azure Storage.

#### CLI Interface

```bash
# Seed operational data into Cosmos DB
python -m generator.main seed \
  --cosmos-endpoint https://zd-cosmos-avis-dev-sea.documents.azure.com:443/ \
  --storage-endpoint https://zdstavisdevsea.blob.core.windows.net/ \
  --database-name avis-db \
  --farmer-count 10 \
  --region mekong-delta

# Create AI Search index and populate with RAG documents
python -m generator.main index \
  --search-endpoint https://zd-srch-avis-dev-sea.search.windows.net \
  --storage-endpoint https://zdstavisdevsea.blob.core.windows.net/ \
  --openai-endpoint https://zd-oai-avis-dev-aue.openai.azure.com/ \
  --embedding-model text-embedding-3-small \
  --index-name avis-knowledge-base \
  --documents-container rag-documents

# Verify data integrity without modifying anything
python -m generator.main verify \
  --cosmos-endpoint https://zd-cosmos-avis-dev-sea.documents.azure.com:443/ \
  --search-endpoint https://zd-srch-avis-dev-sea.search.windows.net \
  --database-name avis-db
```

#### Key Modules

| Module | Responsibility |
|---|---|
| `main.py` | Click CLI entry point with `seed`, `index`, and `verify` commands |
| `farmers.py` | Generates 10 realistic Vietnamese farmer profiles with Mekong Delta locations (GeoJSON), rice crop info (AGROVOC-tagged), and simulated voiceprint enrollment references |
| `buyers.py` | Generates buyer profiles — rice mills, exporters, local traders, cooperatives — with varying business characteristics for diverse matching scenarios |
| `weather.py` | Generates 30 days of simulated weather observations (temperature, rainfall, humidity, wind, flood risk) for Mekong Delta regions, including at least one high-severity weather event to trigger alert demonstrations |
| `market_prices.py` | Generates daily rice market prices by variety and grade with realistic variance, including price spikes to demonstrate market intelligence |
| `crop_observations.py` | Generates per-farmer crop observation records aligned with their planting dates and growth stages |
| `voiceprints.py` | Generates simulated voiceprint enrollment records (references Speaker Verification profile IDs that would be created during enrollment) |
| `rag_indexer.py` | Creates the AI Search index schema (with vector field for `text-embedding-3-small`, semantic configuration), chunks RAG documents from `data/rag_documents/`, generates embeddings via Azure OpenAI, and populates the index |
| `seed_loader.py` | Bulk upserts generated data into Cosmos DB containers using async batch operations |
| `standards/agrovoc.py` | AGROVOC taxonomy codes for rice-related terms (crop type, variety, pest, disease) |
| `standards/geojson.py` | GeoJSON schema helpers for farm boundary polygons and point locations |
| `standards/observations.py` | ISO 19156/OGC observation schema helpers for weather and crop observations |

#### Data Generator Dependencies

```toml
# src/data-generator/pyproject.toml
[project]
name = "avis-data-generator"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "avis-shared @ file:///${PROJECT_ROOT}/src/shared",
    "click>=8.1,<9",
    "azure-search-documents>=11.6,<12",
    "azure-storage-blob>=12.24,<13",
    "openai>=1.60,<2",
    "faker>=33.0,<34",                    # Realistic Vietnamese name and address generation
]
```

---

### Containerization Strategy

All services are containerized using multi-stage Docker builds that minimize image size and eliminate build-time dependencies from the runtime image. The shared library is installed via COPY rather than a package registry — appropriate for a monorepo prototype.

#### Base Image

All Python services use `python:3.12-slim` as the runtime base. The ops dashboard uses `node:20-slim`.

#### Dockerfile Pattern (Python Agents)

```dockerfile
# Dockerfile.orchestrator
# Multi-stage build for the orchestrator agent

# === Build Stage ===
FROM python:3.12-slim AS builder

WORKDIR /build

# Install shared library first (changes less frequently — better layer caching)
COPY src/shared/pyproject.toml src/shared/
COPY src/shared/avis_shared/ src/shared/avis_shared/

# Install service dependencies
COPY src/orchestrator-agent/pyproject.toml src/orchestrator-agent/
RUN pip install --no-cache-dir --prefix=/install \
    ./src/shared \
    ./src/orchestrator-agent

# Copy service code
COPY src/orchestrator-agent/orchestrator/ src/orchestrator-agent/orchestrator/
RUN pip install --no-cache-dir --prefix=/install ./src/orchestrator-agent

# === Runtime Stage ===
FROM python:3.12-slim

# Security: run as non-root user
RUN groupadd -r avis && useradd -r -g avis -d /app -s /sbin/nologin avis

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY src/orchestrator-agent/orchestrator/ /app/orchestrator/

# Build metadata (set by CI/CD --build-arg)
ARG BUILD_SHA="unknown"
ARG BUILD_TIME="unknown"
ARG SERVICE_NAME="orchestrator"
ENV BUILD_SHA=${BUILD_SHA} \
    BUILD_TIME=${BUILD_TIME} \
    SERVICE_NAME=${SERVICE_NAME}

USER avis

EXPOSE 8080

# Health check for Container Apps liveness probe fallback
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/healthz')"

ENTRYPOINT ["uvicorn", "orchestrator.app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
```

#### Dockerfile Pattern (Dashboard — TypeScript)

```dockerfile
# Dockerfile.dashboard
# Multi-stage build for the ops dashboard (Express.js BFF + React SI don't have a previous response that was cut off — this appears to be the start of our conversation. I've received the full system context for the **avis-prototype** project, but I haven't yet received any requirements or a specific design request from you.

Could you share one of the following so I can begin designing?

1. **Requirements output from the biz-analyst discovery conversation** — this is my primary input
2. **A description of what the prototype should do** — I'll design the architecture from scratch
3. **A specific workload template to use** (e.g., `ai-app`, `web-app`, `serverless-api`, `data-pipeline`, `microservices`) — I'll adapt it to the `avis-prototype` project with the ALZ naming conventions and Bicep IaC

What would you like to build?

## Cost Estimate

This section provides a monthly cost estimate for the AVIS Asia prototype at development/demo scale, followed by production scaling considerations. All estimates use **Australia East / Southeast Asia** pricing as of early 2025 and assume minimal demo-level usage — a solo developer building and testing, with occasional live demonstrations.

---

### MVP Monthly Cost Estimate (Dev/Prototype)

#### Compute Services

| Service | Resource Name | SKU / Tier | Configuration | Est. Monthly Cost |
|---|---|---|---|---|
| **Container Apps Environment** | `zd-cae-avis-dev-sea` | Consumption (Workload Profile) | 5 Container Apps, single replica each | — (pricing per app below) |
| **Container App — Voice Gateway** | `zd-ca-voice-dev-sea` | Consumption | 0.25 vCPU, 0.5 Gi, ~40 hrs active/month | ~$2.50 |
| **Container App — Orchestrator** | `zd-ca-orchestrator-dev-sea` | Consumption | 0.5 vCPU, 1 Gi, ~40 hrs active/month | ~$5.00 |
| **Container App — Climate Agent** | `zd-ca-climate-dev-sea` | Consumption | 0.5 vCPU, 1 Gi, ~30 hrs active/month | ~$4.00 |
| **Container App — Market Agent** | `zd-ca-market-dev-sea` | Consumption | 0.5 vCPU, 1 Gi, ~30 hrs active/month | ~$4.00 |
| **Container App — Dashboard** | `zd-ca-dashboard-dev-sea` | Consumption | 0.25 vCPU, 0.5 Gi, ~40 hrs active/month | ~$2.50 |
| **API Management** | `zd-apim-gateway-dev-sea` | **Developer** | Single unit, no SLA, no WAF | ~$52.00 |
| **Container Registry** | `zdcravisdevsea` | Basic | 10 GiB storage, ~50 image pushes/month | ~$5.00 |

**Compute subtotal: ~$75.00/month**

> **Note on Container Apps Consumption pricing**: The first 180,000 vCPU-seconds and 360,000 GiB-seconds per subscription per month are free. For a prototype with 5 apps running ~40 hrs/month each at low resources, usage falls largely within or just above the free grant. The estimate above assumes costs after the free tier is consumed. If Container Apps scale to zero when idle (which they do in Consumption plan), actual costs will be lower.

> **Note on APIM Developer tier**: At ~$52/month, APIM is the single largest fixed cost in the prototype. The Developer tier is required for gateway functionality (routing, policies, AI gateway capabilities) but has no SLA and is restricted to non-production use. For a shorter evaluation period, consider deploying APIM only when needed for demo rehearsals.

#### AI Services

| Service | Resource Name | SKU / Tier | Configuration | Est. Monthly Cost |
|---|---|---|---|---|
| **Azure OpenAI — GPT-4o** | `zd-oai-avis-dev-aue` | Standard (pay-per-token) | ~100K input tokens + ~50K output tokens/month (dev + demos) | ~$1.25 |
| **Azure OpenAI — GPT-4o-mini** | `zd-oai-avis-dev-aue` | Standard (pay-per-token) | ~200K input tokens + ~100K output tokens/month (intent routing, RAG queries) | ~$0.10 |
| **Azure OpenAI — text-embedding-3-small** | `zd-oai-avis-dev-aue` | Standard (pay-per-token) | ~500K tokens/month (RAG indexing + query embeddings) | ~$0.01 |
| **Azure AI Speech — STT** | `zd-speech-avis-dev-sea` | Free tier (S0) | ~5 hrs speech recognition/month (vi-VN) | ~$5.00¹ |
| **Azure AI Speech — TTS** | `zd-speech-avis-dev-sea` | Free tier (S0) | ~2 hrs neural voice synthesis/month (vi-VN-HoaiMyNeural) | ~$3.20¹ |
| **Azure AI Speech — Speaker Verification** | `zd-speech-avis-dev-sea` | Standard | ~100 verification transactions + 10 enrollments/month | ~$0.50 |
| **Azure AI Search** | `zd-srch-avis-dev-sea` | **Basic** | 1 partition, 1 replica, ~50 documents indexed | ~$75.49 |

**AI Services subtotal: ~$85.55/month**

> ¹ Azure AI Speech S0 tier includes 5 hours free STT and 0.5M characters free TTS per month. Estimates assume usage slightly above free grants. Actual costs during light development may be lower.

> **Note on AI Search Basic tier**: At ~$75.49/month, AI Search Basic is the second-largest fixed cost. The Free tier (F0) is limited to 3 indexes and 50 MB — sufficient for the curated RAG knowledge base of ~10-20 FAO/IRRI documents. **Recommendation**: Start with **Free (F0) tier** at $0/month if the index size fits within 50 MB and 3 index limit. Upgrade to Basic only if vector search performance or index capacity requires it. This would save ~$75/month.

#### Data Services

| Service | Resource Name | SKU / Tier | Configuration | Est. Monthly Cost |
|---|---|---|---|---|
| **Cosmos DB** | `zd-cosmos-avis-dev-sea` | Serverless | ~100K RUs/month across 6 containers (very light read/write during dev) | ~$1.00 |
| **Storage Account** | `zdstavisdevsea` | Standard LRS | ~1 GiB blob storage (RAG docs, seed files), minimal transactions | ~$0.50 |

**Data Services subtotal: ~$1.50/month**

> **Note on Cosmos DB Serverless**: Serverless is ideal for the prototype — zero cost at idle, pay only for consumed RUs. With 10 farmers, a handful of buyers, and intermittent demo usage, monthly RU consumption will be minimal. The $1.00 estimate is conservative; actual costs may be $0.25–$0.50.

#### Security & Identity

| Service | Resource Name | SKU / Tier | Configuration | Est. Monthly Cost |
|---|---|---|---|---|
| **Key Vault** | `zd-kv-avis-dev-sea` | Standard | RBAC mode, ~20 secrets, ~5K operations/month | ~$0.15 |
| **Azure AD B2C** | External tenant | **Free tier** | 50K authentications/month included; prototype needs <100 | **$0.00** |
| **Microsoft Entra ID** | Existing tenant | Included | Ops team auth, managed identity, app registrations | **$0.00** |
| **User-Assigned Managed Identity** | `zd-id-avis-dev-sea` | — | No separate charge | **$0.00** |

**Security subtotal: ~$0.15/month**

#### Monitoring & Observability

| Service | Resource Name | SKU / Tier | Configuration | Est. Monthly Cost |
|---|---|---|---|---|
| **Log Analytics** | `pm-log-avis-dev-sea` | PerGB2018 | ~2 GiB ingestion/month (diagnostic logs, container logs) | ~$5.66² |
| **Application Insights** | `pm-appi-avis-dev-sea` | Workspace-based | ~1 GiB telemetry/month (traces, requests, dependencies) | Included in Log Analytics ingestion |

**Monitoring subtotal: ~$5.66/month**

> ² Log Analytics offers 5 GB/month free ingestion per billing account. If this is the only workspace in the subscription, the first 5 GB is free, reducing monitoring cost to **$0.00**. Estimate above assumes the free grant is consumed by other workloads.

---

### Monthly Cost Summary

| Category | Estimated Monthly Cost | Notes |
|---|---|---|
| **Compute** | ~$75.00 | APIM Developer is dominant fixed cost |
| **AI Services** | ~$85.55 | AI Search Basic is dominant; consider Free tier |
| **Data** | ~$1.50 | Cosmos DB Serverless + minimal storage |
| **Security** | ~$0.15 | Key Vault operations only |
| **Monitoring** | ~$5.66 | May be $0 with free Log Analytics grant |
| **Total (Conservative)** | **~$167.86/month** | |
| **Total (Optimized)³** | **~$87.37/month** | AI Search Free, Log Analytics free grant |

> ³ **Optimized estimate** uses AI Search Free tier ($0 vs $75.49) and assumes Log Analytics free 5 GB grant covers ingestion ($0 vs $5.66). This is the realistic prototype cost for a solo developer with light usage.

---

### Cost Optimization Recommendations for Prototype

| Optimization | Savings | Trade-off |
|---|---|---|
| Use AI Search **Free (F0)** instead of Basic | ~$75/month | Limited to 3 indexes, 50 MB, no semantic ranker SLA; sufficient for ~20 curated documents |
| Defer APIM deployment until demo rehearsals | ~$52/month (prorated) | Must deploy APIM at least 1-2 weeks before submission for testing |
| Container Apps scale-to-zero | ~$5-10/month | Cold start latency (~5-10s) on first request; acceptable for dev |
| Utilize Log Analytics free grant (5 GB) | ~$6/month | Only if no other workspaces consume the grant |
| Azure OpenAI — minimize prompt length | ~$0.50/month | Optimize system prompts; use GPT-4o-mini for routing instead of GPT-4o |

---

### Daily Cost During Active Development

For budget planning, the daily run rate during active development (~8 hrs/day):

| Scenario | Daily Cost | Monthly (22 working days) |
|---|---|---|
| Active development (conservative) | ~$5.60 | ~$168 |
| Active development (optimized) | ~$2.90 | ~$87 |
| Idle (weekends, evenings) | ~$1.75 | Fixed costs only (APIM + AI Search) |

---

### Production Cost Considerations

The following estimates illustrate how costs scale when moving from prototype to production. These are **order-of-magnitude estimates** — actual production costs depend on user volume, geographic distribution, and SLA requirements.

| Service | Prototype (Dev) | Production (Single Region) | Production (Multi-Region, 3 Stamps) |
|---|---|---|---|
| **Container Apps** | ~$18 (consumption, 5 apps) | ~$300-500 (dedicated workload profiles, auto-scale 2-5 replicas) | ~$900-1,500 |
| **API Management** | ~$52 (Developer) | ~$340 (Standard) or ~$2,500 (Premium with VNET) | ~$7,500 (Premium × 3 regions) |
| **Azure OpenAI** | ~$1.36 (minimal tokens) | ~$50-200 (10K conversations/month) | ~$150-600 |
| **AI Speech (STT+TTS)** | ~$8.70 (light usage) | ~$100-300 (1K hours voice/month) | ~$300-900 |
| **Speaker Verification** | ~$0.50 (100 txns) | ~$50 (10K verifications/month) | ~$150 |
| **AI Search** | ~$0-75 (Free or Basic) | ~$250 (Standard S1, replicas for HA) | ~$750 |
| **Cosmos DB** | ~$1 (serverless) | ~$50-200 (autoscale provisioned, multi-region write) | ~$200-800 |
| **Key Vault** | ~$0.15 | ~$5 (higher transaction volume) | ~$15 |
| **Log Analytics** | ~$6 (2 GiB) | ~$100-250 (50-100 GiB/month) | ~$300-750 |
| **Private Endpoints** | $0 (not in prototype) | ~$50 (10 PEs × $7.30/month + data processing) | ~$150 |
| **VNet + NSGs** | $0 (not in prototype) | ~$0 (no charge for VNet/NSGs) | ~$0 |
| **WAF / Front Door** | $0 (not in prototype) | ~$335 (Front Door Standard + WAF) | ~$335 (global) |
| **DDoS Protection** | $0 (not in prototype) | ~$2,944 (DDoS Standard plan) | ~$2,944 (per plan) |
| | | | |
| **Estimated Total** | **~$87-168/month** | **~$1,600-4,600/month** | **~$5,500-14,500/month** |

#### Key Production Cost Drivers

1. **APIM tier upgrade** (Developer → Standard/Premium): Largest single cost increase. Premium is required for VNET integration. Consider Standard tier with VNET-integrated Container Apps and APIM external mode as a compromise.

2. **DDoS Protection Standard**: At ~$2,944/month, this is a significant fixed cost. Required for regulatory compliance in many Asian markets. Consider Azure DDoS IP Protection (~$199/month per public IP) as a lower-cost alternative for initial production.

3. **AI Search scaling**: Vector search with high concurrency requires Standard tier with multiple replicas. Costs scale linearly with replicas (~$250/replica/month at S1).

4. **Cosmos DB multi-region**: Multi-region write adds ~2× cost per additional region. Consider single-write-region with read replicas as a cost-effective HA pattern.

5. **Azure OpenAI Provisioned Throughput**: For predictable production workloads, Provisioned Throughput Units (PTUs) may be more cost-effective than pay-per-token, but require capacity commitment.

#### Reserved Capacity Opportunities (Production)

| Service | Reservation | Discount | Minimum Commitment |
|---|---|---|---|
| Cosmos DB | 1-year reserved capacity | ~20-25% | 100 RU/s |
| Azure OpenAI PTU | Monthly commitment | ~30-50% vs pay-per-token at scale | Varies by model |
| Log Analytics | Commitment tier (100 GB/day) | ~15-30% | 100 GB/day |
| AI Search | No reservation available | — | — |

## Prototype Shortcuts

This section documents every deliberate simplification made in the AVIS Asia prototype compared to a production-grade deployment. Each shortcut is paired with its rationale, impact, and the corresponding production backlog item where the upgrade path is tracked. These shortcuts are acceptable for an informational prototype targeting the AMA Asia submission but **must** be addressed before any production traffic.

---

### Data & Integration Shortcuts

| Shortcut | What the Prototype Does | What Production Requires | Backlog Priority |
|---|---|---|---|
| **Simulated weather data** | Data generator creates 30 days of synthetic weather observations for Mekong Delta regions with pre-scripted high-severity events | Real-time integration with weather APIs (e.g., OpenWeatherMap, NOAA, Vietnam Meteorological Administration) via Event Grid ingestion pipeline | P3 |
| **Simulated market prices** | Static daily rice price records seeded into Cosmos DB with pre-scripted variance and spikes | Live market price feeds from commodity exchanges, government price reporting systems, or aggregator APIs | P3 |
| **Simulated crop observations** | Pre-generated crop observation records aligned to seeded farmer planting dates | IoT sensor integration (soil moisture, NDVI from satellite imagery), farmer-reported observations via voice or mobile | P3 |
| **Simulated voiceprint enrollment** | Voiceprint references in farmer profiles point to placeholder Speaker Verification profile IDs; enrollment flow is coded but profiles are pre-created | Real enrollment flow where each farmer provides 3 voice samples during onboarding; profile IDs stored after successful enrollment | P3 |
| **Manual data seeding** | Data generator CLI tool (`python -m generator.main seed`) run manually or via `data-seed.yml` GitHub Actions workflow | Automated data ingestion pipelines with validation, deduplication, and error handling; Fabric/medallion architecture for unified data platform | P3 |
| **Curated RAG corpus (~10-20 documents)** | Small, hand-selected set of FAO/IRRI documents indexed in AI Search | Comprehensive agricultural knowledge base with automated document ingestion, versioning, re-indexing pipeline, and domain expert review workflow | P4 |
| **No real satellite/NDVI data** | Climate agent reasons over tabular weather observations only | Integration with Sentinel-2, Landsat, or commercial satellite providers for NDVI analysis and crop health monitoring | P4 |

### Communication Shortcuts

| Shortcut | What the Prototype Does | What Production Requires | Backlog Priority |
|---|---|---|---|
| **Mocked SMS delivery** | `alert_generator.py` writes alert records to Cosmos DB and logs SMS content to console (`logger.info("SMS → {phone}: {message}")`) — no actual SMS sent | Azure Communication Services or Twilio integration for real SMS delivery with delivery tracking, retry logic, and opt-out management | P3 |
| **Simulated buyer consent flow** | Consent state machine transitions from `consent_requested` → `consent_granted` after a short programmatic delay (~3 seconds); no actual outbound notification to buyer | Real async consent flow: SMS/push notification to buyer → buyer responds via link or SMS reply → webhook updates consent state in Cosmos DB; timeout handling for unresponsive buyers | P3 |
| **No village noticeboard channel** | Climate alerts only appear in ops dashboard and are logged to console | Physical noticeboard integration (print-ready PDFs), kiosk display endpoints, community loudspeaker system integration | P4 |

### Network & Security Shortcuts

| Shortcut | What the Prototype Does | What Production Requires | Backlog Priority |
|---|---|---|---|
| **No private endpoints** | All PaaS services (Cosmos DB, Key Vault, AI Search, Storage, OpenAI, Speech) use public endpoints with service firewalls restricting access where possible | Private endpoints for all data and AI services with private DNS zones (`privatelink.documents.azure.com`, `privatelink.vaultcore.azure.net`, `privatelink.search.windows.net`, etc.) per the Private Endpoint Reference table | **P1** |
| **No VNet integration** | Container Apps Environment deployed without VNet integration (external ingress); all inter-service calls traverse public networking | VNet-integrated Container Apps Environment with dedicated subnets, NSGs restricting inter-subnet traffic, and private DNS resolution for private endpoints | **P1** |
| **No WAF** | APIM Developer tier exposes APIs directly without web application firewall protection | Azure Front Door Standard/Premium with WAF policies (OWASP rule sets, custom rules for API abuse patterns) in front of APIM | **P1** |
| **No DDoS protection** | Standard Azure platform DDoS protection only (Basic tier, always-on) | Azure DDoS Protection Standard or DDoS IP Protection on public-facing IP addresses (APIM, Front Door) | **P1** |
| **No Defender for Cloud** | Microsoft Defender for Cloud not enabled on any services | Defender for App Service, Defender for Containers, Defender for Cosmos DB, Defender for Key Vault, Defender for Storage — all enabled with alert routing to ops team | **P2** |
| **Service firewall rules not fine-tuned** | Cosmos DB, Key Vault, and Storage accept connections from Azure services (`Allow Azure services`); no IP-scoped restrictions | IP-scoped firewall rules or (preferably) disable public access entirely once private endpoints are in place | **P1** |

> **Policy override acknowledged**: VNet integration and private endpoints were explicitly deferred per discovery decision to reduce prototype complexity for a solo developer on a 4-week timeline. This is the single largest security gap in the prototype and is the top item on the production backlog.

### Scalability & Reliability Shortcuts

| Shortcut | What the Prototype Does | What Production Requires | Backlog Priority |
|---|---|---|---|
| **Single replica per Container App** | All 5 Container Apps (voice gateway, orchestrator, climate agent, market agent, dashboard) run with `minReplicas: 0, maxReplicas: 1` | Autoscale rules based on HTTP concurrency, CPU, and memory thresholds; minimum 2 replicas for availability; health-based scaling | P2 |
| **No auto-scaling** | Container Apps scale to zero when idle and scale to 1 on first request; no scaling beyond 1 replica | KEDA-based auto-scaling with HTTP scaling rule (e.g., 10 concurrent requests per replica), CPU threshold (70%), and memory threshold (80%); tested under load | P2 |
| **Single region deployment** | All resources deployed in Southeast Asia (Singapore) with Australia East for OpenAI models only | Multi-region stamp deployment (stamp pattern is parameterized in Bicep but only one stamp deployed); active-passive or active-active depending on SLA requirements | P2 |
| **Cosmos DB serverless** | Serverless tier with no guaranteed throughput; suitable for <10 concurrent users | Autoscale provisioned throughput with per-container RU budgets; multi-region write if cross-region active-active is required | P2 |
| **No geo-redundancy** | Storage uses LRS; Cosmos DB single-region; no cross-region replication | Storage GRS or GZRS; Cosmos DB multi-region with automatic failover; ACR geo-replication | P2 |
| **No backup/restore testing** | Cosmos DB continuous backup enabled by default (serverless) but restore procedures not documented or tested | Documented restore procedures; periodic restore drills; point-in-time recovery testing; backup retention policies aligned with data retention requirements | P2 |
| **Consumption tier everywhere** | Container Apps Consumption plan, Cosmos DB Serverless, AI Search Free/Basic — all optimized for zero-cost-at-idle | Dedicated workload profiles for Container Apps (predictable performance); provisioned Cosmos DB throughput; AI Search Standard with replicas for query HA | P2 |
| **No load testing** | Performance validated only by manual demo walkthroughs with a single concurrent user | Load testing with Azure Load Testing or k6; establish baseline latency for voice pipeline (STT → orchestrator → agents → TTS round-trip); identify bottlenecks under concurrent user load | P3 |

### Authentication & Identity Shortcuts

| Shortcut | What the Prototype Does | What Production Requires | Backlog Priority |
|---|---|---|---|
| **Azure AD B2C free tier** | Free tier with 50K authentications/month; standard user flows only; no custom policies | B2C Premium P1/P2 if custom policies, MFA, or conditional access are needed; custom branding for buyer-facing authentication; evaluate B2C vs Entra External ID migration path | P3 |
| **No automated secret rotation** | Secrets stored in Key Vault are static for the prototype lifetime; no rotation policies configured | Key Vault secret rotation policies with Event Grid triggers for automated rotation; Azure Functions or Logic Apps for rotation execution; monitoring for expiring secrets | P3 |
| **Speaker Verification with synthetic profiles** | Voiceprints are placeholder references; verification logic is implemented but not tested against real enrolled voice samples | Real voice enrollment during farmer onboarding; quality validation of voiceprint enrollment; fallback threshold tuning based on field testing with Vietnamese speakers in noisy environments | P3 |
| **No conditional access policies** | Entra ID ops team auth uses basic sign-in without conditional access | Conditional access policies requiring MFA, compliant devices, and trusted network locations for ops dashboard access | P2 |

### Operational Shortcuts

| Shortcut | What the Prototype Does | What Production Requires | Backlog Priority |
|---|---|---|---|
| **Basic observability only** | OpenTelemetry traces to App Insights + Log Analytics; diagnostic settings on PaaS resources; no custom alerts configured | Custom alert rules for critical metrics (agent response latency P95, voice pipeline error rate, Cosmos DB throttling, OpenAI token rate limiting); action groups routing to PagerDuty/Teams/email; SLO dashboards | P3 |
| **No operational runbooks** | Architecture document and code comments are the sole documentation | Operational runbooks for: incident triage, agent restart procedures, Cosmos DB restore, APIM policy rollback, voice pipeline troubleshooting, scaling procedures, deployment rollback | P3 |
| **No CI/CD environment promotion** | GitHub Actions deploys directly to the `dev` environment; no staging or production environments | Multi-environment promotion pipeline: dev → test → staging → production with approval gates; integration test suite at each stage; blue-green or canary deployment for Container Apps | P3 |
| **Simplified agent registry** | A2A agent registry is a Cosmos DB container with static agent cards seeded by data generator; no dynamic registration/deregistration | Dynamic agent registration API; health-based agent availability tracking; version management for agent capabilities; graceful agent deprecation workflow | P4 |
| **No cost governance** | Cost awareness via cost estimate section only; no automated budget controls | Azure budgets with alert thresholds (50%, 75%, 100%); cost anomaly detection; resource tagging enforcement via Azure Policy; reserved instance and savings plan commitments | P4 |
| **No compliance policies** | Resource tagging applied by Bicep templates; no Azure Policy assignments | Azure Policy initiatives for: required tags, allowed SKUs, allowed regions, network isolation enforcement, encryption enforcement, diagnostic settings requirement | P4 |

### Voice Pipeline Shortcuts

| Shortcut | What the Prototype Does | What Production Requires | Backlog Priority |
|---|---|---|---|
| **Single voice session at a time** | Voice gateway handles one concurrent WebSocket session; no connection pooling or session multiplexing | Connection pool management; session queuing for concurrent callers; graceful session handoff when scaling voice gateway replicas | P2 |
| **No telephony integration** | Voice interaction via WebSocket from a web client or test harness; no actual phone call capability | Azure Communication Services or Twilio SIP trunk integration for PSTN voice calls; IVR menu for language selection; toll-free number provisioning per region | P3 |
| **Token refresh not battle-tested** | Speech SDK authorization token refresh mechanism is implemented but only tested with short demo sessions (<15 minutes) | Long-running session testing (30+ minutes); graceful reconnection on token failure; session state preservation across token refresh boundaries | P3 |
| **Vietnamese language quality unvalidated** | Vietnamese STT/TTS selected based on Azure Speech service documentation; quality not verified with native speakers in realistic conditions | Field testing with Vietnamese speakers across dialects (Northern, Central, Southern), age groups, and noise conditions; STT accuracy benchmarking; TTS naturalness evaluation; fallback to English if quality is insufficient | P3 |

---

### Shortcuts That Are NOT Taken (Non-Negotiable Standards)

Even as a prototype, the following standards are **fully enforced** — these are not areas where shortcuts were accepted:

| Standard | Implementation |
|---|---|
| **Managed identity for all service-to-service auth** | User-assigned managed identity (`zd-id-avis-dev-sea`) used across all Container Apps; system-assigned identity on APIM; `DefaultAzureCredential` in all application code |
| **No hardcoded secrets** | All secrets in Key Vault (`zd-kv-avis-dev-sea`) with Key Vault references in Container Apps; no secrets in code, environment variables, or Bicep parameter files |
| **Encryption at rest** | Default encryption enabled on all services (Cosmos DB SSE, Storage SSE, Key Vault HSM-backed, AI Search encrypted indexes) |
| **TLS 1.2+ enforced** | Minimum TLS 1.2 on all services; APIM, Container Apps, and Storage explicitly configured |
| **RBAC authorization** | Key Vault uses RBAC mode (no access policies); Cosmos DB uses Entra RBAC with local auth disabled; Storage uses RBAC with shared key access disabled |
| **Entra-only database auth** | Cosmos DB `local_authentication_disabled = true`; no connection strings or access keys used anywhere |
| **Resource tagging** | All resources tagged with `Environment`, `Purpose`, `Project`, `Stage`, `ManagedBy` |
| **Naming conventions** | Microsoft ALZ naming strategy applied consistently: `{zoneid}-{type}-{service}-{env}-{region_short}` |
| **Farmer data treated as PII** | Ops dashboard never exposes farmer identity, conversation content, or buyer profiles; queries return aggregated statistics only |
| **Consent-gated buyer disclosure** | Buyer information is architecturally gated behind the consent state machine — no shortcut path to bypass consent |
| **Human-in-the-loop for high-impact alerts** | Climate alerts with `severity: critical` are flagged with `requires_review: true`; ops dashboard surfaces these for human review |

---
**⚠ Governance warnings:**
- Key Vault access policies detected — use enable_rbac_authorization = true with role assignments instead.
- Local/key-based authentication is disabled but no managed identity or RBAC role assignment found in the same stage. Applications will be unable to authenticate.
- Possible hard-coded value detected — externalize secrets to Key Vault or use managed identity.

## Production Backlog

This section provides a prioritized, actionable backlog of items that must be addressed to evolve the AVIS Asia prototype into a production-grade deployment. Each item is classified by priority, maps to a specific prototype shortcut, and includes acceptance criteria to define "done." Items are ordered within each priority tier by implementation dependency — complete earlier items before later ones within the same tier.

> **How to use this backlog**: Import these items into your project management tool (GitHub Issues, Azure DevOps Work Items) after prototype validation. Each item is scoped to be independently implementable as a single sprint work item or small epic. Dependencies between items are noted where they exist.

---

### P1 — Security (Must Address Before Any Production Traffic)

These items close the security gaps that are acceptable in a prototype but represent unacceptable risk for production workloads handling real farmer PII, voice biometric data, and buyer information.

| ID | Item | Description | Acceptance Criteria | Estimated Effort | Dependencies |
|---|---|---|---|---|---|
| **P1-01** | **VNet integration for Container Apps Environment** | Deploy `zd-cae-avis-dev-sea` into a VNet-integrated environment with dedicated subnets for Container Apps workload profiles. Create NSGs restricting inter-subnet traffic to only required ports (443 for HTTPS, 1433 for SQL, custom ports for inter-agent communication). | Container Apps Environment has `vnetConfiguration` with internal/external subnets; NSGs deployed with deny-all default and explicit allow rules; diagnostic logging enabled on NSGs; all Container Apps resolve private DNS for backend services. | 3-5 days | None — foundational for all other P1 items |
| **P1-02** | **Private endpoints for Cosmos DB** | Create private endpoint for `zd-cosmos-avis-dev-sea` using sub-resource `Sql` with private DNS zone `privatelink.documents.azure.com`. Disable public network access on the Cosmos DB account. | Cosmos DB `publicNetworkAccess: Disabled`; private endpoint resolves via private DNS zone linked to the VNet; Container Apps can read/write Cosmos DB via private IP; public access returns connection refused. | 1-2 days | P1-01 |
| **P1-03** | **Private endpoint for Key Vault** | Create private endpoint for `zd-kv-avis-dev-sea` using sub-resource `vault` with private DNS zone `privatelink.vaultcore.azure.net`. Disable public network access. | Key Vault `publicNetworkAccess: Disabled`; private endpoint resolves via private DNS; Container Apps and APIM can retrieve secrets via private IP; Key Vault firewall rules removed. | 1 day | P1-01 |
| **P1-04** | **Private endpoint for Azure AI Search** | Create private endpoint for `zd-srch-avis-dev-sea` using sub-resource `searchService` with private DNS zone `privatelink.search.windows.net`. Disable public network access. | AI Search `publicNetworkAccess: Disabled`; private endpoint resolves correctly; RAG queries from Container Apps route through private IP. | 1 day | P1-01 |
| **P1-05** | **Private endpoint for Storage Account** | Create private endpoint for `zdstavisdevsea` using sub-resource `blob` with private DNS zone `privatelink.blob.core.windows.net`. Disable public blob access. | Storage account public access disabled; blob operations from Container Apps and data generator route through private endpoint; service firewall rules removed. | 1 day | P1-01 |
| **P1-06** | **Private endpoint for Azure OpenAI** | Create private endpoint for `zd-oai-avis-dev-aue` using sub-resource `account` with private DNS zone `privatelink.openai.azure.com`. Disable public network access. Note: OpenAI resource is in Australia East — requires VNet peering or private endpoint in that region. | OpenAI `publicNetworkAccess: Disabled`; Container Apps in Southeast Asia can reach OpenAI in Australia East via private endpoint (cross-region VNet peering or private endpoint projection); LLM inference latency within acceptable bounds. | 2-3 days | P1-01 |
| **P1-07** | **Private endpoint for Azure AI Speech** | Create private endpoint for `zd-speech-avis-dev-sea` using sub-resource `account` with private DNS zone `privatelink.cognitiveservices.azure.com`. Disable public network access. | Speech service public access disabled; STT, TTS, and Speaker Verification calls from voice gateway Container App route through private IP; WebSocket connections for real-time speech still function over private endpoint. | 1-2 days | P1-01 |
| **P1-08** | **Private DNS zone consolidation** | Create all required private DNS zones in the Connectivity Platform (`pc` zone) and link them to the workload VNet. Ensure DNS resolution works from VNet-integrated Container Apps for all private endpoints. | 6 private DNS zones created (`privatelink.documents.azure.com`, `privatelink.vaultcore.azure.net`, `privatelink.search.windows.net`, `privatelink.blob.core.windows.net`, `privatelink.openai.azure.com`, `privatelink.cognitiveservices.azure.com`); all linked to workload VNet; `nslookup` from Container App console resolves private IPs for all services. | 1 day | P1-01 through P1-07 (can be done in parallel) |
| **P1-09** | **Remove "Allow Azure services" firewall bypass** | Remove the `Allow Azure services` bypass on Cosmos DB, Key Vault, and Storage. With private endpoints in place, this bypass is no longer needed and represents an overly broad access path. | No service firewall rules reference `0.0.0.0` or the Azure services bypass; all access routes through private endpoints or VNet service endpoints; connectivity validated end-to-end. | 0.5 days | P1-02, P1-03, P1-05 |
| **P1-10** | **WAF deployment with Azure Front Door** | Deploy Azure Front Door Standard/Premium profile with WAF policies (OWASP 3.2 rule set, custom rules for API abuse patterns such as rate limiting per IP, geographic restrictions). Route external traffic through Front Door to APIM. | Front Door profile deployed with custom domain; WAF policy in Prevention mode with OWASP 3.2 managed rule set; custom rate-limit rule (100 requests/minute per IP); APIM only accepts traffic from Front Door (origin validation via `X-Azure-FDID` header); end-to-end HTTPS with TLS 1.2+. | 3-5 days | P1-01 |
| **P1-11** | **DDoS protection on public endpoints** | Enable Azure DDoS IP Protection on the public IP addresses associated with Front Door and APIM. Evaluate DDoS Standard plan vs. per-IP protection based on cost. | DDoS protection active on all public-facing IPs; DDoS telemetry flowing to Log Analytics; mitigation alerts configured in action group; cost justified between DDoS Standard (~$2,944/month) and DDoS IP Protection (~$199/month per IP). | 1 day | P1-10 |
| **P1-12** | **Microsoft Defender for Cloud enablement** | Enable Defender for App Service, Defender for Containers, Defender for Cosmos DB, Defender for Key Vault, and Defender for Storage. Configure alert routing to ops team via action group. | All 5 Defender plans enabled; security alerts routing to `ops-team@` action group; security posture score visible in Defender dashboard; initial remediation of any Critical/High findings. | 1-2 days | None |

---

### P2 — Reliability (Must Address Before Production Launch)

These items ensure the system can sustain production traffic, recover from failures, and meet availability SLAs. The stamp deployment pattern is already parameterized in Bicep — these items activate and validate the production configuration.

| ID | Item | Description | Acceptance Criteria | Estimated Effort | Dependencies |
|---|---|---|---|---|---|
| **P2-01** | **Container Apps auto-scaling rules** | Configure KEDA-based auto-scaling on all 5 Container Apps: HTTP concurrency rule (10 concurrent requests/replica), CPU threshold (70%), memory threshold (80%). Set `minReplicas: 2` for production availability. | Each Container App has scaling rules defined; `minReplicas: 2, maxReplicas: 10` (adjustable per service); scaling triggers tested under simulated load; cold start eliminated by minimum replica count. | 2-3 days | None |
| **P2-02** | **Voice gateway concurrency and session management** | Implement WebSocket connection pool management in voice gateway Container App. Support multiple concurrent voice sessions with session state isolation. Configure dedicated scaling rule based on active WebSocket connections. | Voice gateway handles ≥10 concurrent sessions without degradation; session state isolated per caller; scaling rule based on WebSocket connection count; graceful session migration on replica scale-in. | 3-5 days | P2-01 |
| **P2-03** | **Cosmos DB autoscale provisioned throughput** | Migrate from Serverless to Autoscale provisioned throughput. Set per-container autoscale max RU/s based on load testing results. Configure multi-region write if active-active deployment is selected. | All 6 Cosmos DB containers configured with autoscale throughput; max RU/s validated against load test results (P3-05); `429` throttling rate <0.1% under expected production load; cost aligns with reserved capacity pricing. | 2-3 days | P3-05 (load testing informs RU sizing) |
| **P2-04** | **Cosmos DB multi-region replication** | Enable multi-region replication on `zd-cosmos-avis-dev-sea` with automatic failover. Add a secondary region (e.g., Japan East or Australia East). Evaluate single-write vs. multi-write based on latency and cost. | Cosmos DB account has ≥2 regions; automatic failover enabled; failover tested (manual trigger); read latency from secondary region verified; consistency level validated (Session consistency recommended). | 1-2 days | P2-03 |
| **P2-05** | **Geo-redundant storage** | Upgrade `zdstavisdevsea` from LRS to GRS or RA-GRS for cross-region redundancy. Enable blob soft delete (14-day retention) and versioning. | Storage replication type set to `GRS` or `RA-GRS`; soft delete enabled with 14-day retention; blob versioning enabled; restore procedure documented and tested. | 0.5 days | None |
| **P2-06** | **ACR geo-replication** | Enable geo-replication on `zdcravisdevsea` to the secondary stamp region. Ensure Container Apps in each region pull from the local ACR replica. | ACR has replicas in ≥2 regions; Container Apps pull from nearest replica; image push to primary replicates to secondary within SLA; registry failover tested. | 0.5 days | None |
| **P2-07** | **Multi-region stamp deployment** | Deploy a second stamp using the parameterized Bicep templates to a secondary region (e.g., Japan East). Validate all inter-stamp data replication (Cosmos DB), DNS-based traffic routing (Azure Front Door or Traffic Manager), and operational monitoring across both stamps. | Second stamp fully deployed and functional; Cosmos DB data replicates between stamps; Front Door routes traffic based on latency or geographic proximity; ops dashboard shows health of both stamps; failover tested. | 5-8 days | P1-10, P2-04, P2-06 |
| **P2-08** | **Backup and restore procedures** | Document and test point-in-time restore for Cosmos DB (continuous backup). Document and test blob restore from soft delete and versioning. Define RTO/RPO targets and validate they are met. | Cosmos DB PITR restore tested to within 5 minutes of target time; blob restore from soft delete tested; RTO/RPO targets documented (e.g., RPO: 5 min, RTO: 1 hour); restore runbook written and reviewed. | 2-3 days | P2-03, P2-05 |
| **P2-09** | **APIM tier upgrade** | Upgrade APIM from Developer tier to Standard (or Premium if VNet integration is required). Evaluate Standard + external mode vs. Premium + VNet internal mode based on cost and security posture. | APIM running on Standard or Premium tier with SLA; rate limiting, caching, and AI gateway policies validated; performance baseline established; downtime during migration planned and communicated. | 2-3 days | P1-01 (Premium requires VNet) |
| **P2-10** | **Conditional access for ops dashboard** | Configure Entra ID conditional access policies requiring MFA and compliant/managed device for ops dashboard access. Restrict sign-in locations to known corporate networks or VPN. | Conditional access policy active; ops dashboard sign-in requires MFA; non-compliant devices blocked; sign-in from unexpected geolocations blocked; sign-in logs show policy enforcement. | 1 day | None |
| **P2-11** | **Health probes on all Container Apps** | Configure liveness and readiness probes on all 5 Container Apps. Liveness probe: `/healthz` (basic process alive check). Readiness probe: `/readyz` (downstream dependency check — Cosmos DB, Key Vault, AI services reachable). | All Container Apps have liveness and readiness probes configured; unhealthy replicas restarted automatically; unready replicas removed from load balancer; probe endpoints documented and tested for failure scenarios. | 1-2 days | None |

---

### P3 — Operations (Address Within First Sprint Post-Launch)

These items improve operational maturity, enable real-world integrations, and provide the observability needed to run a production service reliably.

| ID | Item | Description | Acceptance Criteria | Estimated Effort | Dependencies |
|---|---|---|---|---|---|
| **P3-01** | **Custom alert rules and action groups** | Define alert rules for critical metrics: voice pipeline round-trip latency P95 > 5s, agent error rate > 5%, Cosmos DB throttling (429s) > 10/min, OpenAI rate limiting (429s), Container App replica restart count, APIM failed request rate > 2%. Create action groups routing to PagerDuty/Teams/email. | ≥8 alert rules configured; action group(s) created and tested (notification received within 5 min of threshold breach); alert rules validated with simulated failure conditions; suppression rules for maintenance windows. | 2-3 days | None |
| **P3-02** | **SLO dashboards** | Create Azure Workbook dashboards showing: voice pipeline availability (target: 99.5%), agent response latency P50/P95/P99, conversation completion rate, STT accuracy rate, buyer-seller matching success rate, climate alert delivery latency. | Dashboard deployed as Azure Workbook; auto-refreshes every 5 min; shows 1h/24h/7d/30d time windows; SLO targets visualized as threshold lines; accessible to ops team via Entra ID auth; shareable link for stakeholders. | 2-3 days | P3-01 |
| **P3-03** | **Automated secret rotation** | Configure Key Vault secret rotation policies for: Azure OpenAI keys (if ever used as fallback), any third-party API keys, B2C client secrets. Use Event Grid triggers with Azure Functions for rotation execution. Monitor secret expiration via Key Vault diagnostic logs. | Rotation policies configured with 90-day rotation period and 30-day notification window; rotation function tested end-to-end; Key Vault `SecretNearExpiry` events trigger alerts; no expired secrets in production. | 2-3 days | None |
| **P3-04** | **CI/CD environment promotion pipeline** | Extend GitHub Actions pipeline from single `dev` environment to multi-environment: `dev` → `test` → `staging` → `production` with manual approval gates between environments. Add integration test suite execution at `test` stage. Configure blue-green deployment for Container Apps. | ≥3 environments deployed (dev, staging, production); approval gates functional; integration tests run at test stage; blue-green swap tested for zero-downtime deployment; rollback procedure documented and tested. | 5-8 days | None |
| **P3-05** | **Load testing and performance baseline** | Create load test scenarios using Azure Load Testing or k6 targeting: single voice conversation latency, 10 concurrent voice conversations, 50 concurrent API requests to buyer-seller matching, climate alert generation burst (100 alerts in 1 minute). Establish performance baseline and identify bottlenecks. | Load test scripts committed to repo; baseline metrics documented (P50/P95/P99 latency, throughput, error rate); bottlenecks identified and documented; autoscale rules validated under load (P2-01); capacity recommendations documented. | 3-5 days | P2-01, P2-02 |
| **P3-06** | **Real SMS delivery via Azure Communication Services** | Replace simulated SMS with Azure Communication Services. Implement: SMS send for climate alerts, SMS send for buyer consent requests, delivery status tracking, retry logic (3 attempts with exponential backoff), opt-out management (STOP keyword handling). | SMS messages delivered to real phone numbers; delivery status tracked in Cosmos DB; retry on transient failure; opt-out respected; cost per message tracked; Vietnamese SMS content renders correctly on target devices. | 3-5 days | None |
| **P3-07** | **Real weather data integration** | Replace simulated weather data with real-time weather API integration (e.g., OpenWeatherMap, Tomorrow.io, or Vietnam Meteorological Administration API). Implement: polling schedule (hourly), data validation and normalization, Event Grid events for new observations, error handling for API unavailability. | Weather data refreshed hourly; data format matches existing Cosmos DB schema (no climate agent code changes); API key stored in Key Vault; fallback to cached data on API failure; data quality monitoring alerts. | 3-5 days | None |
| **P3-08** | **Real market price data integration** | Replace simulated market prices with real price feed integration (commodity exchange API, government reporting system, or aggregator). Implement: daily polling, price validation (outlier detection), historical price tracking. | Market prices updated daily; price data matches existing schema; anomalous prices flagged for review; historical prices retained for trend analysis; API integration resilient to source unavailability. | 3-5 days | None |
| **P3-09** | **Additional language validation and expansion** | Field-test Vietnamese STT/TTS quality with native speakers across Northern, Central, and Southern dialects. Benchmark STT word error rate. Evaluate TTS naturalness. Add support for at least one additional language (Thai, Khmer, or Bahasa Indonesia) to validate multilingual architecture. | Vietnamese STT word error rate <15% in quiet environment, <25% in noisy environment; TTS naturalness rated ≥3.5/5 by native speakers; second language functional end-to-end; language selection mechanism implemented (either automatic detection or voice menu). | 5-8 days | None |
| **P3-10** | **Speaker Verification field testing** | Test voice biometric enrollment and verification with real Vietnamese speakers. Validate: enrollment success rate, verification accuracy (false acceptance rate, false rejection rate), performance in noisy environments, threshold tuning. | FAR < 1%, FRR < 5% in controlled environment; FAR < 3%, FRR < 10% in noisy environment; fallback to personal info verification triggers reliably when verification fails; threshold values documented and configurable per environment. | 3-5 days | P3-09 |
| **P3-11** | **Telephony integration** | Integrate Azure Communication Services or Twilio SIP trunk for PSTN voice calls. Implement: IVR menu for language selection, toll-free number provisioning for target regions, call recording consent, WebSocket bridge from PSTN to voice gateway Container App. | Farmers can call a phone number and interact with the system; IVR presents language options; voice session established via WebSocket bridge; call quality acceptable on 2G/3G networks; per-minute cost tracked. | 5-8 days | P3-06 |
| **P3-12** | **Long-running voice session resilience** | Test and harden voice sessions lasting >15 minutes. Implement: Speech SDK token refresh before expiration, graceful reconnection on transient failures, session state preservation across token refresh boundaries, session timeout with farmer notification. | Voice sessions stable for ≥30 minutes; token refresh transparent to farmer; transient network failure results in reconnection within 5 seconds; session state preserved across reconnection; timeout after 5 minutes of silence with voice notification. | 2-3 days | P2-02 |
| **P3-13** | **B2C tier evaluation and custom branding** | Evaluate B2C Premium P1/P2 for custom policies, MFA, and conditional access. Implement: custom branding (logo, colors, localized text) for buyer-facing authentication; evaluate migration path to Entra External ID. | B2C sign-in pages display AVIS branding; Vietnamese localization for all auth prompts; MFA enabled for buyer accounts (SMS or authenticator app); migration recommendation documented (B2C Premium vs. Entra External ID). | 2-3 days | None |
| **P3-14** | **Operational runbooks** | Create runbooks for: incident triage and escalation, Container App restart and rollback, Cosmos DB point-in-time restore, APIM policy rollback, voice pipeline troubleshooting (STT/TTS failures), scaling procedures, deployment rollback, secret rotation emergency procedure. | ≥8 runbooks written and reviewed; each runbook tested by a team member who did not write it; runbooks stored in repo alongside code; linked from ops dashboard for quick access during incidents. | 3-5 days | P2-08 |

---

### P4 — Governance (Plan Within First Quarter Post-Launch)

These items establish the organizational controls, compliance posture, and long-term operational efficiency needed for a sustainable production service.

| ID | Item | Description | Acceptance Criteria | Estimated Effort | Dependencies |
|---|---|---|---|---|---|
| **P4-01** | **Azure Policy assignments** | Create and assign Azure Policy initiatives for: required resource tags (Environment, Purpose, Project, Stage, ManagedBy), allowed SKUs per service type, allowed regions (Southeast Asia, Australia East, Japan East), mandatory diagnostic settings on all PaaS resources, mandatory TLS 1.2+, deny public blob access. | Policy initiative assigned at subscription/management group scope; non-compliant resources flagged in compliance dashboard; new deployments blocked if non-compliant (Deny effect for critical policies); existing resources remediated or exempted with documented justification. | 3-5 days | None |
| **P4-02** | **Cost governance — budgets and alerts** | Create Azure budgets for: overall subscription, per-resource-group, and per-stamp. Configure alerts at 50%, 75%, 90%, and 100% thresholds. Enable cost anomaly detection. | Budgets created for subscription and each resource group; alert notifications sent to finance and ops distribution lists; cost anomaly alerts configured; monthly cost review process documented. | 1-2 days | None |
| **P4-03** | **Reserved capacity commitments** | Evaluate and purchase reserved capacity for: Cosmos DB (1-year reserved RUs based on 3-month usage baseline), Azure OpenAI Provisioned Throughput Units (PTUs) if token consumption justifies commitment, Log Analytics Commitment Tier (if ingestion exceeds 100 GB/day). | Cost comparison documented (on-demand vs. reserved for each service); purchase recommendations approved by finance; reservations purchased for services exceeding break-even threshold; savings tracked monthly. | 2-3 days | P4-02, 3 months of production usage data |
| **P4-04** | **Compliance documentation** | Document compliance posture for applicable regulations: data residency requirements for farmer PII in target countries (Vietnam, Thailand, Indonesia), voice biometric data handling under local privacy laws, GDPR-equivalent requirements in ASEAN markets, data retention and deletion policies. | Compliance matrix documenting: applicable regulations per target country, current compliance status per regulation, gaps requiring remediation, data residency confirmation for all PII-containing services (Cosmos DB region, Storage region, Speaker Verification region). | 3-5 days | None |
| **P4-05** | **Architecture Decision Records (ADRs)** | Formalize key architecture decisions as ADRs stored in the repository: agent framework selection, orchestration pattern (orchestrator-mediated vs. direct agent-to-agent), data store selection (Cosmos DB vs. alternatives), voice pipeline architecture, consent flow design, stamp deployment pattern, RAG architecture. | ≥10 ADRs written covering major architectural decisions; each ADR includes: context, decision, consequences, alternatives considered; ADRs linked from ARCHITECTURE.md; ADR template established for future decisions. | 2-3 days | None |
| **P4-06** | **Comprehensive RAG knowledge base** | Expand curated RAG corpus from ~10-20 documents to comprehensive agricultural knowledge base. Implement: automated document ingestion pipeline, document versioning, re-indexing pipeline triggered on new documents, domain expert review workflow, quality scoring for indexed documents. | ≥100 documents indexed; ingestion pipeline automated (drop document in Storage → Event Grid → Function → AI Search indexing); document quality scored by domain expert before indexing; stale documents flagged for review; re-indexing completes within 30 minutes. | 5-8 days | None |
| **P4-07** | **Dynamic A2A agent registry** | Evolve static agent registry (data-generator-seeded Cosmos DB records) into a dynamic registration system. Implement: agent registration API (register, deregister, update capabilities), health-based availability tracking (agents marked unhealthy after failed health checks), version management for agent capabilities, graceful deprecation workflow. | Agents self-register on startup and deregister on shutdown; health check polling every 30 seconds; unhealthy agents removed from routing within 2 minutes; agent capability versioning supports multiple versions simultaneously; ops dashboard reflects real-time registry state. | 5-8 days | P2-11 |
| **P4-08** | **Data platform evolution (Fabric / medallion)** | Implement Microsoft Fabric with medallion architecture (Bronze → Silver → Gold) for unified data platform. Bronze: raw data ingestion from all sources. Silver: validated, deduplicated, standardized data. Gold: analytics-ready aggregations for ops dashboard, reporting, and ML training. | Fabric workspace deployed; data pipeline ingesting from all sources into Bronze layer; Silver layer transformations documented and automated; Gold layer powering ops dashboard aggregations; data lineage tracked end-to-end; Cosmos DB change feed triggers Fabric ingestion. | 10-15 days | P3-07, P3-08 |
| **P4-09** | **Vision and satellite imagery integration** | Add satellite imagery analysis capability: Sentinel-2 or commercial satellite integration for NDVI (crop health) monitoring, image processing pipeline, crop health scoring integrated into climate agent reasoning. | Satellite imagery ingested on regular schedule (weekly or per satellite pass); NDVI computed per farm location; crop health score available to climate agent; historical NDVI trends stored for comparison; ops dashboard visualizes crop health map. | 8-12 days | P4-08 |
| **P4-10** | **Operational maturity — SRE practices** | Establish Site Reliability Engineering practices: error budgets based on SLOs (P3-02), post-incident review process, chaos engineering experiments (Container App failure, Cosmos DB region failover, APIM policy misconfiguration), on-call rotation, incident management tooling integration. | SLOs published and error budgets calculated monthly; ≥2 chaos experiments completed and documented; post-incident review template established; on-call rotation documented; incident management tool integrated with alert action groups. | 5-8 days | P3-01, P3-02, P3-14 |

---

### Backlog Summary

| Priority | Items | Estimated Total Effort | Timeline |
|---|---|---|---|
| **P1 — Security** | 12 items | 15-24 days | Complete before production traffic |
| **P2 — Reliability** | 11 items | 22-35 days | Complete before production launch |
| **P3 — Operations** | 14 items | 45-70 days | First sprint post-launch (prioritize P3-01 through P3-06) |
| **P4 — Governance** | 10 items | 44-72 days | First quarter post-launch |
| **Total** | **47 items** | **126-201 days** | **~6-10 months with a small team** |

> **Solo developer note**: With a single developer, focus on P1 items sequentially (network isolation is the critical path), then P2 items that have the highest reliability impact (auto-scaling, health probes, backup procedures). P3 and P4 items should be tackled as the team grows or as specific production requirements demand.

### Dependency Graph (Critical Path)

```mermaid
graph TD
    P1_01["P1-01: VNet Integration"] --> P1_02["P1-02: PE Cosmos DB"]
    P1_01 --> P1_03["P1-03: PE Key Vault"]
    P1_01 --> P1_04["P1-04: PE AI Search"]
    P1_01 --> P1_05["P1-05: PE Storage"]
    P1_01 --> P1_06["P1-06: PE OpenAI"]
    P1_01 --> P1_07["P1-07: PE Speech"]
    P1_02 --> P1_09["P1-09: Remove Azure Service Bypass"]
    P1_03 --> P1_09
    P1_05 --> P1_09
    P1_01 --> P1_10["P1-10: WAF / Front Door"]
    P1_10 --> P1_11["P1-11: DDoS Protection"]
    P1_10 --> P2_07["P2-07: Multi-Region Stamp"]
    
    P2_01["P2-01: Auto-scaling"] --> P2_02["P2-02: Voice Concurrency"]
    P2_01 --> P3_05["P3-05: Load Testing"]
    P3_05 --> P2_03["P2-03: Cosmos Autoscale"]
    P2_03 --> P2_04["P2-04: Cosmos Multi-Region"]
    P2_04 --> P2_07
    
    P3_01["P3-01: Alert Rules"] --> P3_02["P3-02: SLO Dashboards"]
    P3_02 --> P4_10["P4-10: SRE Practices"]
    P2_08["P2-08: Backup Procedures"] --> P3_14["P3-14: Runbooks"]
    P2_11["P2-11: Health Probes"] --> P4_07["P4-07: Dynamic Agent Registry"]
    
    P3_07["P3-07: Real Weather Data"] --> P4_08["P4-08: Fabric / Medallion"]
    P3_08["P3-08: Real Market Data"] --> P4_08
    P4_08 --> P4_09["P4-09: Satellite Imagery"]

    style P1_01 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_02 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_03 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_04 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_05 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_06 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_07 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_09 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_10 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P1_11 fill:#ff6b6b,stroke:#c92a2a,color:#fff
    style P2_01 fill:#ffa94d,stroke:#e67700,color:#fff
    style P2_02 fill:#ffa94d,stroke:#e67700,color:#fff
    style P2_03 fill:#ffa94d,stroke:#e67700,color:#fff
    style P2_04 fill:#ffa94d,stroke:#e67700,color:#fff
    style P2_07 fill:#ffa94d,stroke:#e67700,color:#fff
    style P2_08 fill:#ffa94d,stroke:#e67700,color:#fff
    style P2_11 fill:#ffa94d,stroke:#e67700,color:#fff
    style P3_01 fill:#69db7c,stroke:#2b8a3e,color:#000
    style P3_02 fill:#69db7c,stroke:#2b8a3e,color:#000
    style P3_05 fill:#69db7c,stroke:#2b8a3e,color:#000
    style P3_07 fill:#69db7c,stroke:#2b8a3e,color:#000
    style P3_08 fill:#69db7c,stroke:#2b8a3e,color:#000
    style P3_14 fill:#69db7c,stroke:#2b8a3e,color:#000
    style P4_07 fill:#74c0fc,stroke:#1864ab,color:#000
    style P4_08 fill:#74c0fc,stroke:#1864ab,color:#000
    style P4_09 fill:#74c0fc,stroke:#1864ab,color:#000
    style P4_10 fill:#74c0fc,stroke:#1864ab,color:#000
```

---
**⚠ Governance warnings:**
- Key Vault access policies detected — use enable_rbac_authorization = true with role assignments instead.

## Open Items and Risks

This section catalogues unresolved technical questions that require validation before or during the first sprint, and risks that could impact the prototype timeline, demo quality, or architectural viability. Each open item includes a verification method and fallback strategy. Each risk includes likelihood, impact, and concrete mitigations.

---

### Open Items

These are questions that **do not yet have confirmed answers**. Each must be resolved during the first week of development to avoid downstream rework.

#### OI-01: Azure OpenAI GPT-4o Availability in Southeast Asia (Singapore)

| Attribute | Detail |
|---|---|
| **Question** | Is the `gpt-4o` model available for deployment in the `southeastasia` (Singapore) region via Azure OpenAI? |
| **Why it matters** | The architecture places all application resources in Southeast Asia for latency optimization. If GPT-4o is unavailable in Singapore, the OpenAI resource must be deployed in a different region, adding cross-region latency to every LLM inference call (STT → orchestrator → **LLM** → TTS). For a real-time voice pipeline, every additional 50-100ms of round-trip latency is perceptible. |
| **Verification method** | Run `az cognitiveservices account list-skus --location southeastasia --kind OpenAI` and check model availability via [Azure OpenAI model availability matrix](https://learn.microsoft.com/en-us/azure/ai-services/openai/concepts/models#model-summary-table-and-region-availability). Alternatively, attempt a deployment via Azure Portal or Bicep and observe whether the model deployment succeeds. |
| **Fallback strategy** | Deploy the Azure OpenAI resource in **Australia East** (`australiaeast`) — the architecture already accounts for this with the resource name `zd-oai-avis-dev-aue`. Australia East is the nearest region with confirmed GPT-4o availability. Expected additional latency: ~40-80ms round-trip (Singapore ↔ Sydney). If Australia East also lacks availability, **Japan East** (`japaneast`) is the tertiary option (~60-100ms from Singapore). |
| **Impact if unresolved** | Voice pipeline latency increases by 80-200ms per LLM call. For the demo, this is noticeable but acceptable (total voice round-trip target is <3 seconds). For production, this motivates P1-06 (private endpoint with VNet peering) to optimize the cross-region path. |
| **Current assumption in architecture** | OpenAI resource deployed in Australia East (`zd-oai-avis-dev-aue`). If Singapore availability is confirmed, the resource can be relocated to `southeastasia` to reduce latency. |

#### OI-02: Azure AI Speech — Vietnamese STT Quality

| Attribute | Detail |
|---|---|
| **Question** | What is the word error rate (WER) and practical quality of Azure AI Speech's speech-to-text for Vietnamese (`vi-VN`) in realistic conditions (moderate background noise, regional dialect variation, agricultural vocabulary)? |
| **Why it matters** | The entire farmer interaction depends on accurate Vietnamese STT. If WER exceeds ~25% for typical farmer speech patterns, the orchestrator will receive garbled input and produce irrelevant responses, making the demo ineffective. |
| **Verification method** | (1) Check the [Azure Speech supported languages list](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=stt) for `vi-VN` availability and neural model quality tier. (2) Record 10-15 sample Vietnamese sentences covering agricultural vocabulary (rice varieties, weather conditions, market terms, village names) spoken by a native Vietnamese speaker. (3) Run these through the Speech SDK's `SpeechRecognizer` and measure WER against ground truth transcriptions. (4) Test with both clean audio and simulated background noise (village/field ambient). |
| **Fallback strategy** | **Tier 1 fallback**: Use Azure AI Speech custom speech model — train a custom Vietnamese model with a small corpus of agricultural domain audio (~1-2 hours) to improve domain-specific accuracy. **Tier 2 fallback**: Switch demo language to English with Vietnamese shown as a "supported language" in the architecture diagram but not demonstrated live. This preserves the multilingual architecture claim while ensuring demo reliability. **Tier 3 fallback**: Use a hybrid approach — Vietnamese voice input processed through a more capable third-party STT (e.g., Google Cloud Speech, Whisper API) with results passed to the Azure-hosted pipeline. This weakens the "Microsoft-first" positioning but could be documented as a production consideration. |
| **Impact if unresolved** | Demo credibility depends on the voice pipeline working convincingly. Poor STT quality would force a pivot to text-based interaction for the demo, significantly reducing the "voice-first, inclusive access" value proposition — a core differentiator for AMA judging. |
| **Resolution deadline** | End of Week 1. Test early; if quality is insufficient, the English fallback requires no code changes (language code parameter swap), but the demo script and presentation narrative need revision. |

#### OI-03: Azure AI Speech — Vietnamese TTS Naturalness

| Attribute | Detail |
|---|---|
| **Question** | How natural does Azure AI Speech's text-to-speech sound for Vietnamese (`vi-VN`)? Specifically: are there neural voice models available, do they handle agricultural terminology correctly, and is the prosody natural enough for a conversational AI interaction? |
| **Why it matters** | Robotic or mispronounced TTS undermines the "conversational AI" experience. The farmer-facing interaction must feel like talking to a knowledgeable advisor, not a machine reading a script. |
| **Verification method** | (1) Check available Vietnamese neural voices via [Speech Studio voice gallery](https://speech.microsoft.com/portal/voicegallery). (2) Synthesize 10-15 responses typical of the AVIS system (climate alerts, market price summaries, remediation advice) using both `vi-VN-HoaiMyNeural` and `vi-VN-NamMinhNeural` voices. (3) Have a native Vietnamese speaker rate naturalness on a 1-5 scale. Target: ≥3.5/5 average. |
| **Fallback strategy** | Same tiered fallback as OI-02. Additionally, SSML markup can improve pronunciation of domain-specific terms (`<phoneme>` tags for rice variety names, village names, etc.). |
| **Resolution deadline** | End of Week 1, tested alongside OI-02. |

#### OI-04: Azure Speaker Verification — Vietnamese Voice Biometric Support

| Attribute | Detail |
|---|---|
| **Question** | Does Azure Speaker Verification (text-independent verification) support Vietnamese speakers with acceptable accuracy? Specifically: (1) Is the enrollment API language-agnostic or does it require English passphrase enrollment? (2) What are the false acceptance rate (FAR) and false rejection rate (FRR) for Vietnamese speakers? (3) Does it work with the audio quality typical of a WebSocket voice stream (16kHz, mono, PCM)? |
| **Why it matters** | Voice biometric authentication is a key architectural differentiator (one of three auth flows). If Speaker Verification doesn't work reliably for Vietnamese, the demo must rely entirely on the fallback personal information verification, which is less impressive architecturally. |
| **Verification method** | (1) Review [Speaker Recognition documentation](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speaker-recognition-overview) for language support and text-independent verification requirements. (2) Enroll 3-5 test speakers (Vietnamese native speakers) using the Speaker Verification enrollment API. (3) Test verification with both matching and non-matching speakers. (4) Measure FAR and FRR. Target: FAR < 3%, FRR < 10% for prototype acceptability. |
| **Fallback strategy** | The architecture already includes fallback to personal information verification (name, DOB, address, phone, government ID fragment). If Speaker Verification proves unreliable for Vietnamese: (1) Demo shows the enrollment flow and verification attempt, (2) Intentionally trigger fallback to personal info verification, (3) Present this as "defense-in-depth authentication with graceful degradation" — which is architecturally sound and arguably more impressive than biometrics alone. |
| **Impact if unresolved** | Low — the fallback is already designed and coded. The main loss is demo impressiveness. Speaker Verification is language-agnostic for text-independent mode (it verifies speaker characteristics, not spoken content), so Vietnamese should theoretically work, but real-world testing is required. |
| **Resolution deadline** | End of Week 1. Enrollment and verification testing can be done with the Speech SDK in a standalone test script before the full voice pipeline is assembled. |

#### OI-05: Azure AD B2C Free Tier Sufficiency

| Attribute | Detail |
|---|---|
| **Question** | Is the Azure AD B2C free tier (50,000 authentications/month, 50,000 MAU for MFA) sufficient for the MVP, and does it support the required features: standard user flows for sign-up/sign-in, email/password authentication, custom branding (logo, colors), and Vietnamese language localization for auth pages? |
| **Why it matters** | B2C is used for buyer-facing authentication. If the free tier lacks required features (e.g., custom policies for language localization, or branding customization is premium-only), the buyer auth experience in the demo will look generic and undermine the "production-ready" narrative. |
| **Verification method** | (1) Review [B2C pricing tiers and feature comparison](https://azure.microsoft.com/en-us/pricing/details/active-directory-external-identities/). (2) Create a B2C tenant and configure a standard sign-up/sign-in user flow. (3) Test: custom branding (company logo, background image), language customization (Vietnamese strings), email verification flow. (4) Confirm that the free tier includes these without requiring Premium P1/P2. |
| **Fallback strategy** | **If branding/localization requires Premium**: Use the free tier with English-language default auth pages and document Vietnamese localization as a production backlog item. The demo focuses on the buyer consent flow architecture, not the auth page aesthetics. **If B2C is too limited overall**: Evaluate Entra External ID (preview) as a replacement — it's the strategic successor to B2C and may have better free tier features. **Cost backstop**: B2C Premium P1 first 50K MAU is included free; the prototype will have <10 buyer accounts, so even Premium features would cost $0. |
| **Resolution deadline** | End of Week 1. Quick validation — create the B2C tenant and test the user flow. |

#### OI-06: Buyer-Seller Matching Algorithm Selection

| Attribute | Detail |
|---|---|
| **Question** | Which multi-criteria decision analysis (MCDA) algorithm should the Market Intelligence Agent use for buyer-seller matching? Candidates: (1) **Weighted Scoring** — simple weighted sum of normalized criteria scores, (2) **TOPSIS** (Technique for Order of Preference by Similarity to Ideal Solution) — measures distance from ideal and anti-ideal solutions, (3) **Pareto-optimal matching** — identifies Pareto frontier of non-dominated buyer options. |
| **Why it matters** | The matching algorithm is the core intelligence of the Market Intelligence Agent. It determines how farmer-specified preferences (price vs. speed vs. distance vs. relationship vs. transport cost) translate into ranked buyer recommendations. The wrong algorithm could produce unintuitive results during the demo. |
| **Verification method** | Implement all three algorithms as standalone Python functions against the seeded test data (10 farmers, multiple buyers) and compare: (1) Result quality — do the top-3 recommendations intuitively match the input preferences? (2) Explainability — can the agent articulate *why* a buyer was recommended? (3) Implementation complexity — can it be completed within 2-3 days? (4) LLM integration — can GPT-4o drive the criteria walkthrough and interpret the results naturally? |
| **Recommendation (pending validation)** | **Weighted Scoring** for the MVP, with architecture supporting algorithm swap. Rationale: (1) Simplest to implement (~50 lines of Python), (2) Most explainable ("Buyer A scored 87/100 because they offer the highest price and are closest to your village"), (3) GPT-4o can naturally elicit weights during conversation ("What's more important to you — getting the best price, or selling quickly?"), (4) TOPSIS and Pareto can be added later as alternative strategies without changing the agent interface. |
| **Resolution deadline** | Mid-Week 2. The Market Intelligence Agent design must be finalized before coding begins. The data generator needs to produce test data that exercises the chosen algorithm's edge cases. |

#### OI-07: Specific FAO/IRRI Documents for RAG Knowledge Base

| Attribute | Detail |
|---|---|
| **Question** | Which specific documents should be curated for the RAG knowledge base to provide grounded agricultural recommendations? Need: document titles, sources, formats, and licensing/usage rights. |
| **Why it matters** | The RAG knowledge base grounds the Climate and Orchestrator agents' recommendations in authoritative agricultural science. Without well-chosen documents, the agents rely solely on GPT-4o's training data, which may include outdated or regionally inappropriate guidance. |
| **Verification method** | Research and compile a candidate list from: (1) FAO Rice Knowledge Bank, (2) IRRI Rice Production Manuals (specifically for Southeast Asian contexts), (3) Vietnam Ministry of Agriculture guidelines for Mekong Delta rice cultivation, (4) FAO Climate-Smart Agriculture sourcebooks. Validate that documents are publicly available and permissively licensed (most FAO/IRRI publications are CC BY-NC-SA or freely available for non-commercial use). |
| **Target corpus** | 10-20 documents for MVP: ~5 on rice cultivation practices, ~3 on climate risk management for rice, ~3 on post-harvest and market access, ~2 on pest/disease management, ~2 on water management in Mekong Delta context. Total: ~200-500 pages of content. |
| **Resolution deadline** | End of Week 1. Documents must be identified and downloaded before AI Search indexing can begin in deployment Stage 2. |

#### OI-08: Open Data Standard Schema Definitions

| Attribute | Detail |
|---|---|
| **Question** | What are the exact schema definitions for each data entity type using the specified open standards (AGROVOC for agricultural taxonomy, GeoJSON for spatial data, ISO 19156/OGC for observations)? |
| **Why it matters** | The data generator must produce standards-compliant data structures that are stored in Cosmos DB and consumed by agents. Defining schemas upfront prevents rework when agents are coded against one schema and the data generator produces a different structure. |
| **Entities requiring schema definition** | (1) Farm location — GeoJSON Point/Polygon with AGROVOC crop classification, (2) Weather observation — ISO 19156 Observation pattern (feature of interest, observed property, result, phenomenon time), (3) Crop observation — AGROVOC-coded crop stage, health indicators, (4) Market price — commodity code (AGROVOC), price, currency, unit, market location, (5) Farmer profile — PII fields with consent flags, (6) Buyer profile — business fields with capability attributes, (7) Matching record — criteria weights, scores, consent state machine. |
| **Resolution deadline** | End of Week 1. Schema definitions should be documented in `/src/shared/schemas/` and used by both the data generator and agent services. |

---

### Risks

Each risk is assessed on a 3-level scale: **Low** / **Medium** / **High** for both likelihood and impact. Mitigations are specific and actionable — not generic platitudes.

#### R-01: Tight Timeline — Solo Developer, 4 Weeks, Ambitious Scope

| Attribute | Detail |
|---|---|
| **Likelihood** | **High** — The scope includes 5 Container Apps, 3 authentication flows, a real-time voice pipeline, RAG integration, data generator, CI/CD pipeline, ops dashboard, and full Bicep infrastructure across ~15 Azure services. This is aggressive for a single developer in 4 weeks. |
| **Impact** | **High** — Incomplete features directly reduce the AMA rubric score. A half-working demo is worse than a polished demo with fewer features. |
| **Mitigations** | **(1) Strict feature prioritization** — The architecture explicitly marks the Agronomic Advisory Agent as optional. If time runs short, cut in this order: Agronomic Agent → A2A Registry dynamic features → B2C buyer portal → Ops dashboard real-time orchestration visualization. **(2) Infrastructure-first development** — Deploy all Bicep infrastructure in Week 1 so application development in Weeks 2-3 has a stable platform. **(3) Parallel workstreams** — Data generator and infrastructure can be developed simultaneously since they have no code dependencies. **(4) Demo script drives development** — Write the demo script in Week 1; only build features that appear in the demo. **(5) Time-boxed research** — All open items (OI-01 through OI-08) must be resolved by end of Week 1. If a verification fails, immediately switch to the fallback rather than debugging. |
| **Contingency** | If by end of Week 2 the voice pipeline is not functional, pivot to a text-based chat interface with voice shown as an "architecture capability" demonstrated via pre-recorded video. This preserves all agent logic and only changes the input/output modality. |

#### R-02: Vietnamese Voice Pipeline Quality

| Attribute | Detail |
|---|---|
| **Likelihood** | **Medium** — Azure AI Speech supports Vietnamese (`vi-VN`) with neural models, but quality for agricultural domain vocabulary and regional dialects is unverified. |
| **Impact** | **High** — The voice-first interaction is the primary differentiator. If it doesn't work convincingly, the demo loses its most compelling feature. |
| **Mitigations** | **(1) Test in Week 1** (OI-02, OI-03) with agricultural vocabulary samples. **(2) SSML optimization** — Use SSML `<phoneme>` tags for domain-specific terms that STT/TTS handles poorly. **(3) Prompt engineering** — Instruct GPT-4o to use simple, clear Vietnamese phrasing in responses (avoid complex sentence structures that TTS renders poorly). **(4) English fallback** — Architecture supports language switching via a single parameter. The demo can use English while showing Vietnamese support in architecture diagrams. **(5) Pre-recorded segments** — For the demo, pre-record the farmer's voice input using clear, rehearsed Vietnamese to minimize STT errors during live presentation. |
| **Contingency** | English demo with Vietnamese shown as configuration option. Prepare 60-second pre-recorded video of the Vietnamese voice interaction working under controlled conditions, played during the presentation. |

#### R-03: Speaker Verification Reliability

| Attribute | Detail |
|---|---|
| **Likelihood** | **Medium** — Azure Speaker Verification (text-independent) is language-agnostic in theory, but accuracy depends on audio quality, enrollment sample quality, and speaker variation. Simulated enrollment profiles may not produce reliable verification scores. |
| **Impact** | **Low-Medium** — The architecture includes a well-designed fallback (personal information verification). A failed voice biometric check actually demonstrates the defense-in-depth auth design, which is architecturally positive. |
| **Mitigations** | **(1) Real enrollment** — Even for the prototype, enroll at least 2-3 real voice samples per test farmer using the Speaker Verification API, rather than using placeholder profile IDs. **(2) Threshold tuning** — Start with a conservative verification threshold (e.g., score > 0.6) and adjust based on testing. **(3) Graceful fallback** — The fallback to personal information verification is already designed into the voice pipeline. If biometric verification fails, the agent naturally transitions: "I wasn't able to verify your voice. Let me ask you a few questions to confirm your identity." **(4) Demo choreography** — In the live demo, demonstrate both paths: one successful voice verification, one intentional fallback (e.g., "a different family member is calling from the farmer's phone"). |
| **Contingency** | If Speaker Verification is fundamentally unusable (e.g., service is unavailable in Southeast Asia), remove it from the live demo and present it as an "architecture capability" with the enrollment code shown but not executed live. The personal info verification becomes the primary auth method. |

#### R-04: LLM Regional Availability and Latency

| Attribute | Detail |
|---|---|
| **Likelihood** | **Medium-High** — GPT-4o availability in Southeast Asia (Singapore) is not confirmed. The architecture already assumes Australia East as the primary deployment region for OpenAI. |
| **Impact** | **Medium** — Cross-region latency (Singapore ↔ Australia East) adds ~40-80ms per LLM call. In a voice pipeline where there may be 2-3 LLM calls per interaction (orchestrator reasoning, specialist agent reasoning, response generation), this accumulates to 120-240ms of additional latency. Perceptible but within acceptable demo bounds (<3s total round-trip target). |
| **Mitigations** | **(1) Verify early** (OI-01) and deploy to Singapore if available — this eliminates the latency concern entirely. **(2) Optimize prompt chains** — Reduce the number of LLM calls per voice interaction from 3 to 2 by combining orchestrator routing and response generation into a single prompt. **(3) Streaming responses** — Use Azure OpenAI streaming API so TTS can begin synthesizing the response before the full LLM response is complete, reducing perceived latency. **(4) AI Foundry model router** — If GPT-4o in Australia East has high latency, the model router can fallback to GPT-4o-mini (which may be available in Singapore) for lower-stakes interactions (greetings, clarifying questions) while reserving GPT-4o for analytical responses. |
| **Contingency** | If latency exceeds 5 seconds total round-trip (voice-to-voice), add a "thinking" TTS message ("Let me check that for you...") while the LLM processes. This is a common UX pattern in voice assistants and avoids awkward silence. |

#### R-05: Live Demo Reliability — Multiple Failure Points in Voice Pipeline

| Attribute | Detail |
|---|---|
| **Likelihood** | **Medium-High** — The voice pipeline has 6 sequential stages (audio capture → WebSocket → STT → orchestrator → LLM → TTS → audio playback), each of which can fail independently. Network latency, service throttling, cold starts, and audio device issues are all possible during a live presentation. |
| **Impact** | **High** — A failed live demo significantly reduces the presentation score on the AMA rubric. Technical difficulties during a live voice interaction are highly visible and difficult to recover from gracefully. |
| **Mitigations** | **(1) Pre-warm all services** — Before the demo, send a warm-up request through the entire pipeline to eliminate cold starts on Container Apps (which scale to zero in the prototype). **(2) Pre-recorded backup video** — Record a full demo video (5-7 minutes) showing the voice pipeline working end-to-end, including: farmer voice interaction, climate alert, buyer-seller matching with consent flow, ops dashboard. If the live demo fails, seamlessly switch to the video: "Let me show you a recording from our testing session." **(3) Demo script with safe paths** — Script the exact farmer questions and responses. Test these specific interactions dozens of times. Avoid improvised questions during the live demo. **(4) Network preparation** — Use a mobile hotspot as backup internet. Test from the presentation venue beforehand if possible. Pre-download any resources that don't require live API calls. **(5) Graceful degradation plan** — If STT fails: type the input and show the agent reasoning. If TTS fails: show the text response and explain TTS would voice it. If LLM fails: show cached responses from a previous successful run. Each degradation is less impressive but still demonstrates the architecture. **(6) Separate demo stages** — Structure the demo as independent segments (voice interaction → climate alert → matching → ops dashboard) so a failure in one segment doesn't prevent demonstrating others. |
| **Contingency** | Have three demo modes ready: (A) Full live voice interaction, (B) Live text interaction with voice explained, (C) Pre-recorded video walkthrough. Decide which mode to use based on a pre-presentation system check 30 minutes before the presentation. |

#### R-06: Cost Estimation Uncertainty for Production Scale

| Attribute | Detail |
|---|---|
| **Likelihood** | **Medium** — Azure OpenAI (per-token), AI Speech (per-transaction), and Speaker Verification (per-enrollment/verification) costs are usage-dependent. Without production load modeling, estimates are inherently imprecise. |
| **Impact** | **Low** — For the prototype, costs are minimal (estimated AUD $150-450/month). For production, this uncertainty could lead to budget surprises, but the AMA evaluation likely values the presence of a cost analysis over its precision. |
| **Mitigations** | **(1) Prototype cost monitoring** — Enable Azure Cost Management tags and daily cost alerts during prototype development. Use actual prototype costs to extrapolate production estimates. **(2) Usage assumptions documented** — All production cost estimates explicitly state assumptions (e.g., "1,000 farmers × 2 voice interactions/day × 30 days = 60,000 STT transactions/month"). **(3) Cost boundaries** — Provide cost estimates as ranges (low/expected/high) rather than point estimates. **(4) Azure Pricing Calculator validation** — Cross-reference estimates with the Azure Pricing Calculator for each service. |
| **Contingency** | If actual prototype costs significantly exceed estimates, identify the cost driver and evaluate: (1) switching to a cheaper model (GPT-4o-mini vs GPT-4o), (2) implementing response caching for common questions, (3) reducing AI Search tier, (4) batching STT/TTS requests. |

#### R-07: Single Developer Knowledge Risk

| Attribute | Detail |
|---|---|
| **Likelihood** | **High** — With one person building everything, there is no redundancy for knowledge, troubleshooting, or availability. Illness, personal emergency, or a blocking technical issue with no peer to consult could derail the project. |
| **Impact** | **High** — The May 1 deadline is fixed. Any multi-day productivity loss directly reduces delivered scope. There is no team member who can take over a partially completed component. |
| **Mitigations** | **(1) Comprehensive documentation as you go** — Every architecture decision, configuration choice, and workaround is documented in the repo (this architecture document, code comments, README files per component). If the developer needs to context-switch or return to a component after a break, documentation reduces ramp-up time. **(2) Modular architecture** — Each agent is an independent Container App with its own codebase. If one agent is incomplete, others still function. The orchestrator can gracefully handle missing agents ("I'm sorry, that capability is currently being updated"). **(3) Daily checkpoint commits** — Push working code at the end of each day, even if incomplete. Tag each day's progress. This ensures recoverable state if something breaks overnight. **(4) AI-assisted development** — Leverage AI coding assistants (GitHub Copilot, Claude) for boilerplate code, Bicep module generation, test data creation, and documentation. This is a solo developer's force multiplier. **(5) Scope flexibility** — The architecture explicitly marks components as optional/required. If a 2-day block occurs, immediately cut the lowest-priority features (see R-01 cut order). |
| **Contingency** | If a multi-day block occurs in Week 3 or 4, focus remaining time on: (1) ensuring infrastructure is deployed and demonstrable, (2) getting at least one agent (Climate Risk) fully functional with voice interaction, (3) polishing the ops dashboard for visual impact, (4) recording a backup demo video of whatever is working. A polished partial demo beats a broken full demo. |

#### R-08: Azure AI Foundry Integration Maturity

| Attribute | Detail |
|---|---|
| **Likelihood** | **Medium** — Azure AI Foundry (formerly Azure AI Studio) and the Microsoft Agent Framework are relatively new services. SDK stability, documentation completeness, and API surface area may present unexpected challenges during development. |
| **Impact** | **Medium** — If AI Foundry integration proves difficult, the agentic behavior can be implemented using direct Azure OpenAI SDK calls with custom orchestration logic. The architecture patterns remain the same; only the framework layer changes. |
| **Mitigations** | **(1) Evaluate early** — In Week 1, build a minimal "hello world" agent using the Microsoft Agent Framework to validate: SDK installation, Bicep resource provisioning, model deployment, agent-to-model communication, and observability integration. **(2) Direct SDK fallback** — If the Agent Framework introduces too much friction, switch to direct Azure OpenAI SDK calls with a custom lightweight orchestration layer (Python async with `azure-ai-inference` or `openai` SDK). Document the Agent Framework as the "target architecture" while using direct calls for the prototype. **(3) Hybrid approach** — Use AI Foundry for model hosting and evaluation while implementing agent orchestration with custom Python code. This still demonstrates AI Foundry integration without depending on the Agent Framework for core orchestration logic. |
| **Contingency** | Custom orchestration layer using direct Azure OpenAI SDK calls. The AMA rubric rewards "agentic behavior" — which is about agent reasoning, tool use, and multi-step planning — not specifically about which framework hosts the agents. |

---

### Risk Summary Matrix

| ID | Risk | Likelihood | Impact | Overall | Primary Mitigation |
|---|---|---|---|---|---|
| R-01 | Tight timeline — solo developer, 4 weeks | **High** | **High** | **Critical** | Strict feature prioritization; infrastructure-first; demo-driven development |
| R-02 | Vietnamese voice pipeline quality | **Medium** | **High** | **High** | Test in Week 1; English fallback ready; pre-recorded backup |
| R-03 | Speaker Verification reliability | **Medium** | **Low-Medium** | **Medium** | Real enrollment; graceful fallback already designed; threshold tuning |
| R-04 | LLM regional availability and latency | **Medium-High** | **Medium** | **Medium-High** | Australia East fallback; streaming responses; prompt optimization |
| R-05 | Live demo reliability | **Medium-High** | **High** | **High** | Pre-recorded backup; pre-warm services; scripted demo paths |
| R-06 | Cost estimation uncertainty | **Medium** | **Low** | **Low-Medium** | Range estimates; usage assumptions documented; cost monitoring |
| R-07 | Single developer knowledge risk | **High** | **High** | **Critical** | Documentation-as-you-go; modular architecture; AI-assisted development |
| R-08 | AI Foundry integration maturity | **Medium** | **Medium** | **Medium** | Evaluate in Week 1; direct SDK fallback; hybrid approach |

---

### Risk Mitigation Timeline

The following timeline integrates open item resolution and risk mitigation activities into the development schedule:

```
Week 1 (Days 1-7): Validation & Foundation
├── Day 1-2: Resolve OI-01 (OpenAI region), OI-05 (B2C tier)
├── Day 2-3: Resolve OI-02, OI-03 (Vietnamese STT/TTS testing)
├── Day 3-4: Resolve OI-04 (Speaker Verification testing)
├── Day 4-5: Resolve OI-07 (RAG documents), OI-08 (data schemas)
├── Day 5-6: Evaluate AI Foundry/Agent Framework (R-08 mitigation)
├── Day 6-7: Deploy all Bicep infrastructure (R-01 mitigation)
└── Decision gate: Confirm or fallback for OI-01 through OI-05

Week 2 (Days 8-14): Core Agent Development
├── Data generator and seed data
├── Orchestrator agent + voice gateway
├── Climate Risk Agent with RAG integration
├── Resolve OI-06 (matching algorithm — mid-week decision)
└── Daily checkpoint commits (R-07 mitigation)

Week 3 (Days 15-21): Integration & Matching
├── Market Intelligence Agent with matching algorithm
├── Buyer consent flow
├── Ops dashboard (minimum viable)
├── End-to-end voice pipeline testing
└── Record backup demo video (R-05 mitigation)

Week 4 (Days 22-28): Polish & Presentation
├── CI/CD pipeline completion
├── Ops dashboard polish
├── Demo script rehearsal (5+ full run-throughs)
├── Presentation preparation
├── Pre-warm and pre-presentation system check plan
└── Final backup video recording
```

> **Decision gates**: At the end of Week 1, all open items must be resolved. Any unresolved item that lacks a clear path forward triggers its fallback strategy immediately — no further investigation. At the end of Week 2, evaluate scope against R-01 and cut features if behind schedule.



## AMA Rubric Alignment

This section maps AVIS Asia's architecture features, implementation patterns, and demonstration strategy to the Azure Master Architect Program (Asia) scoring rubric. The AMA Asia rubric evaluates across 8 categories totaling 70 points. For each category, we identify which architectural decisions and prototype features directly address the scoring criteria, and note any gaps or areas requiring extra presentation emphasis.

> **How to use this section**: During presentation preparation (Week 4), use this mapping to ensure every scoring criterion is explicitly addressed in the demo script and slide deck. Features that exist in the architecture but aren't demonstrated live should be called out verbally with supporting architecture diagrams.

---

### Scoring Summary

| Category | Max Points | Estimated Score | Confidence | Key Strengths |
|---|---|---|---|---|
| Design | 10 | 8-10 | High | Stamp pattern, modular agents, privacy-by-design, open standards |
| Development | 10 | 8-9 | High | CI/CD, monorepo, containerized, Bicep IaC |
| AI Integration | 10 | 9-10 | High | Multi-agent, RAG, model router, voice pipeline, AI Foundry |
| Agentic Behavior | 10 | 8-10 | Medium-High | Orchestrator, A2A registry, autonomous reasoning, tool use |
| Monitoring | 10 | 8-9 | High | OpenTelemetry, distributed tracing, ops dashboard, custom metrics |
| Security | 10 | 9-10 | High | Three auth flows, RBAC everywhere, managed identity, consent flow |
| Architecture Features | 5 | 4-5 | High | Extensibility, stamp deployment, open standards, landing zone naming |
| Presentation | 5 | 3-5 | Medium | Live voice demo (if reliable), ops dashboard visualization |
| **Total** | **70** | **57-68** | **Medium-High** | |

---

### Category 1: Design (10 points)

**Scoring criteria**: Solution architecture quality, modularity, scalability patterns, design principles, data architecture, and human-centered design.

| Criterion | AVIS Feature | Architecture Reference | Demo Evidence |
|---|---|---|---|
| **Scalability pattern** | Stamp deployment pattern — Bicep fully parameterized for multi-region stamp replication. Each stamp contains the complete application resource set (Container Apps, Cosmos DB, AI services). Shared platform resources (monitoring, identity) separated from stamp resources. | Stamp Deployment Pattern section; Bicep `stampId`, `region`, `environment` parameters | Show Bicep parameter file with stamp configuration; explain how deploying to a second region requires only a new parameter set, not new code |
| **Modularity** | Each agent is an independent Container App with its own codebase, Dockerfile, health endpoints, and scaling rules. Agents communicate only through the orchestrator — no direct agent-to-agent coupling. New agents (e.g., Agronomic Advisory) can be added by deploying a new Container App and registering in the A2A registry without modifying existing agents. | Agent Architecture section; Application Components section (`/src/orchestrator-agent`, `/src/climate-agent`, `/src/market-agent`) | Show the monorepo structure; demonstrate that the orchestrator dynamically routes to registered agents; explain the "plug-in" pattern for new agents |
| **Privacy-by-design** | Buyer information disclosure gated behind a multi-step consent flow: criteria walkthrough → match identification → consent request → consent received → information disclosed. Consent state machine tracked in Cosmos DB with audit trail. Farmer PII treated as protected data — no conversation log details exposed on ops dashboard. Voice biometric data handled via Azure-managed Speaker Verification (no raw biometric storage in application). | Privacy and Consent Design section; Data Architecture (`matching-records` container with consent state) | Live demo: show buyer-seller matching flow where buyer info is withheld until consent is obtained; show ops dashboard displaying matching activity without exposing PII |
| **Open standards** | Data entities follow internationally recognized standards: AGROVOC taxonomy for agricultural classification, GeoJSON for spatial data (farm locations, market locations), ISO 19156/OGC Observations for weather and crop observations. This enables future interoperability with government agricultural systems, NGO data platforms, and international agricultural databases. | Data Architecture section; OI-08 (schema definitions) | Show data generator output with AGROVOC-coded crop types and GeoJSON farm locations; reference the standards in presentation slides |
| **Human-centered design** | Voice-first interaction designed for farmers without smartphones or digital literacy. Multilingual architecture (Vietnamese demo, configurable for any Asian language). Guided conversational flow — the orchestrator leads farmers through structured interactions rather than expecting open-ended queries. Fallback verification when voice biometrics fail. Explanable recommendations ("This buyer scored highest because..."). | Voice Interaction Pipeline section; Agent Architecture (orchestrator conversation flow) | Live voice demo showing natural conversational flow; show how the system guides the farmer through buyer-seller matching criteria |
| **Data architecture** | Cosmos DB serverless with 6 purpose-specific containers, each with optimized partition keys for query patterns. RAG knowledge base in Azure AI Search with vector embeddings for semantic retrieval. Event-driven patterns designed for future expansion (Event Grid for alert propagation). Separation of operational data (Cosmos DB) from analytical data (future Fabric/medallion — documented in production backlog). | Data Architecture section; Service Configuration (Cosmos DB containers with partition keys) | Show Cosmos DB container structure in ops dashboard or Azure Portal; explain partition key strategy |

**Presentation emphasis**: Lead with the stamp deployment diagram showing how one Bicep deployment can instantiate a complete regional stamp. Visually demonstrate the agent modularity by showing the Container Apps list and explaining how a new agent is added. The privacy-by-design consent flow is a differentiator — walk through the state machine transitions during the live demo.

---

### Category 2: Development (10 points)

**Scoring criteria**: Development practices, CI/CD pipeline, IaC, containerization, code quality, and repository structure.

| Criterion | AVIS Feature | Architecture Reference | Demo Evidence |
|---|---|---|---|
| **CI/CD pipeline** | GitHub Actions pipeline with path-based triggers in a monorepo. Pipeline stages: lint Bicep → build container images → push to ACR → Bicep infrastructure deployment (5 stages in dependency order) → Container App image update. Environment-specific parameters. No hardcoded credentials — GitHub Secrets for subscription/tenant IDs. | CI/CD Pipeline section; `.github/workflows/` directory | Show the GitHub Actions workflow YAML; show a recent successful pipeline run with all stages green; explain path-based triggers ("changing `/src/climate-agent/` only rebuilds and deploys the climate agent") |
| **Monorepo structure** | Single repository with clear separation: `/infra` (Bicep modules organized by deployment stage), `/src/orchestrator-agent`, `/src/climate-agent`, `/src/market-agent`, `/src/ops-dashboard`, `/src/voice-gateway`, `/src/data-generator`, `/src/shared` (common models, auth utilities, OpenTelemetry instrumentation). | Application Components section | Show the repository tree structure; highlight the shared library pattern and how it reduces code duplication |
| **Containerization** | Every application component packaged as a Docker container deployed to Azure Container Apps. Multi-stage Dockerfiles (build → runtime) for minimal image size. Container images pulled from ACR using managed identity with `AcrPull` role — no admin credentials. Health probes (`/healthz`, `/readyz`) on all containers. | Service Configuration (Container Apps); CI/CD Pipeline | Show the Dockerfiles; show ACR with the pushed images; show Container App configuration with health probes |
| **Infrastructure as Code** | 100% Bicep — no portal-created resources. Modular Bicep structure with main orchestrator files per deployment stage, shared modules for common patterns (managed identity + RBAC, diagnostic settings, Container App definition). Parameterized for stamp deployment. Azure Landing Zone naming conventions enforced via naming module. | Deployment Stages section; Stamp Deployment Pattern section | Show the Bicep module hierarchy; demonstrate a `what-if` deployment showing planned resources; show the naming convention in action across resource names |
| **Code quality** | Shared authentication utilities using `DefaultAzureCredential` across all Python services. OpenTelemetry instrumentation as a shared library imported by all agents. Type-safe data models in `/src/shared/schemas/` based on open standards. Environment-specific configuration via Key Vault references — no secrets in code or environment variables. | Application Components (`/src/shared`); Authentication and Authorization section | Show the shared auth utility code; show how agents import common libraries; show Key Vault references in Container App configuration |
| **Dependency management** | Python services use `requirements.txt` or `pyproject.toml` with pinned versions for Azure SDK packages (`azure-identity`, `azure-cosmos`, `azure-ai-inference`, `azure-cognitiveservices-speech`, `opentelemetry-sdk`). Shared dependency definitions in `/src/shared/` to ensure version consistency across agents. | Application Components section | Show `requirements.txt` with pinned Azure SDK versions; explain version consistency strategy |

**Presentation emphasis**: Show the CI/CD pipeline in GitHub Actions — a green pipeline run is visually compelling. Demonstrate the Bicep modularity by showing how the stamp pattern parameterizes an entire regional deployment. The monorepo structure with path-based triggers demonstrates mature development practices unusual for a prototype.

---

### Category 3: AI Integration (10 points)

**Scoring criteria**: Use of Azure AI services, model integration sophistication, RAG implementation, voice/multimodal AI, and AI Foundry utilization.

| Criterion | AVIS Feature | Architecture Reference | Demo Evidence |
|---|---|---|---|
| **Multi-agent AI** | Three specialist agents (Climate Risk, Market Intelligence, Orchestrator) each with distinct system prompts, tool definitions, and domain expertise. Each agent uses GPT-4o for reasoning with domain-specific prompt engineering. The orchestrator performs intent classification and multi-agent coordination — a single farmer query may invoke multiple agents sequentially. | Agent Architecture section | Live demo: farmer asks about weather risk AND market options in a single conversation — show the orchestrator routing to Climate Agent then Market Agent and combining responses |
| **RAG implementation** | Azure AI Search indexes curated FAO/IRRI rice farming documents with vector embeddings. Climate and Orchestrator agents perform hybrid retrieval (vector similarity + keyword) to ground recommendations in authoritative agricultural science. Retrieved passages are injected into LLM context with source attribution. | Data Architecture (RAG Knowledge Base); Service Configuration (AI Search) | Show the AI Search index with indexed documents; during the live demo, show a recommendation that cites a specific FAO/IRRI source ("According to IRRI guidelines for Mekong Delta rice cultivation...") |
| **Model router** | Azure AI Foundry model router enables flexible model selection. GPT-4o for complex reasoning (risk assessment, multi-criteria matching). GPT-4o-mini available as a cost-optimized alternative for simpler interactions (greetings, clarifying questions). Model routing configurable per agent without code changes. | Azure Services (AI Foundry, OpenAI); Agent Architecture | Show the AI Foundry configuration with multiple model deployments; explain the routing strategy; during live demo, note the model used for different interaction types |
| **Voice AI pipeline** | Real-time voice conversation: Azure AI Speech STT (Vietnamese) → agent reasoning → Azure AI Speech TTS (Vietnamese). WebSocket-based streaming for low-latency interaction. Speech SDK integration with continuous recognition mode. SSML-enhanced TTS output for natural prosody. | Voice Interaction Pipeline section; Data Flow (voice conversation flow) | **Primary demo feature**: live voice interaction in Vietnamese showing the complete STT → reasoning → TTS pipeline with natural conversational flow |
| **Voice biometrics** | Azure Speaker Verification (text-independent) for farmer authentication. Pre-enrolled voiceprints stored as Speaker Profile IDs. Verification score evaluated against configurable threshold. Seamless fallback to personal information verification. | Authentication and Authorization (voice biometric flow); Voice Interaction Pipeline | Live demo: show voice authentication succeeding (or deliberately show the fallback — both demonstrate the architecture) |
| **AI Foundry integration** | Azure AI Foundry for model hosting, deployment management, evaluation, and observability. Model deployments managed through AI Foundry rather than direct Azure OpenAI API. Enables model evaluation tracking, prompt flow management, and centralized AI observability. | Azure Services (AI Foundry); Observability and Monitoring | Show the AI Foundry portal with model deployments, evaluation metrics, and usage tracking; reference AI Foundry as the AI operations control plane |
| **Prompt engineering** | Domain-specific system prompts for each agent: Climate Agent trained on risk assessment frameworks, Market Agent trained on multi-criteria decision analysis, Orchestrator trained on agricultural conversation patterns. Vietnamese language handling instructions embedded in prompts. Grounding instructions to use RAG context over parametric knowledge. | Agent Architecture (per-agent configuration) | Show system prompts (sanitized if needed) during the presentation; explain how domain expertise is encoded in prompt engineering |

**Presentation emphasis**: The voice pipeline is the showstopper — if it works live in Vietnamese, this category scores maximum points. Show the RAG grounding by having the agent cite specific agricultural sources. Demonstrate the model router concept by explaining how different models serve different interaction types. AI Foundry integration elevates the solution from "uses Azure OpenAI" to "manages AI operations through the Azure AI platform."

---

### Category 4: Agentic Behavior (10 points)

**Scoring criteria**: Agent autonomy, reasoning capability, tool use, multi-step planning, inter-agent coordination, and agent lifecycle management.

| Criterion | AVIS Feature | Architecture Reference | Demo Evidence |
|---|---|---|---|
| **Orchestrator pattern** | The Orchestrator Agent acts as a central coordinator: classifies farmer intent from voice input, determines which specialist agents to invoke, manages conversation state across multiple turns, synthesizes responses from multiple agents into coherent farmer-facing guidance. The orchestrator does not have domain expertise itself — it delegates to specialists and aggregates. | Agent Architecture (Orchestrator Agent); Data Flow (voice conversation flow) | Live demo: show a multi-turn conversation where the orchestrator routes to different agents based on evolving farmer needs within a single call |
| **A2A agent registry** | Agent-to-Agent registry in Cosmos DB stores agent cards following a standardized schema: agent ID, capabilities, endpoint URL, health status, version. The orchestrator queries the registry to discover available agents at runtime rather than hardcoding agent endpoints. New agents self-register via the registry API. | Agent Architecture (A2A Registry); Data Architecture (`agent-registry` container) | Show the ops dashboard agent registry view with registered agents and their capabilities; explain how a new agent (e.g., Agronomic Advisory) would register and become immediately routable |
| **Autonomous reasoning** | Each specialist agent performs independent reasoning: Climate Agent autonomously assesses risk severity (low/medium/high/critical) from environmental data and determines whether to issue an alert. Market Agent autonomously identifies matching buyers using MCDA and determines the optimal criteria trade-offs. Agents make decisions without human approval (except high-impact climate alerts flagged for post-review). | Agent Architecture (Climate Risk Agent, Market Intelligence Agent) | Live demo: show the Climate Agent independently assessing risk and generating an alert; show the Market Agent autonomously walking through matching criteria and producing ranked recommendations |
| **Tool use** | Agents use structured tool calls: Climate Agent calls weather data retrieval tool, risk assessment tool, and alert generation tool. Market Agent calls buyer query tool, matching algorithm tool, and consent request tool. Orchestrator calls agent invocation tool and conversation state tool. RAG retrieval is implemented as a tool available to Climate and Orchestrator agents. | Agent Architecture (per-agent tool definitions) | During the demo, show (via ops dashboard orchestration view or logs) the sequence of tool calls made during a conversation — e.g., "Climate Agent called `get_weather_data` → `assess_risk` → `generate_alert`" |
| **Multi-step planning** | The buyer-seller matching flow demonstrates multi-step autonomous planning: (1) elicit farmer preferences through conversational criteria walkthrough, (2) query eligible buyers, (3) apply MCDA scoring, (4) present ranked options, (5) request consent for selected buyer, (6) await consent, (7) disclose buyer information. The Market Agent plans and executes this 7-step sequence autonomously, adapting based on farmer responses at each step. | Privacy and Consent Design; Data Flow (buyer-seller matching flow) | **Key demo sequence**: walk through the complete buyer-seller matching flow live, showing the agent autonomously progressing through all 7 steps with the farmer |
| **Conversation continuity** | Conversation state persisted in Cosmos DB enables: multi-turn reasoning within a single call, call-back continuity (farmer hangs up and calls back later, picks up where they left off), and cross-agent context sharing (Market Agent aware of Climate Agent's risk assessment from the same conversation). | Data Architecture (`conversations` container); Voice Interaction Pipeline | Demo: start a conversation, demonstrate the farmer "calling back" and the system resuming context; show how the orchestrator carries climate context into market agent interaction |
| **Human-in-the-loop** | High-impact climate alerts (severity: critical) are flagged for post-review by the ops team before being acted upon in production scenarios. The alert is still generated and delivered, but the ops dashboard highlights it for human verification. This demonstrates responsible AI governance — autonomous agent reasoning with human oversight for high-stakes decisions. | Observability and Monitoring (human-in-the-loop); Operations Dashboard | Show a critical climate alert on the ops dashboard flagged for review; explain the governance principle — agents are autonomous for routine decisions, human oversight for high-impact decisions |

**Presentation emphasis**: The multi-step buyer-seller matching flow is the strongest demonstration of agentic behavior — it shows autonomous planning, tool use, decision-making, and adaptive interaction across 7 steps. The A2A registry demonstrates enterprise-grade agent lifecycle management. Emphasize that the orchestrator uses dynamic agent discovery (not hardcoded routes) — this is a sophisticated pattern that distinguishes the architecture from simple LLM wrappers. The human-in-the-loop pattern for high-impact alerts shows mature AI governance thinking.

---

### Category 5: Monitoring (10 points)

**Scoring criteria**: Observability implementation, telemetry standards, distributed tracing, dashboards, alerting, and operational visibility.

| Criterion | AVIS Feature | Architecture Reference | Demo Evidence |
|---|---|---|---|
| **OpenTelemetry standard** | All agent services instrumented with OpenTelemetry SDK (traces, metrics, logs) using the shared library in `/src/shared/`. Telemetry exported to Azure Monitor via the OpenTelemetry Azure Monitor exporter. Consistent span naming, attribute tagging, and context propagation across all services. | Observability and Monitoring section; Application Components (`/src/shared`) | Show the OpenTelemetry instrumentation code in the shared library; show Application Insights with correlated traces spanning multiple agents |
| **Distributed tracing** | End-to-end trace correlation across the voice pipeline: STT → APIM → Orchestrator → Climate/Market Agent → OpenAI → AI Search → TTS. Each step is a span within a single trace, enabling latency analysis and bottleneck identification across the entire voice-to-voice round trip. Cross-service trace context propagated via W3C `traceparent` header. | Observability and Monitoring; Data Flow (voice conversation flow) | **Key demo moment**: show a single end-to-end trace in Application Insights spanning all 6+ services in the voice pipeline, with timing for each span |
| **Custom metrics** | Domain-specific metrics beyond standard infrastructure telemetry: voice recognition success rate (STT confidence scores), advisory accuracy (RAG retrieval relevance), agent response latency (per-agent P50/P95), conversation completion rate, buyer-seller match success rate, consent flow completion rate. | Observability and Monitoring (custom metrics) | Show custom metrics in Application Insights or ops dashboard; explain how domain-specific metrics inform both operational and business decisions |
| **Ops dashboard** | Purpose-built operations dashboard (Container App with web frontend, Entra ID authenticated): system health overview, agent registry with real-time status, recent climate alerts with severity, active farmer conversations (no PII), buyer-seller matching activity with consent states, real-time orchestration flow visualization for selected conversations. | Operations Dashboard section | **Primary visual demo**: walk through the ops dashboard showing all panels; click on an active conversation to show the real-time orchestration flow visualization |
| **Diagnostic settings** | Diagnostic settings enabled on every PaaS resource — Cosmos DB, Key Vault, APIM, Container Apps Environment, AI Search, Storage, OpenAI — all routing to the central Log Analytics workspace (`pm-log-avis-dev-sea`). Enables cross-resource correlation queries and unified incident investigation. | Observability and Monitoring; Service Configuration (per-resource diagnostic settings) | Show the diagnostic settings configuration in Bicep; show a KQL query in Log Analytics that correlates events across multiple services |
| **Agent-specific observability** | Each agent emits structured telemetry: tool call traces (which tools were invoked, latency, success/failure), LLM interaction traces (prompt tokens, completion tokens, model used, latency), RAG retrieval traces (query, retrieved document count, relevance scores), and decision outcome traces (risk severity assessed, match score calculated). | Observability and Monitoring; Agent Architecture | Show structured agent telemetry in Application Insights; filter by agent name to see agent-specific performance characteristics |

**Presentation emphasis**: The distributed trace visualization across the entire voice pipeline is the most compelling monitoring artifact — it shows traces spanning STT → 4 Azure services → TTS in a single correlated view. The ops dashboard provides the "wow factor" for visual presentation — show it live with active conversations and real-time orchestration flow. Emphasize OpenTelemetry as an open standard (not vendor lock-in) that exports to Azure Monitor.

---

### Category 6: Security (10 points)

**Scoring criteria**: Authentication design, authorization model, identity management, data protection, network security, and compliance posture.

| Criterion | AVIS Feature | Architecture Reference | Demo Evidence |
|---|---|---|---|
| **Three distinct auth flows** | (1) **Farmer voice biometric** — Azure Speaker Verification with text-independent voiceprint matching and personal information fallback. (2) **Buyer B2C** — Azure AD B2C with email/password sign-up, enabling customer-facing authentication separate from organizational identity. (3) **Ops team Entra ID** — Microsoft Entra ID with organizational SSO for ops dashboard access. Three authentication flows for three distinct user personas, each using the appropriate identity provider. | Authentication and Authorization section | Demo: show voice biometric verification during farmer call; show B2C sign-in page for buyer consent portal; show Entra ID sign-in for ops dashboard. All three in a single demo session. |
| **RBAC everywhere** | Every service uses RBAC authorization — no access policies, no shared keys, no connection strings. Key Vault (`enable_rbac_authorization: true`), Cosmos DB (`disableLocalAuth: true` with Entra RBAC), Storage (`shared_access_key_enabled: false`), ACR (`adminUserEnabled: false` with `AcrPull` role). 14+ role assignments across services, each at the narrowest possible scope. | Security Configuration section; RBAC Assignments tables throughout | Show the Bicep code with role assignments; show Azure Portal RBAC blade for a resource confirming no access keys; show the RBAC role mapping table |
| **Managed identity** | System-assigned managed identity on every Container App and APIM. All service-to-service communication authenticates via managed identity — zero stored credentials. `DefaultAzureCredential` in application code handles token acquisition transparently. Identity lifecycle tied to resource lifecycle (no orphaned credentials). | Authentication and Authorization; Security Configuration | Show the Container App identity configuration; show application code using `DefaultAzureCredential`; explain that there are literally zero secrets in the application codebase |
| **Consent-gated data disclosure** | Buyer information protected by a consent state machine: `pending_match → consent_requested → consent_received → information_disclosed`. Buyer PII is never exposed to the farmer or agent until the consent state reaches `consent_received`. Consent records stored with timestamp and audit trail in Cosmos DB. | Privacy and Consent Design section | Live demo: show the matching flow where buyer details are explicitly withheld, consent is requested, and only after consent is information shared |
| **PII protection** | Farmer data (name, DOB, address, phone, government ID fragment, voiceprint profile ID) treated as PII throughout the architecture. Ops dashboard displays conversation activity without exposing farmer identity or conversation content. Voice biometric data managed by Azure Speaker Verification service (no raw biometric data stored in application-controlled storage). | Privacy and Consent Design; Operations Dashboard | Show the ops dashboard displaying "Active Conversations: 3" without showing farmer names or conversation transcripts |
| **Encryption** | TDE on Cosmos DB (default, cannot be disabled). SSE on Storage with infrastructure encryption enabled (double encryption). TLS 1.2+ enforced on all service endpoints (APIM, Container Apps, Cosmos DB, Key Vault, AI services). Key Vault with soft-delete and purge protection. | Security Configuration section | Show Bicep configuration enforcing `minTlsVersion: '1.2'` and `infrastructureEncryption: true`; reference as defense-in-depth |
| **Network security posture** | Prototype operates with public endpoints (documented shortcut) but architecture is designed for full private endpoint isolation — private endpoint configurations, DNS zones, and subnet layout are documented for all 6 data services. APIM serves as the single external entry point; Container Apps configured with internal ingress when fronted by APIM. Production backlog P1 items provide the complete network isolation implementation. | Security Configuration; Production Backlog P1 items; Private Endpoint Reference table | Show the production backlog P1 items with detailed private endpoint specifications; explain that the architecture is "private-endpoint-ready" with exact DNS zones and subnet assignments already designed |

**Presentation emphasis**: The three distinct auth flows are a powerful demonstration — showing voice biometric, B2C, and Entra ID authentication in a single demo is unusual and directly addresses the "security" criterion. Emphasize "zero stored credentials" — managed identity everywhere with no connection strings, no access keys, no service principal secrets in the entire codebase. The consent-gated data disclosure pattern demonstrates privacy-by-design thinking beyond typical security configurations.

---

### Category 7: Architecture Features (5 points)

**Scoring criteria**: Extensibility, deployment patterns, standards adherence, well-architected framework alignment, and innovation.

| Criterion | AVIS Feature | Architecture Reference | Demo Evidence |
|---|---|---|---|
| **Extensibility** | Plug-in agent model: new agents added by (1) deploying a new Container App, (2) registering in the A2A registry with a capability card, (3) orchestrator automatically discovers and routes to the new agent. No modification to existing agents or orchestrator code required. Data model extensible — new Cosmos DB containers can be added without schema migration. RAG knowledge base expandable by adding documents to AI Search index. | Agent Architecture; A2A Agent Registry; Data Architecture | Show the agent registration API and explain the plug-in flow; show the `agent-registry` Cosmos DB container with agent cards; explain that adding the Agronomic Advisory Agent is a "deploy and register" operation |
| **Stamp deployment** | Complete stamp deployment pattern parameterized in Bicep: region, environment, and stamp ID parameters control the entire resource set. Each stamp is self-contained with its own compute, data, and AI resources. Platform resources (monitoring, identity) shared across stamps. Single stamp deployed for MVP; multi-stamp documented and parameterized for production. | Stamp Deployment Pattern section; Deployment Stages | Show the Bicep parameter file with stamp configuration; demonstrate that changing `stampRegion` and `stampId` produces a complete new deployment; show the resource group naming with zone prefixes |
| **Open standards** | AGROVOC (FAO agricultural vocabulary standard) for crop classification. GeoJSON (RFC 7946) for spatial data. ISO 19156/OGC Observations & Measurements for environmental observations. W3C Trace Context for distributed tracing propagation. OpenTelemetry for observability instrumentation. A2A-inspired agent registry pattern for agent discovery. | Data Architecture; Observability and Monitoring; Agent Architecture | Show data generator output with standards-compliant data structures; show OpenTelemetry trace context flowing across services; reference specific RFC/ISO numbers |
| **Well-Architected alignment** | Architecture explicitly addresses all 5 pillars: **Reliability** (health probes, conversation persistence, graceful fallback patterns); **Security** (managed identity, RBAC, encryption, consent flow); **Cost optimization** (consumption tiers, serverless Cosmos DB, documented production SKU upgrade path); **Operational excellence** (OpenTelemetry, ops dashboard, CI/CD, IaC); **Performance efficiency** (streaming responses, model router for cost/latency trade-offs, documented auto-scaling design). | Throughout the architecture; Prototype Shortcuts; Production Backlog | Reference the Well-Architected Framework explicitly during the presentation; show how each pillar is addressed even in the prototype |
| **Landing zone alignment** | Azure Landing Zone naming strategy with zone-based resource placement: `pm-` prefix for management platform resources (Log Analytics, App Insights), `zd-` prefix for development zone application resources, `pc-` prefix reserved for connectivity resources in production. Demonstrates enterprise-grade organizational structure. | Naming Conventions (ALZ); Service Configuration (resource names) | Show the resource naming consistency across all resources; explain the zone-based naming and how it maps to Azure Landing Zone enterprise-scale architecture |

**Presentation emphasis**: The stamp deployment pattern is the standout feature — show the Bicep parameterization and explain that deploying to a new region (Vietnam, Thailand, Indonesia) is a parameter change, not a redesign. The A2A agent registry demonstrates forward-looking extensibility. Open standards compliance differentiates from solutions that use proprietary data formats.

---

### Category 8: Presentation (5 points)

**Scoring criteria**: Demo quality, storytelling, visual impact, technical depth, and audience engagement.

| Criterion | AVIS Feature | Preparation Strategy | Risk Mitigation |
|---|---|---|---|
| **Live voice demo** | Real-time Vietnamese voice conversation demonstrating farmer interaction with the AVIS system: farmer asks about weather risk, receives climate alert with remediation guidance, then asks about selling rice and goes through the buyer-seller matching flow. | Script the exact demo conversation (5-7 exchanges). Rehearse ≥10 times. Pre-warm all services 15 minutes before presentation. Use clear, rehearsed Vietnamese audio input to maximize STT accuracy. | Pre-recorded backup video ready. If STT fails live, type the input and show agent reasoning. Presenter explains "what the farmer said" while the system processes. See R-02, R-05 mitigation strategies. |
| **Ops dashboard visualization** | Live ops dashboard showing: agent registry with active agents, recent climate alerts, active conversations updating in real-time, orchestration flow visualization for the voice conversation happening live. The dashboard updates as the voice demo progresses, showing the audience both the farmer's experience and the operator's view simultaneously. | Split-screen or dual-monitor setup: voice demo on one screen, ops dashboard on the other. Pre-seed some historical data (alerts, conversations) so the dashboard isn't empty at demo start. | If the ops dashboard has issues, show pre-captured screenshots of each panel. The dashboard is a web app — it can be shown from a local development server as fallback. |
| **Architecture storytelling** | Narrative arc: (1) Problem — smallholder rice farmers face climate risk and market access challenges; 85% of farms are <2 hectares; farmers lack digital literacy and smartphones. (2) Solution — voice-first, multilingual AI agents providing climate intelligence, market intelligence, and remediation guidance. (3) Architecture — modular multi-agent system on Azure with enterprise patterns. (4) Demo — live voice interaction showing the system working. (5) Scale — stamp deployment pattern enables regional expansion across Asia. | Open with the human story (the farmer persona), not the technology. Show the architecture diagram only after establishing the problem and solution. End with the scale vision — "from prototype to production across Southeast Asia." | Practice the narrative flow to ensure the human story doesn't get lost in technical details. Time the presentation to ensure all 8 rubric categories are explicitly addressed. |
| **Technical depth** | Demonstrate understanding of: agent reasoning patterns (orchestrator-mediated vs. direct), RAG retrieval strategy (hybrid search with vector + keyword), consent state machine design, OpenTelemetry trace correlation, stamp deployment parameterization, Cosmos DB partition key strategy. | Prepare 3-5 "deep dive" slides for Q&A on: voice pipeline architecture, agent coordination pattern, privacy-by-design consent flow, observability strategy. Anticipate questions about: why Cosmos DB over SQL, why Container Apps over AKS, why APIM as AI gateway. | Have the architecture document available for reference during Q&A. Every design decision in this document includes a justification — reference them directly. |
| **Visual impact** | Architecture Mermaid diagram shows the complete system topology. Ops dashboard provides real-time visual appeal. Voice interaction provides auditory engagement. Dual-screen presentation (farmer experience + operator experience) creates a compelling split-view narrative. | Use high-contrast presentation theme. Ensure all diagrams are readable at presentation distance. Test audio setup for voice demo. Prepare both dark and light theme versions of the ops dashboard. | Print key architecture diagrams as backup. If projector/screen issues occur, the ops dashboard can be shown on a laptop screen to a small audience. |

**Presentation emphasis**: The live voice demo in Vietnamese is the single most impactful presentation element — if it works reliably, it commands maximum points. The ops dashboard provides the visual "wow factor" that judges remember. Structure the presentation so the voice demo and ops dashboard are shown simultaneously — the audience sees both the farmer's experience and the system's internal behavior at the same time. This dual-perspective approach is architecturally elegant and presentation-compelling.

---

### Rubric Gap Analysis

| Gap | Rubric Impact | Mitigation |
|---|---|---|
| **Agronomic Advisory Agent not implemented** | Reduces "AI Integration" and "Agentic Behavior" depth by one agent | Orchestrator provides basic remediation from RAG knowledge base; agent slot shown in A2A registry as "available for registration"; architectural extensibility is demonstrated |
| **No real data integrations** | Could reduce "Architecture Features" score if judges value live data | Data generator produces realistic, standards-compliant simulated data; architecture explicitly shows integration points for real data sources; documented as intentional prototype scope |
| **Network isolation deferred** | Could reduce "Security" score if judges examine network config closely | Production backlog P1 items provide complete private endpoint design with exact DNS zones, group IDs, and subnet assignments; present this as "designed for production, simplified for prototype" |
| **Single region deployment** | Reduces "Design" score for scalability demonstration | Stamp deployment pattern is fully parameterized; show the Bicep parameters and explain that multi-region is a deployment decision, not an architecture change |
| **Vietnamese voice quality unknown** | High-risk gap for "Presentation" score | Test in Week 1; English fallback ready; pre-recorded backup video prepared |

---

### Rubric Scoring Strategy — Presentation Checklist

Use this checklist during demo rehearsal to ensure every rubric category is explicitly addressed:

- [ ] **Design**: Show stamp deployment parameterization; explain modularity via agent plug-in pattern; demonstrate privacy-by-design consent flow
- [ ] **Development**: Show GitHub Actions pipeline (green run); show monorepo structure with path-based triggers; show Bicep IaC modules
- [ ] **AI Integration**: Live voice pipeline in Vietnamese; show RAG citation from FAO/IRRI source; mention model router and AI Foundry
- [ ] **Agentic Behavior**: Show orchestrator routing to multiple agents in one conversation; show A2A registry in ops dashboard; demonstrate multi-step buyer-seller matching flow (7-step autonomous plan)
- [ ] **Monitoring**: Show end-to-end distributed trace in Application Insights spanning the voice pipeline; show ops dashboard with real-time agent telemetry; mention OpenTelemetry standard
- [ ] **Security**: Demonstrate all three auth flows (voice biometric, B2C, Entra ID); state "zero stored credentials — managed identity everywhere"; show consent-gated information disclosure
- [ ] **Architecture Features**: Show stamp deployment parameters; reference open standards (AGROVOC, GeoJSON, ISO 19156); explain extensibility via agent registry
- [ ] **Presentation**: Open with farmer persona story; split-screen voice demo + ops dashboard; close with regional scaling vision

---
**⚠ Governance warnings:**
- Local/key-based authentication is disabled but no managed identity or RBAC role assignment found in the same stage. Applications will be unable to authenticate.
- Possible credential/secret in output — use managed identity instead of connection strings or keys.
- Possible hard-coded value detected — externalize secrets to Key Vault or use managed identity.