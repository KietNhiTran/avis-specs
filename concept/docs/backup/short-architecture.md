# AVIS Asia — Full Architecture Document

> **Generated from:** `discovery.yaml` + `design.json` · April 1, 2026
> **Status:** MVP Prototype for Azure Master Architect Program (Asia)
> **Deadline:** May 1, 2026

---

## 1. Solution Overview

AVIS Asia (Agentic Village Intelligence System) is a village-level shared intelligence platform that provides climate risk alerts, agronomic remediation guidance, and buyer-seller matching for smallholder rice farmers in Asia.

The MVP is an informational prototype with simulated data, built by a solo developer for submission to the Azure Master Architect Program (Asia). The architecture is modular and extensible — new agents, data sources, regions, and transactional capabilities can be added later without rearchitecting.

### Key Differentiators

- Multi-agent orchestration with specialist agents
- Voice-first, multilingual, inclusive access (Vietnamese for demo)
- Voice biometric authentication with fallback
- Privacy-by-design consent flow for buyer-seller matching
- A2A Agent Registry for agent discovery and extensibility
- Stamp deployment pattern for multi-region scaling

### Goals

- Validate the agentic AI approach for delivering climate, market, and agronomic intelligence to smallholder farmers
- Demonstrate voice-first, multilingual, inclusive access for farmers without smartphones or digital literacy
- Showcase modular multi-agent architecture with extensible agent registry for future growth
- Prove buyer-seller matching with privacy-by-design (consent-gated information disclosure)
- Demonstrate production-grade architecture patterns (stamp deployment, CI/CD, observability, RBAC) in a prototype context
- Score highly on the AMA Asia rubric (70 points across 7 categories: design, development, AI integration, agentic behavior, monitoring, security, presentation)

---

## 2. Architecture Diagram

```mermaid
graph TB
    subgraph Users
        Farmer["🧑‍🌾 Farmer\n(Voice Call)"]
        Buyer["🏪 Buyer\n(Portal)"]
        Ops["👩‍💻 Ops Team\n(Dashboard)"]
    end

    subgraph Auth["Authentication"]
        SpeakerVerif["Azure Speaker\nVerification"]
        B2C["Azure AD B2C"]
        EntraID["Microsoft\nEntra ID"]
    end

    subgraph Gateway["API Gateway"]
        APIM["Azure API Management\n(AI Gateway + API Gateway)"]
    end

    subgraph Compute["Container Apps Environment"]
        VoiceGW["Voice Gateway"]
        Orchestrator["Orchestrator Agent"]
        Climate["Climate Risk Agent"]
        Market["Market Intelligence Agent"]
        Registry["A2A Agent Registry"]
        Dashboard["Ops Dashboard"]
        DataGen["Data Generator"]
    end

    subgraph AI["AI Platform"]
        Foundry["Azure AI Foundry V2"]
        ModelRouter["Foundry Model Router"]
        Speech["Azure AI Speech\n(STT + TTS Vietnamese)"]
    end

    subgraph Data["Data Layer"]
        CosmosDB["Azure Cosmos DB\n(NoSQL, Serverless)"]
        AISearch["Azure AI Search\n(RAG Knowledge Base)"]
    end

    subgraph Platform["Platform Services"]
        KV["Azure Key Vault"]
        ACR["Azure Container Registry"]
        LogAnalytics["Log Analytics"]
        AppInsights["Application Insights"]
    end

    Farmer -->|Voice| Speech
    Speech --> APIM
    Farmer -.->|Auth| SpeakerVerif
    Buyer -->|Portal| B2C
    Buyer --> APIM
    Ops -->|Dashboard| EntraID
    Ops --> Dashboard

    APIM --> VoiceGW
    APIM --> Orchestrator
    APIM --> Dashboard

    VoiceGW --> Orchestrator
    Orchestrator --> Climate
    Orchestrator --> Market
    Orchestrator --> Registry

    Climate --> ModelRouter
    Market --> ModelRouter
    Orchestrator --> ModelRouter
    ModelRouter --> Foundry

    Climate --> CosmosDB
    Climate --> AISearch
    Market --> CosmosDB
    Market --> AISearch
    Orchestrator --> CosmosDB
    Registry --> CosmosDB
    Dashboard --> CosmosDB
    Dashboard --> AppInsights
    DataGen --> CosmosDB
    DataGen --> AISearch

    Compute -.-> ACR
    Compute -.-> KV
    Compute -.-> LogAnalytics
    Compute -.-> AppInsights
```

