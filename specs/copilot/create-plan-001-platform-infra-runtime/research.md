# Research: Platform Infrastructure & Agent Runtime

**Phase**: 0 — Outline & Research  
**Date**: 2026-03-14  
**Feature**: 001-platform-infra-runtime  
**Status**: Complete — all NEEDS CLARIFICATION resolved

---

## 1. A2A Protocol v1.0 — Agent Card Specification

### Decision
Adopt **A2A (Agent-to-Agent) protocol v1.0** for the agent registry and capability discovery layer. Agent Cards are served at `/.well-known/agent-card.json` on each agent's HTTPS endpoint. The platform registry aggregates and indexes these cards via `POST /v1/registry/agents`.

### Key A2A v1.0 Structural Requirements

| Field | Requirement | Notes |
|-------|-------------|-------|
| `protocolVersion` | `"1.0"` (string literal) | Required; registry rejects cards with other versions |
| `id` | UUID v4 string | Globally unique agent identifier |
| `name` | Human-readable name | Used in dashboards |
| `version` | SemVer string | e.g., `"1.0.0"` |
| `description` | Plain-text description | Used in discovery results |
| `supportedInterfaces` | `array` of Interface objects | **Not `url`** — replaces the older `url` top-level field; lists each communication interface (type, endpoint, version) |
| `skills` | `array` of Skill objects | Each skill MUST include `tags: string[]` |
| `securitySchemes` | Map of scheme name → SecurityScheme | **Not `authentication`** — follows OpenAPI 3.x security scheme model |
| `securityRequirements` | `array` of SecurityRequirement maps | Lists which schemes are required to call this agent |

**Well-known path**: `/.well-known/agent-card.json` (RFC 8615 well-known URI)

### Rationale
- A2A v1.0 is the standard specified in FR-001/FR-002 and confirmed in the spec clarifications.
- `supportedInterfaces[]` allows a single agent to declare multiple endpoints (e.g., HTTP/REST for sync calls, Service Bus topic for async messaging).
- `securitySchemes/securityRequirements` mirrors OpenAPI 3.x, enabling tooling compatibility.
- `skills[].tags` enables topic-based filtering in the registry (e.g., `["messaging", "climate-risk"]`).

### Alternatives Considered
- **Custom registry format**: Rejected — A2A is explicitly required (FR-001); inventing a custom format violates Principle II stable contracts.
- **A2A v0.x / draft**: Rejected — v1.0 is the current stable release; only v1.0 structures (`supportedInterfaces`, `securitySchemes`) are to be used.

---

## 2. Compute Platform: Azure Container Apps vs AKS

### Decision
**Azure Container Apps (ACA)** for all agent containers and the registry API.

### Rationale
- ACA is a fully managed platform (no Kubernetes cluster to operate), directly satisfying Constitution Principle VIII: "managed services, serverless compute, and platform-managed scaling are preferred."
- ACA natively supports per-container resource limits (CPU/memory) required by FR-003a.
- ACA integrates with Azure Service Bus via KEDA-based scaling triggers (scale-to-zero when idle, scale-out on queue depth).
- ACA provides built-in Dapr sidecar support for pub/sub and state management — optional but available if needed.
- ACA Container Apps Environment provides network isolation between agents via internal/external ingress configuration.

### Alternatives Considered
- **Azure Kubernetes Service (AKS)**: Higher operational overhead (cluster lifecycle, node management, patching). Rejected per Principle VIII — ACA provides equivalent container isolation with lower ops burden at AVIS scale (10 agents).
- **Azure App Service (containers)**: No native KEDA/queue-depth autoscaling; single-container model; less suitable for multi-agent orchestration environments.
- **Azure Functions (containers)**: Cold-start latency unacceptable for persistent agents that must maintain messaging subscriptions.

---

## 3. Messaging Layer: Azure Service Bus vs Event Hubs

### Decision
**Azure Service Bus Standard tier** (topics + subscriptions) for all inter-agent messaging.

