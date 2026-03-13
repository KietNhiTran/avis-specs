# Research: Platform Infrastructure & Agent Runtime

**Spec**: S01 — Platform Infrastructure & Agent Runtime  
**Branch**: `001-platform-infra-runtime`  
**Date**: 2026-03-13  
**Phase**: Phase 0 — Research & Decision Log

---

## Overview

This document records all research decisions made during Phase 0 planning for the AVIS platform
runtime. Each decision resolves a technical choice required before design artifacts can be
authored. All decisions are evaluated against Constitution Principle VIII (Azure-First Platform
Strategy) and ranked by managed service abstraction, fit to functional requirements, and
operational overhead.

---

## Decision 1: Container Hosting for Per-Agent Runtime

**Question**: Which Azure service should host the 10–15 independent AVIS agent containers, each
with enforced CPU/memory limits and independent lifecycle management?

**Decision**: **Azure Container Apps (ACA)**

**Rationale**:
- Provides fully managed container orchestration with zero Kubernetes cluster management.
- Each agent is a separate Container App within a shared ACA Environment, satisfying FR-003a
  (container-per-agent with enforced resource limits: CPU and memory quotas set per Container App).
- Supports rolling updates and revision-based deployment (blue-green), satisfying FR-004
  (deploy/update/remove agents without platform restart).
- Built-in integration with Azure Monitor, Application Insights, and Service Bus triggers.
- Auto-scales based on Service Bus message queue depth via KEDA (useful for Phase 2 when
  consumer auto-scaling is introduced per spec clarification).
- Azure Container Apps Environment provides network isolation (VNet-injected or managed).

**Alternatives Considered**:

| Alternative | Why Rejected |
|---|---|
| **Azure Kubernetes Service (AKS)** | Requires dedicated cluster operations: node pool management, cluster upgrades, network policy enforcement, security hardening. Operational overhead is disproportionate for a 10–15 container system. Better suited to 100+ container ecosystems with dedicated SRE teams. |
| **Azure Functions (Consumption)** | Designed for stateless, event-triggered short-lived executions. Agents need persistent event-loop subscriptions to Service Bus topics with long-running processing. Functions' binding model is poorly suited to agent lifecycle management (starting → active → stopped state machine). |
| **Azure App Service (containers)** | No native KEDA-based autoscaling from Service Bus. Lacks built-in environment model for grouping multiple agent containers. Revision-based traffic splitting is less flexible than Container Apps. |

**Caveats**:
- Container Apps has regional capacity limits. For 99.9% uptime (SC-009), ensure deployment
  to an Azure region with Zone Redundancy (e.g., East Asia or Southeast Asia with AZ support).
- Phase 1: Zone-redundant ACA Environment provides single-region redundancy adequate for 99.9%
  SLA without multi-region active-active complexity.

---

## Decision 2: Inter-Agent Pub/Sub Messaging

**Question**: Which Azure service provides topic-based publish/subscribe messaging with at-least-once
delivery, ordering within a partition, configurable retention (72 hours default), and queue size
alerting?

**Decision**: **Azure Service Bus (Topics + Subscriptions)**

**Rationale**:
- **At-least-once delivery** (FR-007): Service Bus guarantees at-least-once delivery via message
  lock/complete semantics. Undelivered or failed messages route to a Dead-Letter Queue (DLQ)
  automatically, with configurable retry policy.
- **Message ordering** (FR-008): Sessions on Service Bus topics preserve message ordering per
  session partition. Setting `session_id` to a stable logical key (e.g., the topic name or
  producer agent ID) ensures ordering within that session.
- **Configurable retention** (FR-009): Per-topic and per-subscription message TTL is configurable
  from 1 minute to 14 days; default set to 72 hours per FR-009.
- **Queue size alerting** (FR-009a): `ActiveMessageCount` and `MessageCount` are native metrics
  on each topic subscription. Azure Monitor Alert Rules fire when utilization reaches 80% of the
  maximum configured size.
- **Fail-fast on unavailability** (FR-009b): Application-level circuit breaker in the agent SDK
  detects connection failure and transitions the agent to error state + raises an alert.
- **Topic-level RBAC** (FR-018): Service Bus supports Azure RBAC roles
  (`Azure Service Bus Data Sender` / `Azure Service Bus Data Receiver`) scoped per topic, enabling
  topic-level authorization when combined with Managed Identities.

**Alternatives Considered**:

| Alternative | Why Rejected |
|---|---|
| **Azure Event Hubs** | Optimized for high-throughput streaming (millions of events/sec); overkill for expected agent messaging volume (10–100 msg/sec). Event Hubs does not support topic-level per-subscriber RBAC. Consumer group model is a worse fit for selective subscriptions per agent. At-least-once delivery semantics require application-level checkpointing. |
| **Azure Event Grid** | System-event routing layer; lacks guaranteed delivery semantics, configurable retention, or message ordering. No Dead-Letter Queue. Designed for infrastructure events (blob created, resource deleted), not application-level inter-agent messaging. |
| **RabbitMQ (self-hosted on AKS)** | Self-managed broker violates Constitution Principle VIII (Azure-First PaaS preference). Adds cluster management, patching, and HA configuration overhead. |

**Tier Decision: Standard vs Premium**:

| Feature | Standard | Premium |
|---|---|---|
| Max message size | 256 KB | 100 MB |
| Sessions (ordering) | ✅ | ✅ |
| Message TTL | Up to 14 days | Up to 14 days |
| Geo-Disaster Recovery | ❌ | ✅ |
| Dedicated throughput | Shared (bursting) | 1+ Messaging Units |
| Cost | ~$12–25/month | ~$1,000+/month |

**Decision**: **Standard Tier for Phase 1**. Message payloads in AVIS Phase 1 are JSON advisory
datasets well within 256 KB. Ordering via sessions is supported on Standard. Geo-Disaster Recovery
(Premium-only) is not required for single-region Phase 1 deployment. Upgrade to Premium in Phase 2
if throughput exceeds Standard's shared capacity or if multi-region geo-replication is required.

---

## Decision 3: A2A Agent Registry Store

**Question**: Which Azure service should store A2A Agent Cards (JSON documents, ~1–5 KB each)
for runtime discovery, capability filtering, and schema compatibility queries?

**Decision**: **Azure Cosmos DB (NoSQL API)**

**Rationale**:
- **Schema flexibility**: Agent Cards are JSON documents whose structure evolves as agents add
  capabilities and schema versions. Cosmos DB stores them schema-free; no migration scripts when
  Card fields change.
- **Runtime discovery queries** (FR-002): Cosmos DB's SQL API supports hierarchical JSON queries
  (e.g., `SELECT * FROM agents a WHERE ARRAY_CONTAINS(a.capabilities, 'climate-risk')`), enabling
  consuming agents to discover compatible providers by capability and schema version.
- **Multi-version storage**: Multiple Agent Card versions per agent are stored as distinct
  documents with a composite partition key (`agentId` + `version`). Consumers can negotiate
  compatible versions at runtime (A2A protocol pattern).
- **Built-in TTL**: Old Agent Card versions automatically expire via Cosmos DB's per-document TTL,
  keeping the registry clean without manual housekeeping.
- **Encryption at rest** (FR-020): Cosmos DB encrypts all data at rest by default using
  platform-managed keys. Customer-managed keys (Key Vault) available if needed.

**Alternatives Considered**:

| Alternative | Why Rejected |
|---|---|
| **Azure Table Storage** | Supports JSON blobs, but no native query language for filtering by nested JSON fields. Discovering agents by capability requires full table scan + application-side filtering. Acceptable at <100 agents but not extensible. |
| **Azure SQL Database** | Relational schema requires migrations when Agent Card structure evolves (new capability fields, new schema version arrays). DDL migrations introduce downtime risk. No JSON document indexing without added complexity. |
| **Static JSON files in Blob Storage** | No queryability; each discovery operation requires listing + reading all files. No TTL or versioning semantics native to the data model. |

**Configuration**: Single-region, 400 RU/s provisioned throughput (~$25/month). Each registry
query costs ~1–5 RUs; expected ~500–1,000 queries/day for 10–15 agents. Enable autoscale
(400–4,000 RUs) to absorb discovery bursts during platform restart or agent deployment waves.

---

## Decision 4: Hierarchical Runtime Configuration

**Question**: Which Azure service provides a three-level configuration hierarchy (system / region /
village) with runtime refresh for running agents without restart?

**Decision**: **Azure App Configuration (Standard tier) + Azure Key Vault (for secrets)**

**Rationale**:
- **Hierarchical scoping** (FR-010): App Configuration supports label-based key hierarchies.
  Convention adopted: `{key}` with label `system`, `region:{region-id}`, or `village:{village-id}`.
  The agent SDK resolves overrides in order: village → region → system, returning the most
  specific value.
- **Runtime refresh without restart** (FR-011): The Azure App Configuration SDK supports a
  sentinel-key pattern: agents poll a sentinel key every 60 seconds; on change, the full
  configuration is refreshed from App Configuration without agent restart.