### Three Authentication Flows

1. **Farmer (Voice Biometric):** Azure Speaker Verification with pre-enrolled voiceprints; fallback to personal info verification (name, DOB, address, phone, government ID)
2. **Buyer (B2C):** Azure AD B2C with social login and email/password
3. **Ops Team (Entra ID):** Microsoft Entra ID for dashboard access

---

## 3. Azure Services

| Service | SKU / Tier | Purpose |
|---------|-----------|---------|
| Azure Container Apps | Consumption | Containerized agent hosting (orchestrator, climate, market, voice gateway, dashboard); single replica per container |
| Azure API Management | Developer | AI gateway for model routing + external API gateway for agent exposure; centralizes auth, rate limiting, observability |
| Azure AI Foundry V2 | Basic (single project) | Agent lifecycle management, model hosting, observability, LLM routing via Foundry Model Router |
| Foundry Model Router | — | LLM routing across available models; no pinned model; must support function calling and Vietnamese |
| Azure AI Speech | S0 | Speech-to-text + text-to-speech (Vietnamese) + Speaker Verification for voice biometric auth |
| Azure AI Search | Basic | Vector/semantic search for RAG knowledge base (curated FAO/IRRI rice documents) |
| Azure Cosmos DB | Serverless (NoSQL API) | Operational database: farmer profiles, buyer profiles, conversations, matching records, alert records, agent registry |
| Azure AD B2C | Free | Buyer-facing authentication |
| Microsoft Entra ID | — | Ops team auth + managed identity for all service-to-service auth |
| Azure Container Registry | Basic | Container image storage; managed identity pull via AcrPull role (no admin credentials) |
| Azure Key Vault | Standard (RBAC mode) | Secrets management; soft-delete and purge protection enabled |
| Azure Log Analytics | PerGB2018 | Centralized logging and diagnostics for all resources |
| Azure Application Insights | — | APM with OpenTelemetry integration |
| Azure Storage Account | Standard_LRS | AI Foundry Hub backing storage |

**Region:** Southeast Asia (Singapore) — single region for MVP

> **Note:** Azure OpenAI is the underlying model provider, accessed exclusively through the Foundry Model Router (not as a standalone resource). GPT-4o availability in Singapore needs verification; Foundry Model Router can fall back to available models automatically.

---

## 4. Agent Architecture

### Multi-Agent Design

All agents are separate Container Apps. Communication flows through the Orchestrator — no direct agent-to-agent calls.

| Agent | Container App | Responsibility |
|-------|--------------|----------------|
| **Orchestrator Agent** | `zd-ca-orchestrator-dev-ase` | Routes farmer requests, coordinates responses from specialist agents, aggregates recommendations |
| **Climate Risk Alert Agent** | `zd-ca-climate-dev-ase` | Processes simulated weather/environmental data, generates risk assessments and human-readable alerts with severity |
| **Market Intelligence Agent** | `zd-ca-market-dev-ase` | Guided multi-criteria buyer-seller matching walkthrough, consent-gated buyer info disclosure |
| **A2A Agent Registry** | `zd-ca-registry-dev-ase` | Agent card registration and discovery; enables future agent extensibility |
| **Voice Gateway** | `zd-ca-voicegw-dev-ase` | Bridges Azure Speech ↔ Orchestrator; manages voice sessions |
| **Operations Dashboard** | `zd-ca-dashboard-dev-ase` | Web portal for ops team: health, agents, alerts, conversations, matching, orchestration flows |
| **Data Generator** | `zd-ca-datagen-dev-ase` | Creates realistic simulated data (Container Apps Job) |

### Agent Framework

- **Microsoft Agent Framework** with Azure AI Foundry V2
- LLM reasoning via Foundry Model Router (no pinned model)
- Optional **Agronomic Advisory Agent** slot — architecture supports plugging it in later; orchestrator provides basic remediation without it

### Communication Pattern