### Rationale
- Service Bus Topics provide native pub/sub fan-out: one publisher, many subscribers, each with independent subscription queues — exactly matching FR-005.
- **At-least-once delivery** (FR-007) and **dead-letter queues** are first-class Service Bus features.
- **Message sessions** enable ordering within a partition (FR-008) without manual partitioning logic.
- **Message retention** is configurable up to 14 days (FR-009 requires 72 h default; easily satisfied).
- **Topic-level RBAC** via Azure RBAC (Service Bus Data Sender / Data Receiver roles) directly maps to FR-018 (topic-level authorization per agent).
- **Queue utilisation metrics** are exposed via Azure Monitor, enabling the 80% capacity alert required by FR-009a.
- Standard tier supports up to 80 GB topic storage, 256 KB max message size — sufficient for AVIS data contracts.
- Entra ID + Managed Identity authentication satisfies FR-017.

### Alternatives Considered
- **Azure Event Hubs**: Designed for high-throughput streaming (millions of events/sec). Overkill for 10 agents; lacks native dead-letter queues and topic-level RBAC granularity. Would require consumer group management that duplicates Service Bus subscription semantics.
- **Azure Storage Queues**: No pub/sub fan-out, no dead-letter, no sessions. Cannot satisfy FR-005 and FR-008.
- **Apache Kafka on Azure HDInsight / Confluent**: Self-managed or third-party SaaS. Violates Principle VIII Azure-first. Significantly higher operational complexity.

---

## 4. Data Storage: Microsoft Fabric OneLake vs Azure Data Lake Storage Gen2

### Decision
**Microsoft Fabric OneLake** as the primary shared dataset storage, with **Delta Lake** format for versioned agent outputs.

### Rationale
- Constitution Principle VIII explicitly states: *"Consider Microsoft Fabric as unified data platform."*
- OneLake provides a single logical lake across all Fabric items, eliminating per-agent storage silos.
- Delta Lake format (natively supported in Fabric) provides **row-level versioning**, time-travel, ACID transactions — directly satisfying FR-023 (datasets versioned by producing agent + timestamp).
- Fabric Lakehouse shortcuts allow S03–S12 agents to attach to the same OneLake without duplicating data.
- Built-in Microsoft Purview integration supports data governance required by Principle IV.
- **Azure Blob Storage** is retained as secondary storage for: ACR layer cache, Bicep deployment artefacts (e.g., compiled templates, parameter files), agent build artefacts — not for agent data payloads.

### Alternatives Considered
- **Azure Data Lake Storage Gen2 directly**: Lower abstraction, requires manual schema management, lacks Fabric ecosystem integration. Rejected per Principle VIII ("option with lower operational overhead and higher platform abstraction MUST be selected").
- **Azure SQL / CosmosDB for datasets**: Relational or document models ill-suited for large tabular datasets produced by climate/market agents. ADLS/Fabric is the correct abstraction.

---

## 5. Configuration Management: Azure App Configuration

### Decision
**Azure App Configuration** with label-based hierarchy for system / region / village overrides.

### Rationale
- Native **hierarchical key model**: keys follow `{scope}/{key}` convention; labels provide the override layer (`system`, `{region-id}`, `{village-id}`).
- **Feature flags** and **dynamic configuration refresh** (< 60 s propagation) satisfy FR-011 without agent restart.
- **App Configuration Snapshot** + **Key Vault references** for secrets — keeps secrets out of config store while maintaining a unified query interface.
- **RBAC** limits who can write configuration entries, and the **Activity Log** provides the audit trail required by FR-012 (timestamp, actor identity, old/new value via Key Vault event grid).
- App Configuration changelog events can be pushed to agents via Service Bus or Event Grid, enabling sub-60 s propagation (SC-005).

### Alternative Label Hierarchy Design
```
Key pattern: avis/{key}
Labels (priority order, highest first):
  1. village:{village-id}   → village-level override
  2. region:{region-id}     → region-level override
  3. system                 → system-wide default
```

### Alternatives Considered
- **Azure Key Vault alone**: Designed for secrets, not configuration key-value hierarchies. No label-based hierarchy. Not suitable as a general configuration store.
- **Environment variables / ConfigMaps**: Static, require container restart to update. Violates FR-011.
- **Custom configuration microservice**: Additional moving part. Rejected per Principle VI (YAGNI) and Principle VIII (use managed services).

