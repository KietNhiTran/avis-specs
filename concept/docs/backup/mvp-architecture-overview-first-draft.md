# AVIS Asia — Architecture Overview

> Simplified architecture diagram for presentation purposes.
> For full resource-level detail, see [ARCHITECTURE.md](../concept/docs/ARCHITECTURE.md).

```mermaid
graph TB
    %% ── USERS ──
    Farmer["🧑‍🌾 Farmer<br/>(Voice Call)"]
    Buyer["🏪 Buyer<br/>(Portal)"]
    Ops["👩‍💻 Ops Team<br/>(Dashboard)"]

    %% ── AUTHENTICATION ──
    Auth["🔐 Authentication<br/>Speaker Verification · B2C · Entra ID"]

    %% ── VOICE PIPELINE ──
    subgraph Voice["Voice Pipeline"]
        STT["Speech-to-Text<br/>(Vietnamese)"]
        TTS["Text-to-Speech<br/>(Vietnamese)"]
    end

    %% ── API GATEWAY ──
    APIM["Azure API Management<br/>(Unified Gateway)"]

    %% ── AGENT LAYER ──
    subgraph Agents["Agent Layer (Container Apps)"]
        VGW["Voice Gateway"]
        Orch["Orchestrator Agent"]
        Climate["Climate Agent"]
        Market["Market Agent"]
        Registry["Agent Registry"]
        Dash["Dashboard"]
    end

    %% ── AI PLATFORM ──
    AI["Azure AI Foundry V2<br/>(LLM Reasoning · Evaluation)"]

    %% ── DATA LAYER ──
    subgraph Data["Data Layer"]
        Cosmos["Azure Cosmos DB<br/>(7 Containers · Serverless)"]
        Search["Azure AI Search<br/>(RAG Knowledge Base)"]
    end

    %% ── SUPPORTING SERVICES ──
    subgraph Support["Supporting Services"]
        KV["Key Vault"]
        MI["Managed Identity"]
        Monitor["App Insights ·<br/>Log Analytics"]
    end

    %% ── CI/CD ──
    CICD["GitHub Actions → ACR"]

    %% ── CONNECTIONS ──
    Farmer -->|"Voice call"| Auth
    Buyer -->|"Portal login"| Auth
    Ops -->|"Dashboard login"| Auth

    Auth --> STT
    STT --> APIM
    APIM --> VGW
    VGW --> Orch
    Orch --> Climate
    Orch --> Market
    Orch <--> Registry
    Orch -->|"Response"| VGW
    VGW --> TTS
    TTS -->|"Voice reply"| Farmer

    APIM --> Dash
    Ops --> APIM

    Orch -->|"LLM calls"| AI
    Climate -->|"LLM calls"| AI
    Market -->|"LLM calls"| AI

    Climate --> Cosmos
    Market --> Cosmos
    Orch --> Cosmos
    Dash -->|"Read-only"| Cosmos

    Orch --> Search
    Climate --> Search
    Market --> Search

    MI -.->|"RBAC"| Cosmos
    MI -.->|"RBAC"| Search
    MI -.->|"RBAC"| AI
    MI -.->|"RBAC"| KV

    Monitor -.-> Agents
    CICD -.->|"Deploy"| Agents

    %% ── STYLING ──
    classDef user fill:#E8F5E9,stroke:#2E7D32,stroke-width:2px,color:#1B5E20
    classDef auth fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C
    classDef voice fill:#E3F2FD,stroke:#1565C0,stroke-width:2px,color:#0D47A1
    classDef gateway fill:#F3E5F5,stroke:#6A1B9A,stroke-width:2px,color:#4A148C
    classDef agent fill:#E8EAF6,stroke:#283593,stroke-width:2px,color:#1A237E
    classDef ai fill:#FCE4EC,stroke:#AD1457,stroke-width:2px,color:#880E4F
    classDef data fill:#FFF8E1,stroke:#F57F17,stroke-width:2px,color:#E65100
    classDef support fill:#EFEBE9,stroke:#4E342E,stroke-width:2px,color:#3E2723
    classDef cicd fill:#F1F8E9,stroke:#558B2F,stroke-width:2px,color:#33691E

    class Farmer,Buyer,Ops user
    class Auth auth
    class STT,TTS voice
    class APIM gateway
    class VGW,Orch,Climate,Market,Registry,Dash agent
    class AI ai
    class Cosmos,Search data
    class KV,MI,Monitor support
    class CICD cicd
```

---

## Azure Architecture Diagram

Azure Architecture Center-style view organized by Azure resource boundaries and service types.