```
Farmer Voice → Speech STT → Voice Gateway → Orchestrator
                                                ├→ Climate Agent → LLM + RAG → risk assessment
                                                ├→ Market Agent → LLM + Cosmos DB → matching
                                                └→ (future: Agronomic Agent)
                                            Orchestrator → aggregated response
                                        Voice Gateway → Speech TTS → Farmer
```

---

## 5. Voice Interaction Pipeline

### Real-Time Voice Flow

1. Farmer calls in
2. **Azure AI Speech STT** (Vietnamese) transcribes voice to text
3. **Speaker Verification** authenticates farmer via pre-enrolled voiceprint
   - Fallback: personal information verification (name, DOB, address, phone, government ID)
4. Transcribed text routed through **APIM** → **Voice Gateway** → **Orchestrator Agent**
5. Orchestrator reasons and delegates to specialist agent(s) (Climate, Market)
6. Specialist agents query **LLM** (via Foundry Model Router) and **RAG** (Azure AI Search)
7. Orchestrator aggregates responses
8. **Azure AI Speech TTS** (Vietnamese) converts response to voice
9. Voice response returned to farmer

### Key Design Points

- Pre-enrolled voiceprints stored with farmer profiles in Cosmos DB
- Conversation persistence enables call-back continuity — farmers can resume where they left off
- Latency-sensitive pipeline: each hop adds latency (STT → LLM → TTS); optimize for demo

---

## 6. Data Architecture

### Cosmos DB Containers

Database: `avis-db` (NoSQL API, session consistency, Entra RBAC, local auth disabled)

| Container | Data | Notes |
|-----------|------|-------|
| `farmer-profiles` | Farmer PII, farm location, crop info, voiceprint references | Partition by farmerId |
| `buyer-profiles` | Business info, collection points, crop preferences, pricing schedules | Partition by buyerId |
| `conversations` | Voice conversation history, context for call-back continuity | Partition by farmerId; consider TTL |
| `matching-records` | Farmer-buyer matches, multi-criteria scores, consent state tracking | Partition by farmerId |
| `alert-records` | Climate risk alerts with severity, delivery status | Partition by region/farmerId |
| `agent-registry` | A2A agent cards, capabilities, status | Partition by agentId |

### RAG Knowledge Base

- **Azure AI Search** index: `rice-knowledge`
- Curated subset of FAO/IRRI rice farming documents
- Vector embeddings for semantic search
- Used by Climate and Market agents for grounded recommendations

### Data Generator

Creates realistic simulated data for 10 farmers, multiple buyers, weather, market prices, and crop data. Based on open standards:
- **AGROVOC** taxonomy for crop/agricultural terms
- **GeoJSON** for farm locations
- **ISO 19156/OGC** for observation schemas

### Data Layer Philosophy

Lightweight for MVP — curated CSV/seed files loaded via data generator. No Fabric, OneLake, or medallion architecture.

---

## 7. Authentication and Authorization

### Three Auth Flows

| Flow | Users | Mechanism | Details |
|------|-------|-----------|---------|
| Voice Biometric | Farmers | Azure Speaker Verification | Pre-enrolled voiceprints; fallback to personal info verification |
| B2C | Buyers | Azure AD B2C (free tier) | Social login, email/password |
| Entra ID | Ops Team | Microsoft Entra ID | Dashboard and admin access |

### Service-to-Service Auth

**Managed identity everywhere. No SQL auth, no access keys, no connection strings.**

| Source | Target | Mechanism |
|--------|--------|-----------|
| Container Apps | Cosmos DB | Managed identity + RBAC |
| Container Apps | Key Vault | Managed identity + RBAC |
| Container Apps | AI Search | Managed identity + RBAC |
| Container Apps | AI Foundry / OpenAI | Managed identity + RBAC |
| Container Apps | Speech | Managed identity + RBAC |
| APIM | Container Apps | Managed identity |
| ACR → Container Apps | Image Pull | Managed identity + AcrPull role |

---

## 8. Privacy and Consent Design

### Buyer-Seller Matching — Privacy-by-Design

1. Farmer initiates buyer matching request via voice
2. Market Agent conducts guided multi-criteria walkthrough (price vs. speed vs. distance vs. relationship vs. cost)
3. Agent identifies optimal buyer matches
4. **Buyer information is NOT exposed** until:
   - All conditions are walked through with the farmer
   - **AND** buyer consent is explicitly obtained