- **Audit logging** (FR-012): All App Configuration changes are recorded in the Azure Activity
  Log with actor identity (Entra ID UPN or Managed Identity name), timestamp, and old/new values.
  Changes can also be streamed to Azure Monitor Log Analytics for custom audit queries.
- **Secret management**: Secrets (API keys, connection strings) stored in Key Vault; App
  Configuration stores Key Vault references. The agent SDK resolves references transparently,
  and Key Vault secret rotation propagates to agents on next config refresh without restart.

**Alternatives Considered**:

| Alternative | Why Rejected |
|---|---|
| **Azure Key Vault alone** | Designed for secrets, not configuration. No label-based hierarchical overrides. No change notifications or sentinel-key polling pattern for runtime refresh. Poor UX for managing 100+ village-level settings. |
| **Custom config microservice (database-backed)** | Requires designing, deploying, scaling, and backing up a custom service. Adds development burden, failure surface, and operational overhead. App Configuration abstracts all of this as a managed Azure PaaS service. |
| **Environment variables in Container Apps** | Immutable without container restart; cannot satisfy FR-011 (runtime refresh without restart). Suitable only for static startup configuration. |

**Configuration key convention** (adopted in design):
```
Key format:  {component}/{setting}
Labels:      system | region:{id} | village:{id}

Examples:
  messaging/default-ttl-hours    [label: system]       → 72
  messaging/default-ttl-hours    [label: region:SEA]   → 48
  climate/alert-threshold        [label: village:V001] → 75
```

---

## Decision 5: Observability (Metrics, Logs, Alerting)

**Question**: Which Azure service provides structured logs with correlation IDs, agent health
metrics, message throughput metrics, and configurable alerting rules?

**Decision**: **Azure Monitor + Azure Application Insights (+ optional Azure Managed Grafana, Phase 2)**

**Rationale**:
- **Structured logs with correlation IDs** (FR-015): Application Insights' distributed tracing
  uses W3C Trace Context (`traceparent` header) to propagate correlation IDs across agents. All
  logs emitted via the Application Insights SDK are queryable by `operation_Id`, enabling full
  cross-agent trace reconstruction in Log Analytics.
- **Metrics** (FR-014): Service Bus topics expose `ActiveMessageCount`, `DeadLetteredMessageCount`,
  and `IncomingMessages` natively in Azure Monitor. Container Apps expose CPU, memory, and
  replica count. Custom metrics (e.g., agent processing latency) emitted via Application Insights
  SDK `track_metric()`.
- **Health status** (FR-013): Container Apps health probes (HTTP liveness + readiness) integrate
  with Azure Monitor. Custom agent status (active / inactive / error) emitted as Application
  Insights custom events, queryable in real time.
- **Configurable alerting** (FR-016): Azure Monitor Alert Rules with action groups (email, SMS,
  webhook) fire within 1–2 minutes of threshold breach. Alerts defined in Bicep for
  infrastructure-as-code auditability. The 5-minute alert SLA (US3 acceptance scenario 3) is
  satisfied by Monitor's standard metric alert evaluation window.
- **Native integration**: ACA, Service Bus, Cosmos DB, App Configuration, and Blob Storage all
  publish metrics to Azure Monitor natively, with no SDK instrumentation required for
  infrastructure-level signals.

**Alternatives Considered**:

| Alternative | Why Rejected |
|---|---|
| **Azure Managed Grafana + Prometheus** | Powerful for custom dashboards. But Managed Grafana Enterprise is ~$500–1,000/month; Prometheus scraping requires agent `/metrics` endpoints or an AKS-based Prometheus operator. Operational overhead disproportionate for Phase 1. Revisit in Phase 2 if ops team requires advanced visualization. |
| **ELK Stack (self-hosted)** | Self-managed; violates Constitution Principle VIII. Not Azure-native. Adds operational burden (cluster management, storage, security). Considered only for log volumes >1 GB/day that exceed Application Insights cost efficiency. |

---

## Decision 6: Agent Authentication & Topic Authorization

**Question**: How should agents authenticate to the platform and be restricted to their declared
topics (topic-level authorization)?

**Decision**: **Azure Entra ID Managed Identities + Service Bus RBAC**

**Rationale**:
- **Zero credential management**: Each Container App is assigned a system-assigned Managed
  Identity by Azure. No API keys, connection strings, or SAS tokens stored in code or
  configuration. The Azure SDK's `DefaultAzureCredential` automatically acquires an access token
  from the Container Apps runtime environment.