```mermaid
graph LR
    %% ── EXTERNAL ACTORS ──
    subgraph External["External"]
        direction TB
        Farmer["🧑‍🌾 Farmer"]
        Buyer["🏪 Buyer"]
        OpsUser["👩‍💻 Ops"]
        GH["GitHub Actions"]
    end

    %% ══════════════════════════════════════════════
    %% AZURE SUBSCRIPTION
    %% ══════════════════════════════════════════════
    subgraph Azure["Azure Subscription"]
        direction TB

        %% ── IDENTITY ──
        subgraph Identity["Microsoft Entra ID"]
            B2C["Azure AD B2C"]
            EntraID["Entra ID"]
            MI["Managed Identity<br/>zd-id-avis"]
        end

        %% ── RESOURCE GROUP ──
        subgraph RG["Resource Group: zd-rg-avis-dev-ase"]
            direction TB

            %% ── INGRESS ──
            subgraph Ingress["Ingress"]
                Speech["Azure AI Speech<br/>STT · TTS · Speaker Verify"]
                APIM["Azure API Management<br/>AI Gateway · API Gateway"]
            end

            %% ── COMPUTE ──
            subgraph Compute["Azure Container Apps Environment"]
                direction TB
                VGW["Voice Gateway"]
                Orch["Orchestrator"]
                Climate["Climate Agent"]
                Market["Market Agent"]
                Reg["Agent Registry"]
                Dash["Dashboard"]
                DG["Data Generator"]
            end

            %% ── AI ──
            AI["Azure AI Foundry V2<br/>Model Router · Evaluation"]

            %% ── DATA ──
            subgraph DataStores["Data Services"]
                Cosmos[("Cosmos DB<br/>Serverless · NoSQL<br/>7 Containers")]
                Search["AI Search<br/>Vector + Keyword"]
            end

            %% ── SECURITY ──
            KV["Key Vault"]

            %% ── OBSERVABILITY ──
            subgraph Observe["Observability"]
                AI_Ins["Application Insights"]
                LAW["Log Analytics"]
            end

            %% ── REGISTRY ──
            ACR["Container Registry"]
        end
    end

    %% ══════════════════════════════════════════════
    %% CONNECTIONS — Data Flow (solid)
    %% ══════════════════════════════════════════════
    Farmer -->|"Voice"| Speech
    Buyer -->|"Login"| B2C
    OpsUser -->|"Login"| EntraID

    Speech --> APIM
    APIM --> VGW
    APIM --> Dash
    VGW --> Orch
    Orch --> Climate
    Orch --> Market
    Orch <--> Reg

    Orch --> AI
    Climate --> AI
    Market --> AI

    Climate --> Cosmos
    Market --> Cosmos
    Orch --> Cosmos
    Dash --> Cosmos

    Orch --> Search
    Climate --> Search
    Market --> Search

    %% ══════════════════════════════════════════════
    %% CONNECTIONS — Infrastructure (dashed)
    %% ══════════════════════════════════════════════
    MI -.->|"RBAC"| Cosmos
    MI -.->|"RBAC"| Search
    MI -.->|"RBAC"| AI
    MI -.->|"RBAC"| KV

    GH -.->|"CI/CD"| ACR
    ACR -.->|"Image Pull"| Compute

    Compute -.-> AI_Ins
    AI_Ins -.-> LAW

    %% ══════════════════════════════════════════════
    %% STYLING — Azure brand colors
    %% ══════════════════════════════════════════════
    classDef azureSub fill:#E5F1FB,stroke:#0078D4,stroke-width:3px,color:#0078D4
    classDef azureRG fill:#F0F6FF,stroke:#0078D4,stroke-width:2px,stroke-dasharray:5 5,color:#0058AD
    classDef identity fill:#FFF4CE,stroke:#FFB900,stroke-width:2px,color:#6B5300
    classDef ingress fill:#E8DAEF,stroke:#7B2D8E,stroke-width:2px,color:#5B1D6E
    classDef compute fill:#D4EDFC,stroke:#0078D4,stroke-width:2px,color:#004E8C
    classDef aiService fill:#FCE4EC,stroke:#E91E63,stroke-width:2px,color:#880E4F
    classDef dataStore fill:#FFF3E0,stroke:#F57C00,stroke-width:2px,color:#E65100
    classDef security fill:#EFEBE9,stroke:#5D4037,stroke-width:2px,color:#3E2723
    classDef observe fill:#E0F2F1,stroke:#00897B,stroke-width:2px,color:#004D40
    classDef registry fill:#E8F5E9,stroke:#388E3C,stroke-width:2px,color:#1B5E20
    classDef external fill:#F5F5F5,stroke:#9E9E9E,stroke-width:2px,color:#424242

    class Azure azureSub
    class RG azureRG
    class B2C,EntraID,MI,Identity identity
    class Speech,APIM,Ingress ingress
    class VGW,Orch,Climate,Market,Reg,Dash,DG,Compute compute
    class AI aiService
    class Cosmos,Search,DataStores dataStore
    class KV security
    class AI_Ins,LAW,Observe observe
    class ACR registry
    class Farmer,Buyer,OpsUser,GH,External external
```