5. Consent flow (MVP): simulated `consent-requested` → short delay → `consent-received` with DB record
6. Production design: async SMS-and-wait for real buyer consent

### PII Handling

- Farmer data treated as PII throughout the system
- No conversation log details exposed on ops dashboard
- Voice biometric data handled with appropriate security controls
- Anonymized/aggregated views only on dashboard

---

## 9. Security Configuration

### Per-Service Security

| Service | Security Configuration |
|---------|----------------------|
| Cosmos DB | Entra RBAC only; local auth disabled |
| Key Vault | RBAC mode; soft-delete enabled; purge protection enabled |
| APIM | Managed identity auth to backends |
| Container Apps | Internal ingress when fronted by APIM; system-assigned managed identity |
| ACR | Admin disabled; managed identity pull only |
| AI Search | Managed identity access |
| Storage | Shared key disabled; RBAC only |

### Network Isolation

- **VNet integration** for Container Apps Environment — all agent containers run inside the VNet
- **Private endpoints** for all data services:
  - Cosmos DB
  - Azure AI Search
  - Key Vault
  - Storage Account (AI Hub)
  - Azure Container Registry
- **NSGs** on subnets to restrict traffic flow
- APIM is the sole external entry point; backend services communicate over private network only

### General Security Posture

- TLS 1.2+ everywhere
- Encryption at rest on all services
- No hardcoded credentials, connection strings, or API keys
- API keys are fallback only, loaded from environment variables
- All external input validated at API boundaries
- OWASP Top 10 compliance

### Deferred to Production

- WAF and DDoS protection
- Automated secret rotation

---

## 10. Observability and Monitoring

### Stack

- **OpenTelemetry** standard across all agents and services
- **Application Insights** for APM and distributed tracing
- **Log Analytics** for centralized logging and diagnostics
- Diagnostic settings enabled on all PaaS resources

### Custom Metrics

- Advisory accuracy
- Voice recognition success rate
- Agent response latency
- Conversation and orchestration flow tracing

### Human-in-the-Loop

High-impact climate alerts are flagged for post-review by the ops team (non-blocking). Alerts are surfaced on the Operations Dashboard for review — no automated financial or high-impact decisions.

---

## 11. Operations Dashboard

Web portal for the ops team, authenticated via Microsoft Entra ID.

### Features

| Panel | Data Source | Description |
|-------|-----------|-------------|
| System Health | App Insights / Log Analytics | Service uptime, error rates, latency |
| Agent Registry | Cosmos DB (`agent-registry`) | Active agents, agent cards, capabilities |
| Climate Alerts | Cosmos DB (`alert-records`) | Recent alerts with severity; high-impact flagged for review |
| Active Conversations | Cosmos DB (`conversations`) | Active farmer conversations (no PII detail exposed) |
| Buyer-Seller Matching | Cosmos DB (`matching-records`) | Matching activity, consent states |
| Orchestration Flow | App Insights traces | Real-time visualization of agent orchestration when clicking an active conversation |

---

## 12. Data Flows

### Flow 1: Voice Conversation

```
Farmer → Azure AI Speech (STT, Vietnamese)
       → APIM
       → Voice Gateway (Container App)
       → Orchestrator Agent
       → Climate Agent / Market Agent
       → Foundry Model Router → LLM reasoning
       → Azure AI Search (RAG)
       → Response aggregation
       → Azure AI Speech (TTS, Vietnamese)
       → Farmer
```

### Flow 2: Climate Alert Generation

```
Data Generator → simulated weather data
              → Climate Agent
              → Risk assessment (LLM + RAG)
              → Alert record → Cosmos DB (alert-records)
              → Simulated SMS notification to farmer
              → High-impact alerts flagged on Ops Dashboard
```

### Flow 3: Buyer-Seller Matching

```
Farmer voice request → Orchestrator → Market Agent
    → Guided criteria walkthrough (price/speed/distance/relationship/cost)
    → Match identification (multi-criteria scoring)
    → Consent request → (simulated delay) → Consent received
    → Buyer info disclosed to farmer
    → Matching record → Cosmos DB (matching-records)
```

