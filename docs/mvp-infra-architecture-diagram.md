# AVIS Infrastructure Architecture — As-Code Diagram

> Auto-generated from `infra/` Bicep source on 2026-04-12.
> Purpose: Reflect **exactly** what the code deploys, to spot gaps and incomplete config.

## Deployment Model

```
Scope: Subscription-level deployment (main.bicep)
Region: southeastasia
Naming: {zone_id}-{type}-{service}-{env}-{region_short}
```

```mermaid
flowchart TB
    subgraph SUBSCRIPTION["Azure Subscription — az deployment sub create"]
        direction TB
        MAIN["main.bicep<br/>(Stamp Orchestrator)"]

        MAIN -->|"Stage 1"| S1
        MAIN -->|"Stage 2"| S2
        MAIN -->|"Stage 3"| S3
        MAIN -->|"Stage 4"| S4

        S2 -.->|depends on| S1
        S3 -.->|depends on| S1
        S4 -.->|depends on| S1
        S4 -.->|depends on| S3

        subgraph S1["Stage 1: Foundation"]
            direction TB
            subgraph RG_ZD["RG: zd-rg-avis-dev-sea"]
                ID_DEPLOY["User MI: zd-id-avis-dev-sea<br/>(Deployment Identity)"]
                ID_ACR["User MI: zd-id-acrpull-dev-sea<br/>(ACR Pull Identity)"]
                KV["Key Vault: zd-kv-avis-dev-sea<br/>RBAC mode · Soft-delete · Purge protection<br/>Diagnostics → Log Analytics"]
            end
            subgraph RG_PM["RG: pm-rg-avis-dev-sea"]
                LA["Log Analytics: pm-log-avis-dev-sea<br/>PerGB2018 · 30d retention · 1GB/day cap"]
                AI["App Insights: pm-appi-avis-dev-sea<br/>Workspace-based · OpenTelemetry"]
            end
        end

        subgraph S2["Stage 2: Data Layer"]
            direction TB
            subgraph DATA_RES["Resources (in zd-rg-avis-dev-sea)"]
                COSMOS["Cosmos DB: zd-cosmos-avis-dev-sea<br/>NoSQL · Serverless · disableLocalAuth<br/>DB: avis-db · 6 containers"]
                STORAGE["Storage: zdstavisdevsea<br/>StorageV2 · LRS · No shared key<br/>Double encryption · Soft delete<br/>Containers: rag-documents, seed-data"]
                SEARCH["AI Search: zd-srch-avis-dev-sea<br/>Basic SKU · 1 replica · 1 partition<br/>disableLocalAuth · System MI<br/>Semantic search: DISABLED"]
            end
            subgraph DATA_DIAG["Diagnostics"]
                DIAG_COSMOS["Cosmos DB → Log Analytics<br/>DataPlane, Query, PartitionKey, ControlPlane"]
                DIAG_STORAGE["Storage → Log Analytics<br/>Blob/Table/Queue/File R/W/D + Metrics"]
            end
        end

        subgraph S3["Stage 3: AI Services"]
            direction TB
            subgraph AI_RES["Resources (in zd-rg-avis-dev-sea)"]
                FOUNDRY["AI Foundry V2: zd-ais-avis-dev-sea<br/>AIServices kind · S0 · System MI<br/>disableLocalAuth<br/>Diagnostics → Log Analytics"]
                GPT["Model: gpt-4.1<br/>GlobalStandard · cap=10<br/>v2025-04-14"]
                EMB["Model: text-embedding-3-large<br/>Standard (regional) · cap=120<br/>v1 · 3072 dims"]
            end
            FOUNDRY --- GPT
            FOUNDRY --- EMB
        end

        subgraph S4["Stage 4: Compute Layer"]
            direction TB
            subgraph COMPUTE_RES["Resources (in zd-rg-avis-dev-sea)"]
                ACR["ACR: zdacravisdevsea<br/>Basic SKU · No admin · System MI<br/>Diagnostics → Log Analytics"]
                CAE["CA Environment: zd-cae-avis-prototype-dev-sea<br/>Consumption plan · Logs → Log Analytics"]
                CA_ORCH["CA: zd-ca-orchestrator-dev-sea<br/>Internal ingress · 0.5 CPU · 1Gi<br/>System MI + ACR Pull MI"]
                CA_CLIMATE["CA: zd-ca-climate-dev-sea<br/>Internal ingress · 0.5 CPU · 1Gi<br/>System MI + ACR Pull MI"]
                CA_MARKET["CA: zd-ca-market-dev-sea<br/>Internal ingress · 0.5 CPU · 1Gi<br/>System MI + ACR Pull MI"]
                CA_DASH["CA: zd-ca-dashboard-dev-sea<br/>EXTERNAL ingress · 0.5 CPU · 1Gi<br/>System MI + ACR Pull MI"]
                APIM["APIM: zd-apim-gateway-dev-sea<br/>Developer SKU · 1 unit · System MI<br/>TLS 1.2+ only · Diagnostics → Log Analytics"]
            end
            CAE --- CA_ORCH
            CAE --- CA_CLIMATE
            CAE --- CA_MARKET
            CAE --- CA_DASH
        end
    end
```