- **Topic-level authorization** (FR-018): Azure RBAC roles on Service Bus topics are scoped to
  individual topic resources:
  - `Azure Service Bus Data Sender` on a specific topic: agent can publish only.
  - `Azure Service Bus Data Receiver` on a specific subscription: agent can consume only.
  - Role assignments are provisioned in Bicep, providing an auditable, code-reviewed record of
    which agent identity has access to which topic.
- **Security event logging** (FR-021): All authentication and authorization events are recorded
  in Azure Activity Log and in Application Insights via the SDK.
- **Encryption in transit** (FR-019): All Service Bus connections use TLS 1.2+ by default.
  No custom certificate management required.

**Alternatives Considered**:

| Alternative | Why Rejected |
|---|---|
| **Service Bus SAS Tokens** | Credentials that expire and must be rotated every 90 days. Rotation requires updating App Configuration, restarting agents, and tracking expiry across 10–15 agents. Does not provide topic-level scoping without custom logic. |
| **API keys stored in Key Vault** | Adds rotation automation burden. Key Vault references help, but credential management is still explicit. Managed Identity eliminates the problem at its root. |

---

## Decision 7: Dataset Storage

**Question**: How should normalized datasets produced by agents be stored, versioned, and made
accessible to consuming agents?

**Decision**: **Azure Blob Storage (with metadata-based versioning)**

**Rationale**:
- **Versioned datasets** (FR-023): Each dataset blob is stored with custom metadata properties:
  `producing-agent-id`, `schema-version`, `produced-at` timestamp, and `correlation-id`. Blob
  containers are organized by agent output type (e.g., `climate-risk/`, `market-prices/`).
- **Encryption at rest** (FR-020): Azure Blob Storage encrypts all data at rest using
  Azure Storage Service Encryption (SSE) with platform-managed keys by default. No configuration
  required to satisfy FR-020.
- **Lifecycle management**: Azure Blob Lifecycle Management policies automatically tier or delete
  old dataset versions, controlling storage costs without manual cleanup.
- **RBAC access control** (FR-022): Blob Storage RBAC roles (`Storage Blob Data Reader`,
  `Storage Blob Data Contributor`) scoped per container, assigned to agent Managed Identities.

**Alternatives Considered**:

| Alternative | Why Rejected |
|---|---|
| **Azure Data Lake Storage Gen2** | Superset of Blob Storage with hierarchical namespace. Adds complexity without benefit for Phase 1 (no hierarchical data transformations or Hadoop-compatible access patterns needed). Revisit if S04 (Data Quality) requires data lineage at file-path level. |
| **Azure SQL Database (structured datasets)** | Schema migrations required when dataset structure changes. Agents produce varied JSON schemas; schema-free blob storage is more flexible for heterogeneous agent outputs. |

---

## Phase 1 Cost Estimate

| Azure Service | SKU | Estimated Monthly Cost |
|---|---|---|
| Azure Container Apps | Consumption + Zone Redundancy | $150–250 (10 agents × 0.5 vCPU) |
| Azure Service Bus | Standard tier | $15–30 |
| Azure Cosmos DB | 400–4,000 RU/s autoscale | $25–50 |
| Azure App Configuration | Standard | $2 |
| Azure Blob Storage | LRS, 100 GB | $3–5 |
| Azure Monitor + App Insights | Pay-per-use, ~100 MB/day ingestion | $2–5 |
| Azure Key Vault | Standard | $1–2 |
| Azure Entra ID + Managed Identity | Included with Azure tenant | $0 |
| **Total Phase 1** | | **~$200–345/month** |

---

## Summary of All Decisions

| # | Requirement | Decision | Tier/SKU |
|---|---|---|---|
| 1 | Container hosting | Azure Container Apps | Consumption + Zone Redundancy |
| 2 | Pub/sub messaging | Azure Service Bus Topics | Standard |
| 3 | Agent registry | Azure Cosmos DB (NoSQL API) | 400 RU/s autoscale |
| 4 | Runtime configuration | Azure App Configuration + Key Vault | Standard |
| 5 | Observability | Azure Monitor + Application Insights | Pay-per-use |
| 6 | Authentication + authorization | Entra ID Managed Identity + RBAC | Included |
| 7 | Dataset storage | Azure Blob Storage | LRS (single-region Phase 1) |

All decisions comply with Constitution Principle VIII (Azure-First Platform Strategy). No
exceptions to Azure-first selection were required. All selected services are Generally Available
(GA) in East Asia and Southeast Asia regions, satisfying the Asia-first deployment requirement.
