# Research: Platform Infrastructure & Agent Runtime

**Spec**: S01 — Platform Infrastructure & Agent Runtime  
**Branch**: `001-platform-infra-runtime`  
**Date**: 2026-03-13  
**Status**: Complete — all NEEDS CLARIFICATION items resolved

---

## 1. Container Runtime — Azure Container Apps vs AKS vs Azure Container Instances

**Decision**: **Azure Container Apps (ACA)**

**Rationale**:
- Fully managed Kubernetes-based runtime — zero cluster management overhead (Constitution Principle VIII: minimize operational maintenance).
- Native support for container-per-agent isolation model (FR-003a): each app in an ACA environment is independently deployed, scaled, and lifecycle-managed.
- Built-in Dapr sidecar integration offers service discovery, pub/sub abstraction, and distributed tracing without additional infrastructure.
- Supports scale-to-zero for inactive agents and per-replica CPU/memory limits, satisfying SC-006 (10 concurrent agents) at low cost during pilot.
- Zone-redundant ACA environments satisfy SC-009 (99.9% uptime) without manual HA configuration.
- Direct GitHub Actions deployment via `az containerapp update` — no kubectl or Helm required.

**Alternatives Considered**:

| Alternative | Reason Rejected |
|---|---|
| Azure Kubernetes Service (AKS) | Cluster management, node pool patching, and control-plane availability are entirely self-managed. Violates Principle VIII (prefer managed services). Justified only if ACA capabilities are insufficient — not the case here. |
| Azure Container Instances (ACI) | No built-in orchestration, scaling, or health management. Each agent restart must be manually triggered. Cannot satisfy FR-003 (lifecycle state tracking) or FR-004 (rolling updates) without significant custom code. |
| Azure Functions (Consumption) | Cold-start latency incompatible with SC-003 (≤5 s p95). No persistent-process model suitable for streaming consumers. |

---

## 2. Messaging Layer — Azure Service Bus vs Azure Event Hubs vs Azure Event Grid

**Decision**: **Azure Service Bus Premium tier**

**Rationale**:
- Provides true topic-based pub/sub with multiple independent subscriptions per topic — exactly maps to FR-005 (topic-based pub/sub).
- Dead-letter queues (DLQ) satisfy FR-007 (at-least-once delivery with retry) and provide explicit failure visibility to operations.
- Message sessions support ordered delivery per partition (FR-008).
- Configurable message time-to-live satisfies FR-009 (72 h default retention).
- Message lock/peek-lock pattern prevents message loss during consumer failure (FR-007).
- Premium tier provides: VNet integration (FR-019 in-transit encryption within private network), 1 MB message size (adequate for normalized datasets), dedicated capacity (consistent latency for SC-003), and zone-redundancy (SC-009).
- Built-in Azure Monitor integration for queue depth, consumer lag, and DLQ alerts (FR-014, FR-016).

**Alternatives Considered**:

| Alternative | Reason Rejected |
|---|---|
| Azure Service Bus Standard | 256 KB message size limit too small for normalized crop/climate datasets. No VNet integration. No zone-redundancy. |
| Azure Event Hubs | Designed for high-throughput log/telemetry streaming, not request-response or guaranteed delivery. Consumer group model is partition-based; no dead-letter queues. Retention-based replay but not configurable per-topic retention (FR-009). |
| Azure Event Grid | Push-only HTTP delivery with no consumer-side buffering. Cannot guarantee at-least-once delivery for offline consumers (FR-007). Ordering not guaranteed. |
| Apache Kafka on Confluent Cloud | Self-managed or third-party SaaS. Not Azure-native; violates Principle VIII unless a functional gap exists. No functional gap found. |

---

## 3. Configuration Management — Azure App Configuration vs Azure Key Vault vs Custom DB

**Decision**: **Azure App Configuration** (secrets in Azure Key Vault via Key Vault references)

**Rationale**:
- Native hierarchical key labelling maps directly to the three-tier config model: system defaults (no label), region overrides (`region:<id>`), village overrides (`village:<id>`). Satisfies FR-010 with zero custom code.
- Change notification via Azure Event Grid / App Configuration change feed enables agents to receive runtime updates within seconds — well within the 60 s target of SC-005.
- Audit log of configuration changes is provided by Azure Activity Log and App Configuration's built-in change history, satisfying FR-012 (who, what, when, previous value).
- Key Vault references allow secrets (connection strings, API keys) to be stored securely in Key Vault while configuration entries reference them transparently — no plaintext secrets in config store.
- SDK available for Python, .NET, Java, JavaScript — compatible with agent SDK (Python 3.12).