## Azure Runtime Architecture

> How services connect at runtime — data flows, network boundaries, and identity relationships
> as defined in the Bicep code. Dashed lines (⚠️) indicate connections that are **implied by
> the RBAC grants but have no env-var / config wiring in the current code**.

```mermaid
flowchart TB
    %% ── External Entry Points ──
    FARMER(["👨‍🌾 Farmer / End User<br/>(Browser or Mobile)"])
    CICD(["⚙️ CI/CD Pipeline<br/>(GitHub Actions)"])

    FARMER -->|"HTTPS"| APIM
    FARMER -->|"HTTPS (direct)"| DASH

    %% ── Resource Group: zd-rg-avis-dev-sea ──
    subgraph RG_ZD["Resource Group: zd-rg-avis-dev-sea  (southeastasia)"]
        direction TB

        %% ── API Gateway ──
        APIM["🔀 API Management<br/>zd-apim-gateway-dev-sea<br/>Developer SKU · TLS 1.2+<br/>⚠️ No APIs/backends configured"]

        %% ── Container Apps Environment ──
        subgraph CAE["Container Apps Environment: zd-cae-avis-prototype-dev-sea<br/>Consumption Plan"]
            direction LR
            ORCH["🤖 Orchestrator Agent<br/>zd-ca-orchestrator-dev-sea<br/>Internal ingress :80<br/>0.5 CPU · 1Gi"]
            CLIMATE["🌦️ Climate Agent<br/>zd-ca-climate-dev-sea<br/>Internal ingress :80<br/>0.5 CPU · 1Gi"]
            MARKET["📊 Market Agent<br/>zd-ca-market-dev-sea<br/>Internal ingress :80<br/>0.5 CPU · 1Gi"]
            DASH["📋 Ops Dashboard<br/>zd-ca-dashboard-dev-sea<br/>External ingress :80<br/>0.5 CPU · 1Gi"]
        end

        %% ── Agent Orchestration (implied, not wired) ──
        APIM -.->|"⚠️ no backend<br/>configured"| ORCH
        ORCH -.->|"⚠️ no env-var<br/>for FQDN"| CLIMATE
        ORCH -.->|"⚠️ no env-var<br/>for FQDN"| MARKET

        %% ── Data Stores ──
        subgraph DATA_STORES["Data Layer"]
            COSMOS[("🗄️ Cosmos DB<br/>zd-cosmos-avis-dev-sea<br/>NoSQL · Serverless<br/>avis-db (6 containers)<br/>Entra RBAC only")]
            STORAGE[("📦 Storage Account<br/>zdstavisdevsea<br/>StorageV2 · LRS<br/>rag-documents · seed-data<br/>No shared key")]
            SEARCH["🔍 AI Search<br/>zd-srch-avis-dev-sea<br/>Basic · 1 replica<br/>Entra RBAC only<br/>System MI"]
        end

        %% ── AI Services ──
        subgraph AI_SVC["AI Services"]
            FOUNDRY["🧠 AI Foundry V2<br/>zd-ais-avis-dev-sea<br/>AIServices kind · S0<br/>Entra RBAC only"]
            GPT41["gpt-4.1<br/>GlobalStandard · cap 10"]
            EMBED["text-embedding-3-large<br/>Standard · cap 120"]
            FOUNDRY --- GPT41
            FOUNDRY --- EMBED
        end

        %% ── Container Registry ──
        ACR["📦 ACR<br/>zdacravisdevsea<br/>Basic · No admin"]

        %% ── Secrets ──
        KV["🔐 Key Vault<br/>zd-kv-avis-dev-sea<br/>RBAC mode<br/>purge-protected"]

        %% ── Runtime Data Flows (RBAC-backed) ──
        ORCH -->|"Cosmos Data Contributor"| COSMOS
        CLIMATE -->|"Cosmos Data Contributor"| COSMOS
        MARKET -->|"Cosmos Data Contributor"| COSMOS
        DASH -->|"Cosmos Data Reader"| COSMOS

        ORCH -->|"Cognitive Services User"| FOUNDRY
        CLIMATE -->|"Cognitive Services User"| FOUNDRY
        MARKET -->|"Cognitive Services User"| FOUNDRY

        CLIMATE -->|"Search Index<br/>Data Reader"| SEARCH
        MARKET -->|"Search Index<br/>Data Reader"| SEARCH

        ORCH -->|"KV Secrets User"| KV
        CLIMATE -->|"KV Secrets User"| KV
        MARKET -->|"KV Secrets User"| KV
        DASH -->|"KV Secrets User"| KV

        SEARCH -->|"Blob Data Reader<br/>(indexer)"| STORAGE
        SEARCH -.->|"⚠️ Cognitive Svc User<br/>not wired (searchPrincipalId empty)"| FOUNDRY

        %% ── Image Pull ──
        CICD -->|"docker push"| ACR
        ACR -.->|"AcrPull<br/>(via shared User MI)"| CAE
    end

    %% ── Resource Group: pm-rg-avis-dev-sea ──
    subgraph RG_PM["Resource Group: pm-rg-avis-dev-sea  (Monitoring)"]
        direction LR
        LA["📊 Log Analytics<br/>pm-log-avis-dev-sea<br/>30d retention · 1GB/day"]
        APPINS["📈 App Insights<br/>pm-appi-avis-dev-sea<br/>Workspace-based<br/>OpenTelemetry"]
        LA --- APPINS
    end

    %% ── Observability Flows ──
    ORCH -->|"Metrics Publisher"| APPINS
    CLIMATE -->|"Metrics Publisher"| APPINS
    MARKET -->|"Metrics Publisher"| APPINS
    DASH -->|"Metrics Publisher"| APPINS

    COSMOS -.->|"diagnostics"| LA
    STORAGE -.->|"diagnostics"| LA
    KV -.->|"diagnostics"| LA
    FOUNDRY -.->|"diagnostics"| LA
    ACR -.->|"diagnostics"| LA
    APIM -.->|"diagnostics"| LA
    CAE -.->|"diagnostics"| LA
    SEARCH -.->|"⚠️ NO diagnostics<br/>configured"| LA

    %% ── Styles ──
    style FARMER fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20
    style CICD fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    style RG_ZD fill:#fff3e0,stroke:#e65100
    style RG_PM fill:#f3e5f5,stroke:#6a1b9a
    style CAE fill:#e8eaf6,stroke:#283593
    style DATA_STORES fill:#fce4ec,stroke:#b71c1c
    style AI_SVC fill:#e0f2f1,stroke:#004d40
```