### Flow 4: Observability

```
All Agents → OpenTelemetry SDK
           → Application Insights
           → Log Analytics
           → Ops Dashboard queries
```

---

## 13. Stamp Deployment Pattern

### Design

Bicep templates are parameterized for stamp-based deployment, enabling multi-region scaling without rearchitecting.

**Parameters:** region, environment, stamp ID

### Structure

- **Shared platform resources** (monitoring, identity) are separate from stamp resources
- Each stamp contains a full set of application resources
- MVP deploys a **single stamp** in Southeast Asia (Singapore)
- Multi-region extensibility is demonstrated by the parameterization, not by deploying multiple stamps

### Naming Convention (Microsoft ALZ)

```
Pattern: {zone_id}-{type}-{service}-{env}-{region_short}
Example: zd-ca-registry-dev-ase
Zones:   zd = app resources, pm = monitoring resources
```

---

## 14. Deployment Stages

Dependency-ordered deployment with explicit inputs/outputs between stages.

### Infrastructure (Stages 1–7)

| Stage | Name | Category | Key Resources |
|-------|------|----------|---------------|
| 1 | Foundation | infra | Resource groups, managed identity, Log Analytics, App Insights, Key Vault |
| 2 | Data Storage | data | Cosmos DB (Serverless), Azure AI Search (Basic) |
| 3 | AI Platform | infra | AI Foundry Hub + Project, AI Speech (S0), AI Hub Storage |
| 4 | Container Registry | infra | ACR (Basic) |
| 5 | API Gateway | infra | APIM (Developer) |
| 6 | Container Apps Environment | infra | Container Apps Environment (Consumption) |
| 7 | Secrets Configuration | integration | Key Vault secrets population |

### Schema (Stages 8–9)

| Stage | Name | Category | Key Resources |
|-------|------|----------|---------------|
| 8 | Cosmos DB Schema | schema | Database `avis-db` + 6 containers |
| 9 | AI Search Index | schema | `rice-knowledge` index |

### Applications (Stages 10–16)

| Stage | Name | Category | Container App |
|-------|------|----------|---------------|
| 10 | Agent Registry | app | `zd-ca-registry-dev-ase` |
| 11 | Climate Risk Agent | app | `zd-ca-climate-dev-ase` |
| 12 | Market Intelligence Agent | app | `zd-ca-market-dev-ase` |
| 13 | Orchestrator Agent | app | `zd-ca-orchestrator-dev-ase` |
| 14 | Voice Gateway | app | `zd-ca-voicegw-dev-ase` |
| 15 | Operations Dashboard | app | `zd-ca-dashboard-dev-ase` |
| 16 | Data Generator | app (job) | `zd-ca-datagen-dev-ase` |

### Configuration & External (Stages 17–19)

| Stage | Name | Category | Deploy Mode |
|-------|------|----------|-------------|
| 17 | APIM API Configuration | integration | Auto — API definitions (ai-api, voice-api, dashboard-api, market-api) |
| 18 | Azure AD B2C | external | Manual — B2C tenant setup, app registration, user flows |
| 19 | Entra ID App Registrations | external | Manual — GitHub OIDC + ops dashboard app registration |

### CI/CD & Docs (Stages 20–21)

| Stage | Name | Category |
|-------|------|----------|
| 20 | CI/CD Pipeline | cicd — GitHub Actions workflows |
| 21 | Documentation | docs |

---

## 15. CI/CD Pipeline

### GitHub Actions Monorepo Strategy

- **Path-based triggers** for infrastructure vs. application code changes
- Three workflow files: `ci.yml`, `deploy-infra.yml`, `deploy-apps.yml`

### Pipeline Flow

```
Code Push → Path-based trigger
          → Lint Bicep / Lint Python
          → Build container images
          → Push to ACR (managed identity)
          → Bicep deployment (stage order)
          → Update Container Apps with new images
```

### Principles

- Environment-specific parameters
- Secrets via GitHub Secrets (subscription ID, tenant ID)
- No hardcoded credentials
- GitHub OIDC federation for Azure auth (set up in Stage 19)

---

## 16. Application Components

### Repository Structure