**Alternatives Considered**:

| Alternative | Reason Rejected |
|---|---|
| Azure Key Vault alone | Designed for secrets, not general configuration. No label-based hierarchy. Change notification not designed for high-frequency config polling (SC-005). |
| Environment variables per container | Cannot be updated at runtime without container restart (violates FR-011). No audit trail. No hierarchy support. |
| Custom PostgreSQL / Cosmos DB config store | Self-managed, requires schema design, change-notification implementation, audit-log implementation. Violates Principle VIII (prefer managed services). |
| Azure App Service Configuration | Tied to App Service; not available to Container Apps without workarounds. |

---

## 4. Agent Registry — Storage Backend for A2A Agent Cards

**Decision**: **Azure Table Storage** (registry state) + **Azure Container Registry** (agent images) + **Registry API microservice** (FastAPI on Azure Container Apps)

**Rationale**:
- Agent Cards are small JSON documents (~2–5 KB). Azure Table Storage provides cheap, durable key-value storage with millisecond reads — no relational model needed.
- Table Storage is already provisioned as part of the Azure Storage account used for datasets (FR-022), so no additional service.
- Registry API (FastAPI) is a thin CRUD layer over Table Storage, exposing the A2A-compliant REST endpoints. Deployed as a Container App for consistent lifecycle management.
- Azure Container Registry stores agent container images. Managed geo-redundant registry with vulnerability scanning (Microsoft Defender for Containers).

**Alternatives Considered**:

| Alternative | Reason Rejected |
|---|---|
| Azure Cosmos DB | Overkill for small document count (≤50 agent cards). Significant cost increase. Principle VIII mandates selecting the option with lower overhead when both fulfill requirements. |
| Azure API Management + custom registry | Adds APIM operational overhead without adding functional value at MVP scale. |
| In-memory registry (no persistence) | Cannot satisfy SC-008 (registry restored after full platform restart within 10 min). |

---

## 5. Observability — Azure Monitor vs Third-Party (Datadog, Grafana Cloud)

**Decision**: **Azure Monitor + Log Analytics Workspace + Application Insights**

**Rationale**:
- Azure Monitor is the native observability platform for all Azure services — zero integration cost for Service Bus metrics, Container Apps metrics, App Configuration changes.
- Log Analytics Workspace aggregates structured logs from all platform components, supporting cross-agent KQL queries with correlation IDs (FR-015).
- Application Insights provides distributed tracing for agent SDK calls, dependency tracking, and live metrics (FR-013, FR-014).
- Azure Monitor Alerts satisfy FR-016 (configurable alerting rules) with built-in action groups (email, webhook, Teams notification).
- Azure Workbooks provide the health dashboard described in User Story 3 without custom dashboard development.
- Zero additional SaaS cost — included in Azure consumption pricing.

**Alternatives Considered**:

| Alternative | Reason Rejected |
|---|---|
| Grafana Cloud + Prometheus | Not Azure-native; requires Prometheus exporter sidecars in Container Apps. Additional SaaS dependency. Violates Principle VIII unless a functional gap exists. |
| Datadog | Third-party SaaS; additional cost, data egress, vendor dependency. No functional gap over Azure Monitor at MVP scale. |
| Azure Managed Grafana | Acceptable complement to Log Analytics for dashboards, but not a replacement. Can be added in Phase 2 if Azure Workbooks prove insufficient. |

---

## 6. Authentication & Authorization — Identity Model

**Decision**: **Microsoft Entra ID with System-Assigned Managed Identities per Container App**

**Rationale**:
- Managed identities eliminate credential management entirely — no service principal secrets to rotate or store (Constitution Principle VIII: minimize operational overhead).
- Each Container App gets a unique system-assigned identity, satisfying FR-017 (agent authentication) and enabling per-agent RBAC scoping.
- Azure Service Bus supports Entra ID RBAC natively — agents receive `Azure Service Bus Data Sender` / `Azure Service Bus Data Receiver` roles scoped to specific topics, satisfying FR-018 (topic-level authorization).
- Azure App Configuration supports Entra ID RBAC — agents get `App Configuration Data Reader` role; admins get `App Configuration Data Owner`.
- All auth events are captured in Microsoft Entra sign-in logs and forwarded to Log Analytics (FR-021).