### Legend

| Symbol | Meaning |
|--------|---------|
| Solid arrow (`→`) | Connection backed by RBAC assignment in code |
| Dashed arrow (`⚠️ -.->`) | Expected/needed connection that is **missing config** (no env vars, no backend, or empty principal ID) |
| 🔐 Entra RBAC only | `disableLocalAuth: true` — no keys/connection strings, all access via managed identity |

### Network Topology Summary

```
┌─────────────────────────────────────────────────────────────┐
│  Internet                                                   │
│    │                                                        │
│    ├── HTTPS ──→ APIM (public endpoint, ⚠️ no backends)     │
│    └── HTTPS ──→ Dashboard CA (external ingress)            │
│                                                             │
│  Container Apps Environment (internal mesh)                  │
│    ├── Orchestrator CA (internal)                            │
│    ├── Climate CA (internal)                                 │
│    └── Market CA (internal)                                  │
│                                                             │
│  All PaaS resources: publicNetworkAccess = Enabled           │
│  No VNet, no private endpoints (P1 backlog)                  │
│  No NSGs, no UDRs                                           │
└─────────────────────────────────────────────────────────────┘
```

## Cosmos DB Data Model (6 Containers)

```mermaid
erDiagram
    AVIS_DB {
        string db "avis-db"
    }
    FARMER_PROFILES {
        string partitionKey "/farmerId"
        string purpose "Farmer profiles, crop history, location"
    }
    BUYER_PROFILES {
        string partitionKey "/buyerId"
        string purpose "Buyer profiles, purchase requirements"
    }
    CONVERSATIONS {
        string partitionKey "/farmerId"
        int TTL "30 days (2592000s)"
        string purpose "Chat history farmer↔agents/buyers"
    }
    MATCHING_RECORDS {
        string partitionKey "/matchId"
        string purpose "Farmer-buyer matching results"
    }
    ALERT_RECORDS {
        string partitionKey "/regionId"
        int TTL "7 days (604800s)"
        string purpose "Climate and market alerts"
    }
    AGENT_REGISTRY {
        string partitionKey "/agentId"
        string purpose "A2A agent capability registry"
    }

    AVIS_DB ||--o{ FARMER_PROFILES : contains
    AVIS_DB ||--o{ BUYER_PROFILES : contains
    AVIS_DB ||--o{ CONVERSATIONS : contains
    AVIS_DB ||--o{ MATCHING_RECORDS : contains
    AVIS_DB ||--o{ ALERT_RECORDS : contains
    AVIS_DB ||--o{ AGENT_REGISTRY : contains
```