```
avis-prototype/                     (monorepo root)
├── concept/
│   ├── infra/bicep/                (Bicep IaC — stages 1-7, 17-19)
│   │   ├── stage-1-foundation/
│   │   ├── stage-2-data-storage/
│   │   ├── stage-3-ai-platform/
│   │   ├── stage-4-container-registry/
│   │   ├── stage-5-api-gateway/
│   │   ├── stage-6-container-environment/
│   │   ├── stage-7-secrets-config/
│   │   ├── stage-17-apim-config/
│   │   ├── stage-18-b2c-config/
│   │   └── stage-19-entra-config/
│   ├── db/                         (Schema — stages 8-9)
│   │   ├── cosmos/
│   │   └── search/
│   ├── apps/                       (Applications — stages 10-16)
│   │   ├── stage-10-agent-registry/
│   │   ├── stage-11-climate-agent/
│   │   ├── stage-12-market-agent/
│   │   ├── stage-13-orchestrator/
│   │   ├── stage-14-voice-gateway/
│   │   ├── stage-15-dashboard/
│   │   └── stage-16-data-generator/
│   ├── cicd/                       (Stage 20)
│   └── docs/                       (Stage 21)
├── data/rag/                       (RAG document sources)
├── docs/                           (Project documentation)
└── .github/workflows/              (GitHub Actions)
```

### Technology Stack

- **Language:** Python (all services)
- **Framework:** FastAPI with `create_app()` factory pattern
- **Agent Framework:** Microsoft Agent Framework
- **Config:** Pydantic Settings with `@lru_cache` for singletons
- **Auth:** `DefaultAzureCredential` everywhere
- **Telemetry:** OpenTelemetry SDK
- **Conventions:** `from __future__ import annotations`, type hints, snake_case, Pydantic models with camelCase aliases

---

## 17. Cost Estimate

### MVP / Prototype Scale

| Service | Tier | Estimated Monthly Cost |
|---------|------|----------------------|
| Container Apps | Consumption (6-7 apps, single replica) | ~$5-15 |
| API Management | Developer | ~$150 |
| AI Foundry V2 | Basic | ~$0 (platform) |
| LLM usage (via Model Router) | Pay-per-token | ~$10-30 (demo usage) |
| AI Speech | S0 (pay-per-transaction) | ~$5-15 |
| AI Search | Basic | ~$75 |
| Cosmos DB | Serverless | ~$5-10 |
| ACR | Basic | ~$5 |
| Key Vault | Standard | ~$1 |
| Log Analytics | PerGB2018 | ~$5-10 |
| App Insights | — | Included with Log Analytics |
| B2C | Free | $0 |
| Storage (AI Hub) | Standard_LRS | ~$1 |
| VNet + Private Endpoints | — (5-6 endpoints) | ~$35-55 |
| **Total estimate** | | **~$295-365/month** |

> APIM Developer tier and private endpoints are the main cost drivers. Production would require capacity planning and potentially reserved instances.

---

## 18. Prototype Shortcuts vs. Production

| Area | MVP Shortcut | Production Target |
|------|-------------|-------------------|
| Data | Simulated via data generator | Real weather APIs, market feeds, satellite imagery |
| SMS | Mocked/simulated via console | Azure Communication Services or Twilio |
| Network | VNet + private endpoints included | Add WAF, DDoS Protection, NSG hardening |
| Security | No WAF/DDoS | Azure WAF, DDoS Protection |
| Scale | Single replica per container | Auto-scaling rules per container |
| Region | Single stamp (Southeast Asia) | Multi-region stamp deployment |
| Consent | Simulated with short delay | Async SMS-and-wait |
| Registration | Pre-seeded farmer/buyer profiles | Self-registration + onboarding flows |
| Secret rotation | Manual | Automated rotation |
| Load testing | None | Full load testing suite |
| B2C | Free tier | Paid tier with custom policies |
| Data seeding | Manual via data generator | Automated ingestion pipelines |

---

## 19. Production Backlog

### P1 — Security

- ~~Private endpoints for all data services~~ ✅ Included in MVP
- ~~VNet integration for Container Apps~~ ✅ Included in MVP
- Azure WAF on APIM
- DDoS Protection

### P2 — Reliability