**Alternatives Considered**:

| Alternative | Reason Rejected |
|---|---|
| Connection string / SAS token auth | Secrets require rotation, secure storage, and distribution. More operational burden than managed identities. |
| OAuth2 client credentials (custom IdP) | Custom IdP is self-managed; violates Principle VIII. Entra ID fulfills the same requirement as a managed service. |
| mTLS-only (no identity broker) | Lacks fine-grained RBAC for topic-level authorization (FR-018). Certificate rotation adds operational burden. |

---

## 7. Dataset Storage — Blob Storage vs Azure Data Lake Storage vs Azure SQL

**Decision**: **Azure Blob Storage (ADLS Gen2-compatible flat namespace)** for datasets; **Azure Table Storage** for registry/metadata

**Rationale**:
- Blob Storage with hierarchical namespace (ADLS Gen2 compatible) satisfies FR-022/FR-023 (versioned datasets associated with producing agent). Path convention: `datasets/{agent-id}/{schema-version}/{timestamp}/`.
- No relational model needed for raw normalized datasets — agents write Parquet/JSON blobs; downstream agents read by path.
- Built-in versioning via Blob versioning or immutable storage policies.
- Entra ID RBAC controls per-container access (dataset isolation per agent).
- Microsoft Fabric integration (Constitution Principle VIII) is native to ADLS Gen2-compatible storage — datasets are immediately consumable by Fabric pipelines in Phase 2.

**Alternatives Considered**:

| Alternative | Reason Rejected |
|---|---|
| Azure SQL Database | Structured relational model inappropriate for heterogeneous agent dataset formats (crop sensor JSON, weather Parquet, market CSV). Schema evolution burden. |
| Azure Cosmos DB | No-SQL document store; adequate for small documents but expensive for large binary payloads. Not optimized for batch reads. |
| Azure Data Lake Storage Gen2 (standalone) | ADLS Gen2 is the hierarchical-namespace feature of Azure Blob Storage — not a separate service. Enabling this on the Blob Storage account gives identical capability. |

---

## 8. A2A Protocol Version & AgentCard Schema

**Decision**: **A2A Protocol v0.2.x** (current stable draft as of Q1 2026)

**Key schema decisions**:
- `supportedInterfaces[]` array (not deprecated `url` field) — each entry defines protocol (HTTP/gRPC) and base URL.
- `securitySchemes` + `securityRequirements` (OpenAPI 3.1 pattern, not `authentication` field).
- `skills[].tags` is **required** — used for capability filtering in registry queries.
- Agent Card versioned using `version` field (semver string).
- `capabilities.streaming` flag set for agents that support Server-Sent Events.

**Rationale**: A2A v0.2.x is the current Google-backed open standard for agent interoperability. Using the correct field names (`supportedInterfaces`, `securitySchemes`) ensures forward compatibility with A2A-compliant tooling (Microsoft Copilot Studio, Vertex AI agent ecosystem). Incorrect field names (`url`, `authentication`) are v0.1.x and are not forward-compatible.

---

## Summary Decision Table

| Requirement | Azure Service Selected | Tier |
|---|---|---|
| Container runtime (FR-003a, FR-004) | Azure Container Apps | Consumption + Dedicated (prod) |
| Messaging (FR-005–FR-009b) | Azure Service Bus | Premium |
| Configuration (FR-010–FR-012) | Azure App Configuration | Standard |
| Secrets | Azure Key Vault | Standard |
| Container registry | Azure Container Registry | Standard |
| Agent registry storage | Azure Table Storage | Standard LRS |
| Dataset storage (FR-022, FR-023) | Azure Blob Storage (ADLS Gen2) | Standard ZRS |
| Observability (FR-013–FR-016) | Azure Monitor + Log Analytics + App Insights | Pay-as-you-go |
| Authentication (FR-017–FR-021) | Microsoft Entra ID + Managed Identities | Included |
| Agent registry API | FastAPI on Azure Container Apps | Same ACA environment |