## RBAC Assignment Matrix

```mermaid
flowchart LR
    subgraph IDENTITIES["Identities"]
        DEPLOYER["Deployer<br/>(User/SP)"]
        MI_DEPLOY["Deployment MI"]
        MI_ACR["ACR Pull MI"]
        MI_ORCH["Orchestrator MI"]
        MI_CLIMATE["Climate MI"]
        MI_MARKET["Market MI"]
        MI_DASH["Dashboard MI"]
        MI_APIM["APIM MI"]
        MI_SEARCH["AI Search MI"]
    end

    subgraph TARGETS["Target Resources"]
        T_KV["Key Vault"]
        T_COSMOS["Cosmos DB"]
        T_STORAGE["Storage"]
        T_ACR["ACR"]
        T_FOUNDRY["AI Foundry V2"]
        T_SEARCH["AI Search"]
        T_APPINS["App Insights"]
    end

    DEPLOYER -->|"KV Secrets Officer"| T_KV
    DEPLOYER -->|"Blob Data Contributor"| T_STORAGE
    MI_DEPLOY -->|"KV Secrets User"| T_KV
    MI_DEPLOY -->|"Blob Data Reader"| T_STORAGE
    MI_DEPLOY -->|"Cosmos Data Contributor"| T_COSMOS
    MI_ACR -->|"AcrPull"| T_ACR

    MI_ORCH -->|"Cosmos Data Contributor"| T_COSMOS
    MI_ORCH -->|"KV Secrets User"| T_KV
    MI_ORCH -->|"Cognitive Services User"| T_FOUNDRY
    MI_ORCH -->|"Metrics Publisher"| T_APPINS

    MI_CLIMATE -->|"Cosmos Data Contributor"| T_COSMOS
    MI_CLIMATE -->|"KV Secrets User"| T_KV
    MI_CLIMATE -->|"Cognitive Services User"| T_FOUNDRY
    MI_CLIMATE -->|"Search Index Data Reader"| T_SEARCH
    MI_CLIMATE -->|"Metrics Publisher"| T_APPINS

    MI_MARKET -->|"Cosmos Data Contributor"| T_COSMOS
    MI_MARKET -->|"KV Secrets User"| T_KV
    MI_MARKET -->|"Cognitive Services User"| T_FOUNDRY
    MI_MARKET -->|"Search Index Data Reader"| T_SEARCH
    MI_MARKET -->|"Metrics Publisher"| T_APPINS

    MI_DASH -->|"Cosmos Data Reader"| T_COSMOS
    MI_DASH -->|"KV Secrets User"| T_KV
    MI_DASH -->|"Metrics Publisher"| T_APPINS

    MI_APIM -->|"Cognitive Services User"| T_FOUNDRY

    MI_SEARCH -->|"Blob Data Reader"| T_STORAGE
    MI_SEARCH -->|"Cognitive Services User"| T_FOUNDRY
```