- Multi-region stamp deployment with data sovereignty controls
- Geo-redundant Cosmos DB with multi-region writes
- Backup policies for all stateful services
- Auto-scaling rules for Container Apps

### P3 — Operations

- Automated secret rotation
- Comprehensive alerting rules and operational runbooks
- Real SMS delivery via Azure Communication Services
- Real data source integrations (weather services, satellite imagery, market price feeds, government advisories, IoT sensors)
- Additional language validation and testing
- AI Foundry built-in evaluation for groundedness and relevance metrics

### P4 — Governance

- Azure Policy assignments
- Cost governance (budgets, alerts, reserved instances)
- Compliance documentation
- Domain ontology and semantic models
- Additional crops beyond rice

### Deferred Agents

- Agronomic Advisory Agent
- Financial Access Agent
- Farmer & Cooperative Coordination Agent

### Deferred Channels

- Real SMS/voice outbound via communication services
- Village noticeboard and kiosk delivery channels
- Farmer self-registration and onboarding flow

---

## 20. Open Items and Risks

### Open Items

| # | Item | Status |
|---|------|--------|
| 1 | GPT-4o availability in Southeast Asia (Singapore) | Partially resolved — Model Router falls back automatically; verify minimum capabilities |
| 2 | Azure AI Speech Vietnamese quality (STT + TTS) | Needs validation |
| 3 | Azure Speaker Verification for Vietnamese | Needs validation |
| 4 | Buyer-seller matching algorithm selection | TOPSIS, weighted scoring, or Pareto-optimal — TBD |
| 5 | Open data standard definitions per entity | AGROVOC, GeoJSON, ISO 19156 — need exact schemas |
| 6 | FAO/IRRI document curation for RAG | Content task — competes for developer time |
| 7 | Buyer matching criteria and trade-off dimensions | Exact set TBD |
| 8 | Azure AD B2C free tier sufficiency | Needs validation |

### Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| Solo developer, 4-week deadline | High | Agronomic agent optional; SMS mocked; data simulated |
| Vietnamese voice quality (Speech + Speaker Verification) | Medium | Test early; English fallback available |
| LLM regional availability | Medium | Foundry Model Router auto-fallback; cross-region deployment if needed |
| Real-time voice latency chain | Medium | Pre-record backup demo video; optimize pipeline |
| APIM Developer tier deploy time (30-45 min) | Low | Factor into CI/CD timing |
| AI Foundry V2 maturity | Medium | Budget time for exploration; less community documentation |
| Prototype complexity vs. rubric scoring depth | Medium | Scope discipline — breadth vs. depth trade-off |
| RAG quality without curated documents | Medium | Prioritize document curation early |
| B2C configuration complexity | Low | Validate early whether free tier suffices |

---

## 21. AMA Rubric Alignment

| Category | Architecture Features |
|----------|---------------------|
| **Design** | Stamp deployment pattern, modular agent architecture, privacy-by-design, extensible registry |
| **Development** | CI/CD with GitHub Actions, monorepo with path-based triggers, containerized services, Bicep IaC |
| **AI Integration** | Multi-agent reasoning, RAG-grounded recommendations, Foundry Model Router, voice-first interface |
| **Agentic Behavior** | Orchestrator routing, autonomous agent reasoning, A2A agent registry, specialist agent collaboration |
| **Monitoring** | OpenTelemetry distributed tracing, Application Insights APM, ops dashboard with real-time orchestration flow |
| **Security** | Three auth flows (voice biometric, B2C, Entra ID), RBAC everywhere, managed identity, consent-gated data, no hardcoded secrets |
| **Architecture Features** | Extensibility (plug-in agents), stamp deployment (multi-region ready), open standards (AGROVOC, GeoJSON), ethical AI (human-in-the-loop) |
| **Presentation** | Live voice demo in Vietnamese, ops dashboard visualization, real-time orchestration tracing |

---

## Constraints

- Solo developer building everything
- Deadline: May 1, 2026
- Microsoft technology-first (Azure, AI Foundry V2, Entra ID, Bicep)
- Informational insights only — no financial transactions
- Simulated data only — no real integrations
- Rice crop only for MVP
- Vietnamese language for demo; architecture supports multilingual
- Monorepo with path-based GitHub Actions triggers
- Single Azure region: Southeast Asia (Singapore)