---

## 6. Observability: Azure Monitor + Application Insights

### Decision
**Azure Monitor** as the unified observability platform: **Application Insights** (distributed tracing, request tracking), **Log Analytics Workspace** (structured log aggregation), **Azure Monitor Alerts** (threshold-based alerting).

### Key Design Choices

| Requirement | Implementation |
|-------------|----------------|
| Structured logs + correlation IDs (FR-015) | OpenTelemetry SDK (Python) → Application Insights exporter. `correlation_id` propagated as W3C `traceparent` header across agent calls. |
| Agent health status (FR-013) | Custom metric `avis.agent.status` (0=inactive, 1=active, 2=error) emitted by each agent heartbeat every 30 s. |
| Message throughput, queue depth, consumer lag (FR-014) | Azure Monitor metrics from Service Bus namespace (`ActiveMessages`, `IncomingMessages`, `DeadLetteredMessages`, `TransferDeadLetteredMessages`). |
| Agent resource utilisation (FR-014) | ACA container-level CPU/memory metrics (native Azure Monitor integration). |
| Configurable alerting (FR-016) | Azure Monitor Alert Rules on metric thresholds; Action Groups → email/webhook. 5-minute detection window (SC-004). |
| Dashboard for ops team (User Story 3) | Azure Monitor Workbook (or Grafana via Azure Managed Grafana) pre-built with agent status, throughput, queue depth panels. |

### Alternatives Considered
- **Prometheus + Grafana self-hosted**: Higher operational overhead. Rejected per Principle VIII.
- **Azure Managed Grafana**: Valid complementary option. Deferred as Phase 1 enhancement — Azure Monitor Workbooks sufficient for MVP.
- **Datadog / New Relic**: Third-party SaaS. No strong Azure-ecosystem integration advantage; adds licensing cost. Rejected per Principle VIII.

---

## 7. Security: Azure Entra ID + Managed Identity

### Decision
- **Managed Identity** (System-Assigned) on every ACA container — no secrets in application code.
- **Azure RBAC** on Service Bus: assign `Azure Service Bus Data Sender` / `Azure Service Bus Data Receiver` roles per agent identity, scoped to specific topics → implements FR-018 topic-level authorisation.
- **Azure RBAC** on App Configuration: `App Configuration Data Reader` for agents; `App Configuration Data Owner` for platform admin identity only.
- **Azure RBAC** on Fabric OneLake: Fabric Workspace roles (`Contributor` for producing agents, `Viewer` for consuming agents).
- **TLS 1.2+** enforced on all ACA ingress and Service Bus connections → FR-019.
- **Azure Storage encryption at rest** (AES-256, platform-managed keys) + **Fabric OneLake encryption at rest** → FR-020.
- **Diagnostic settings** on Service Bus and ACA send security events to Log Analytics → FR-021.

### Authentication Flow
```
Agent container (ACA)
  → acquires Entra ID token via Managed Identity (IMDS endpoint)
  → presents bearer token to:
      • Service Bus SDK (topic publish/consume)
      • App Configuration SDK (config read)
      • Fabric REST API (OneLake read/write)
      • Registry API (agent registration, heartbeat)
```

### Alternatives Considered
- **Connection strings / shared keys**: Rejected — violates security baseline, no audit trail, cannot be scoped per-topic.
- **Azure AD B2C**: Designed for external customer identity. Not appropriate for machine-to-machine agent auth.
- **mTLS with custom PKI**: Significant operational overhead. Entra ID + Managed Identity provides equivalent security with zero certificate management burden.

---

## 8. Agent Registry Implementation

### Decision
Implement the registry as a **FastAPI application** deployed as an ACA container. Agent Cards are stored in **Azure Table Storage** (fast key-value lookups by agent ID) with a secondary index on skill tags.

### Registry Self-Card
The registry itself publishes its own Agent Card at `/.well-known/agent-card.json` describing its discovery and health-check capabilities. This allows other tooling to discover the registry via standard A2A mechanisms.