## Diagnostics Coverage Map

| Resource | Diagnostics → Log Analytics | Status |
|----------|---------------------------|--------|
| Key Vault | Audit + allLogs + AllMetrics | ✅ Configured |
| Cosmos DB | DataPlane, Query, PartitionKey, ControlPlane + Requests | ✅ Configured |
| Storage Account | Transaction metrics (account-level) | ✅ Configured |
| Storage Blob/Table/Queue/File | StorageRead/Write/Delete + Transaction | ✅ Configured |
| AI Foundry V2 | Audit + RequestResponse + AllMetrics | ✅ Configured |
| ACR | allLogs + AllMetrics | ✅ Configured |
| CA Environment | allLogs + AllMetrics | ✅ Configured |
| APIM | allLogs + AllMetrics | ✅ Configured |
| **AI Search** | **NONE** | ❌ **Missing** |
| **Container Apps (x4)** | Via CA Environment only | ⚠️ No per-app diagnostics |

---

## Gaps, Missing Configurations & Issues

### 🔴 Critical / Deployment Blockers

| # | Issue | Location | Impact |
|---|-------|----------|--------|
| 1 | **Duplicate RBAC assignments (Cosmos DB)** — Stage 2 (`data/rbac-cosmosdb.bicep`) assigns Cosmos RBAC conditionally; Stage 4 (`compute/rbac-cosmosdb.bicep`) assigns **the same roles unconditionally**. When Container App principal IDs are populated in a re-deploy, both modules execute → duplicate `sqlRoleAssignments` with different GUIDs (different modules use different `guid()` seeds). | `data/rbac-cosmosdb.bicep` vs `compute/rbac-cosmosdb.bicep` | Deployment may fail with duplicate role assignment conflicts |
| 2 | **Duplicate RBAC assignments (AI Foundry)** — Stage 3 (`ai-services/rbac-foundry.bicep`) assigns Cognitive Services User per-principal conditionally; Stage 4 (`compute/rbac-foundry.bicep`) assigns the same role in a loop. Both create separate `guid()` seeds → duplicate assignments. | `ai-services/rbac-foundry.bicep` × individual vs `compute/rbac-foundry.bicep` × loop | Same duplicate conflict risk |
| 3 | **`searchPrincipalId` never auto-wired** — `main.bicep` passes `searchPrincipalId` to Stage 3, but it's always empty (`param searchPrincipalId string = ''`). Stage 2 outputs `data.outputs.searchServicePrincipalId` but this is never fed back to Stage 3. The AI Search MI → Foundry RBAC in Stage 3 never executes. | `main.bicep` line ~127 (param) vs `ai-services.bicep` RBAC | AI Search cannot call Foundry for embedding vectorization |
| 4 | **`openAiAccountName` ordering problem** — Stage 2 (Data) tries to assign Search MI → Foundry RBAC, but Foundry isn't deployed until Stage 3. The param `openAiAccountName` is empty by default → the conditional RBAC is skipped. On re-deploy with the name filled, it works, but **first deploy never wires this**. | `data/rbac-search.bicep` + `main.bicepparam` | RAG vectorization pipeline broken on first deploy |

### 🟡 Incomplete Configuration

| # | Issue | Location | Impact |
|---|-------|----------|--------|
| 5 | **AI Search has no diagnostic settings** — All other PaaS resources have diagnostics, but AI Search is missing. No `diagnostics-search.bicep`. | `data/` stage | No operational visibility into search queries, latency, throttling |
| 6 | **Container Apps have zero environment variables** — All 4 apps pass `environmentVariables: []`. No Cosmos endpoint, AI Search endpoint, Foundry endpoint, App Insights connection string, or Key Vault URI configured. | `compute/compute.bicep` (all 4 CA modules) | Apps cannot connect to any backend service at runtime |
| 7 | **Container Apps health probes disabled** — All apps have `enableLivenessProbe: false` and `enableReadinessProbe: false`. Acceptable for MCR placeholder, but no toggle for real deployment. | `compute/compute.bicep` | No health monitoring when real apps deploy |
| 8 | **APIM has no API definitions** — APIM is deployed as an empty shell. No APIs, products, policies, backends, or subscriptions configured. No routes to Container Apps or Foundry. | `compute/apim.bicep` | APIM gateway URL returns nothing useful |
| 9 | **Container Apps have no scaling rules** — All set to `minReplicas: 1, maxReplicas: 1` with no HTTP/custom scaling rules. | `compute/compute.bicep` | No auto-scaling; fixed cost regardless of load |
| 10 | **Semantic search disabled on AI Search** — Hardcoded `semanticSearch: 'disabled'` due to Basic SKU. Semantic ranking is not usable. | `data/search.bicep` | RAG quality limited to keyword/vector only |
| 11 | **`platform/` module folder is empty** — Referenced in the project structure but contains nothing. | `infra/modules/platform/` | No platform-level resources (cross-stamp monitoring, etc.) |
| 12 | **No Container App-level managed identity → Storage RBAC** — No Container App has Blob Data Reader for direct storage access. Only the shared Deployment MI and Search MI have storage roles. | `compute/` stage | Apps cannot directly read from blob storage |

### 🟢 Noted / By-Design (Prototype)

| # | Item | Notes |
|---|------|-------|
| 13 | Public network access enabled on all resources | Documented as P1 backlog for private endpoints |
| 14 | No VNET integration | APIM `virtualNetworkType: 'None'`, no subnet references |
| 15 | Log Analytics shared key passed as `@secure()` output | Required for CA Environment; no MI alternative available |
| 16 | Placeholder MCR image on all Container Apps | Real images deployed via `deploy-apps.yml` CI/CD |
| 17 | GPT-4.1 capacity = 10 TPM (GlobalStandard) | Very low for prod; fine for prototype |
| 18 | APIM Developer SKU (1 unit) | Non-HA, non-SLA — prototype only |
| 19 | Cosmos DB Serverless mode | No provisioned throughput — pay-per-request |
| 20 | Dashboard is the only externally accessible Container App | Other 3 are internal ingress only |

### 🔵 Architectural Observations