### Key Registry Endpoints
| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/.well-known/agent-card.json` | Registry's own A2A Agent Card |
| `POST` | `/v1/registry/agents` | Register a new agent (submit Agent Card URL) |
| `GET` | `/v1/registry/agents` | List all registered agents (paginated) |
| `GET` | `/v1/registry/agents/{agentId}` | Retrieve specific agent's resolved Agent Card |
| `PUT` | `/v1/registry/agents/{agentId}/status` | Update lifecycle state (starting/active/inactive/error/stopped) |
| `DELETE` | `/v1/registry/agents/{agentId}` | Deregister agent |
| `POST` | `/v1/registry/agents/{agentId}/heartbeat` | Agent liveness signal (30 s interval) |
| `GET` | `/v1/registry/agents/{agentId}/card` | Fetch latest Agent Card from agent endpoint and refresh cache |

### Alternatives Considered
- **Azure API Management + Azure Table Storage only (no custom service)**: Would require APIM policies to implement A2A Card validation and heartbeat tracking. More complex than a purpose-built FastAPI service.
- **Azure Cosmos DB for registry storage**: Higher cost, unnecessary for < 100 agent records. Table Storage is sufficient and cheaper.
- **Embedding registry in each agent (peer-to-peer discovery)**: Creates tight coupling. Violates Principle II. Central registry is required for runtime discovery (FR-002).

---

## 9. IaC Strategy: Bicep

### Decision
**Azure Bicep** for all infrastructure as code. Modules per logical concern (ACA environment, Service Bus, App Config, Fabric, Monitor, ACR). Parameters files per environment (`dev`, `prod`).

### Rationale
- Bicep is first-party Azure IaC (no provider maintenance overhead vs Terraform azurerm provider).
- Native Azure Resource Manager integration; no state file to manage.
- Supports resource groups, managed identities, RBAC assignments in a single deployment.

### Alternatives Considered
- **Terraform**: Valid; wider adoption. Rejected in favour of Bicep per Principle VIII first-party preference and lower operational overhead (no state backend needed for MVP scale).
- **ARM JSON directly**: Verbose, poor developer experience. Bicep compiles to ARM.
- **Azure Developer CLI (azd)**: Layered on top of Bicep; can be added later for developer experience without changing IaC.

---

## 10. Message Envelope Format

### Decision
All inter-agent messages MUST use a standard JSON envelope. The envelope MUST NOT be modified by intermediaries; the `payload` field carries the agent-specific data contract.

```jsonc
{
  "protocolVersion": "1.0",        // AVIS platform envelope version
  "messageId": "<UUID v4>",        // Unique per message (idempotency key)
  "correlationId": "<UUID v4>",    // Trace correlation across agents
  "sourceAgentId": "<UUID v4>",    // Sending agent's registry ID
  "targetTopic": "<string>",       // Service Bus topic name
  "schemaVersion": "<SemVer>",     // Version of the payload schema
  "timestamp": "<ISO 8601>",       // UTC publish time
  "payload": { ... }               // Agent-specific data contract payload
}
```

Message size limit: 256 KB (Service Bus Standard limit). Payloads exceeding this MUST use **claim-check pattern** (store payload in OneLake, include reference URI in envelope).

---

## Summary of All Decisions

| Area | Decision | Azure Service |
|------|----------|---------------|
| Compute / isolation | Container Apps | Azure Container Apps |
| Messaging | Topics + subscriptions, at-least-once | Azure Service Bus Standard |
| Data storage | Delta Lake format, unified lake | Microsoft Fabric OneLake |
| Configuration | Hierarchical labels, dynamic refresh | Azure App Configuration |
| Observability | Distributed tracing + metrics + alerts | Azure Monitor + Application Insights |
| Security / identity | Managed Identity, topic-level RBAC | Azure Entra ID |
| Agent registry | FastAPI + Table Storage, A2A v1.0 | ACA + Azure Table Storage |
| IaC | Bicep modules | Azure Resource Manager |
| Container images | Private registry, geo-replicated | Azure Container Registry |
| Agent protocol | A2A v1.0 (`supportedInterfaces`, `securitySchemes`) | A2A standard |