| # | Observation |
|---|-------------|
| 21 | **Two-pass RBAC model**: Stages 2/3 have conditional RBAC for Container App identities (empty on first deploy). Stage 4 has its own unconditional RBAC. This creates the duplicate issue in #1/#2. Consider: remove Container App RBAC from Stages 2/3 entirely, let Stage 4 own all runtime RBAC. |
| 22 | **Orchestrator has no AI Search access** — Only Climate and Market agents get `Search Index Data Reader`. If the Orchestrator needs RAG context, it must go through sub-agents. |
| 23 | **Dashboard has no Foundry access** — Dashboard MI is not assigned `Cognitive Services User`. If the dashboard needs to call LLMs directly, this role is missing. |
| 24 | **No Orchestrator → Container App communication config** — No service discovery config (FQDNs, internal URLs) in environment variables. Orchestrator cannot call Climate/Market agents. |
| 25 | **CI/CD workflows exist** (`deploy-infra.yml`, `deploy-apps.yml`, `ci.yml`) — deployment pipeline appears in place but not reviewed here. |

## File Inventory

```
infra/
├── main.bicep                              # Subscription-scoped orchestrator (4 stages)
├── main.bicepparam                         # Default dev/southeastasia parameters
└── modules/
    ├── platform/                            # ⚠️ EMPTY — no platform modules
    └── stamp/
        ├── foundation/
        │   ├── foundation.bicep             # Stage 1 orchestrator (subscription scope)
        │   ├── identity.bicep               # 2× User-Assigned Managed Identities
        │   ├── keyvault.bicep               # Key Vault + diagnostics
        │   ├── monitoring.bicep             # Log Analytics + App Insights
        │   ├── rbac-keyvault.bicep          # Reusable KV role assignment
        │   └── modules/                     # ⚠️ EMPTY
        ├── data/
        │   ├── data.bicep                   # Stage 2 orchestrator
        │   ├── cosmosdb.bicep               # Cosmos DB + 6 containers
        │   ├── storage.bicep                # Storage account + blob containers
        │   ├── search.bicep                 # AI Search (Basic, RBAC-only)
        │   ├── rbac.bicep                   # Storage RBAC (App MI + Deployer)
        │   ├── rbac-cosmosdb.bicep          # Cosmos RBAC (conditional)
        │   ├── rbac-search.bicep            # Search RBAC (Search MI → Storage/Foundry, Agents → Search)
        │   ├── diagnostics.bicep            # Storage diagnostics (all 4 sub-services)
        │   ├── diagnostics-cosmosdb.bicep   # Cosmos DB diagnostics
        │   └── modules/                     # ⚠️ EMPTY
        ├── ai-services/
        │   ├── ai-services.bicep            # Stage 3 orchestrator
        │   ├── foundry.bicep                # AI Foundry V2 + GPT-4.1 + embedding + diagnostics
        │   ├── rbac-foundry.bicep           # Reusable Foundry role assignment (single principal)
        │   └── modules/                     # ⚠️ EMPTY
        └── compute/
            ├── compute.bicep                # Stage 4 orchestrator
            ├── acr.bicep                    # ACR (Basic, no admin) + diagnostics
            ├── container-apps-environment.bicep  # CA Environment (Consumption) + diagnostics
            ├── container-app.bicep          # Reusable Container App module
            ├── apim.bicep                   # APIM (Developer SKU) + diagnostics
            ├── rbac-acr.bicep               # ACR Pull MI → AcrPull
            ├── rbac-cosmosdb.bicep          # ⚠️ DUPLICATE: CAs → Cosmos (unconditional)
            ├── rbac-keyvault.bicep           # CAs → KV Secrets User
            ├── rbac-foundry.bicep           # ⚠️ DUPLICATE: CAs+APIM → Cognitive Services User
            ├── rbac-search.bicep            # Climate+Market → Search Index Data Reader
            ├── rbac-appinsights.bicep       # CAs → Monitoring Metrics Publisher
            └── README.md                    # Deployment verification guide
```
