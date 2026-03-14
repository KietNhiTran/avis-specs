# Data Model: Platform Infrastructure & Agent Runtime

**Spec**: S01 — Platform Infrastructure & Agent Runtime  
**Branch**: `001-platform-infra-runtime`  
**Date**: 2026-03-13  
**Phase**: Phase 1 — Design

---

## Overview

This document defines the canonical entities, their fields, validation rules, relationships,
and state transitions for the AVIS Platform Infrastructure & Agent Runtime (S01). These entities
are persisted in Azure Cosmos DB (agent registry, audit log), Azure App Configuration
(configuration entries), and Azure Blob Storage (stored datasets). In-flight entities (messages)
exist only on the Azure Service Bus and are not stored beyond their configured TTL.

---

## Entity 1: Agent

The deployable unit of intelligence. Each AVIS agent runs in its own Azure Container App and
is represented in the agent registry as an `Agent` record.

### Fields

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `agentId` | `string` | ✅ | `^[a-z0-9-]{3,64}$`; globally unique across the platform | Stable, human-readable identifier (e.g., `climate-risk-agent`) |
| `version` | `string` | ✅ | Semantic version `^[0-9]+\.[0-9]+\.[0-9]+$` | Agent software version (e.g., `1.0.0`) |
| `displayName` | `string` | ✅ | 1–120 characters | Human-readable name shown in dashboards |
| `description` | `string` | ✅ | 1–500 characters | What this agent does (single-role per Principle II) |
| `status` | `enum` | ✅ | See state machine below | Current lifecycle state |
| `agentCardUrl` | `string` | ✅ | Valid HTTPS URL | URL to this agent's published A2A Agent Card |
| `containerAppName` | `string` | ✅ | Azure Container App resource name | Backing ACA resource identifier |
| `registeredAt` | `datetime` | ✅ | ISO 8601 UTC | Timestamp of first registration |
| `lastHeartbeatAt` | `datetime` | optional | ISO 8601 UTC | Last confirmed liveness check timestamp |
| `resourceLimits` | `object` | ✅ | See nested fields below | Enforced CPU/memory quotas |
| `resourceLimits.cpuCores` | `number` | ✅ | 0.25 – 4.0 | Max vCPU allocated to this agent |
| `resourceLimits.memoryGb` | `number` | ✅ | 0.5 – 8.0 | Max memory (GiB) allocated |
| `authorizedTopics` | `string[]` | ✅ | At least 1 entry; each matches `^[a-z0-9-/]{3,128}$` | Topics this agent is authorized to publish to or subscribe from |
| `ownedBy` | `string` | ✅ | Azure Managed Identity resource ID | Identity used by this agent for authentication |
| `metadata` | `object` | optional | Free-form key-value pairs | Custom labels, e.g., `{"region": "SEA", "tier": "domain"}` |

### Agent Lifecycle State Machine

```
          ┌─────────────────────────────────┐
          │                                 │
  [Registration] ─► STARTING ─► ACTIVE ◄───┘ (heartbeat restored)
                        │          │
                        │          ├──► INACTIVE  (graceful shutdown)
                        │          │        │
                        │          └──► ERROR  ◄── (messaging unavailable per FR-009b,
                        │                │          health check failed)
                        │                │
                        └────────────────┴──► STOPPED  (deregistered / removed)
```

| Transition | Trigger | Notes |
|---|---|---|
| → `STARTING` | Agent registration API call | Platform allocates resources |
| `STARTING` → `ACTIVE` | Container App liveness probe passes | Agent is ready to process messages |
| `ACTIVE` → `INACTIVE` | Graceful shutdown signal received | Agent completes in-flight messages then stops |
| `ACTIVE` → `ERROR` | Health check fails; messaging layer unreachable (FR-009b) | Alert raised to ops team |
| `ERROR` → `ACTIVE` | Messaging restored + health probe passes | Automatic recovery |
| `INACTIVE` → `ACTIVE` | Restart triggered (new revision deployed) | FR-004 rolling update |
| `INACTIVE` / `ERROR` → `STOPPED` | Explicit deregistration via API | Resources deallocated |

### Validation Rules

- `agentId` must be globally unique across all registered agents. Uniqueness is enforced at
  the registry API layer: the `POST /agents` handler checks for an existing non-`STOPPED`
  agent with the same `agentId` and returns `409 Conflict` if one exists, preventing duplicate
  registrations. Within Cosmos DB, the `id` field (`{agentId}#{version}`) ensures each
  `{agentId, version}` pair is unique within its logical partition.
- An agent cannot transition from `STOPPED` back to any other state; a new registration is required.
- `authorizedTopics` must match exactly the topic names provisioned in Service Bus; validated
  at registration time against the live Service Bus namespace.
- `resourceLimits.cpuCores` + `resourceLimits.memoryGb` must not exceed the platform-wide
  per-agent quota (configurable system default: 2.0 vCPU / 4.0 GiB).

### Storage

- **Primary store**: Azure Cosmos DB, database `avis-platform`, container `agent-registry`
- **Partition key**: `/agentId`
- **Cosmos DB document id**: `{agentId}#{version}` (supports multi-version storage)

---

## Entity 2: Agent Card (A2A Protocol Artifact)

The A2A Agent Card is a JSON document published by each agent at `GET /.well-known/agent-card.json`.
It conforms to the **official A2A protocol Agent Card specification v1.0.0** ([a2a-protocol.org/latest/specification/#441-agentcard](https://a2a-protocol.org/latest/specification/#441-agentcard))
and extends it with AVIS platform fields for Azure Service Bus topic bindings and data contract
references. It is the primary artifact for runtime discovery and schema compatibility negotiation
per the A2A (Agent-to-Agent) protocol (FR-001, FR-002).

> **A2A discovery**: The standard well-known path is `/.well-known/agent-card.json` per [RFC 8615](https://datatracker.ietf.org/doc/html/rfc8615).
> AVIS also supports curated registry-based discovery via `GET /agents/{agentId}/card` (registry internal lookup).

### Fields

#### Standard A2A Fields (required by the A2A protocol specification v1.0.0)

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `name` | `string` | ✅ | 1–120 characters | Human-readable agent name |
| `description` | `string` | ✅ | 1–500 characters | What this agent does |
| `version` | `string` | ✅ | Semantic version | Agent software version |
| `supportedInterfaces` | `AgentInterface[]` | ✅ | At least 1 | Ordered list of A2A interfaces. Each declares `url` (HTTPS base URL), `protocolBinding` (`JSONRPC`/`GRPC`/`HTTP+JSON`), and `protocolVersion` (`"1.0"`). AVIS agents use `JSONRPC`. The agent's `/.well-known/agent-card.json` is served at the `url` of the first interface. |
| `capabilities` | `object` | ✅ | Boolean flags | Protocol feature flags: `streaming`, `pushNotifications`, `extendedAgentCard`. AVIS agents set `streaming: false` and `pushNotifications: false` (async delivery via Service Bus). |
| `defaultInputModes` | `string[]` | ✅ | MIME types | Default input MIME types accepted across all skills (e.g., `["application/json"]`) |
| `defaultOutputModes` | `string[]` | ✅ | MIME types | Default output MIME types produced across all skills |
| `skills` | `AgentSkill[]` | ✅ | At least 1 | Discrete capabilities; each skill requires `id`, `name`, `description`, and **`tags`** (required by spec for skill-based discovery) |
| `securitySchemes` | `map<string, SecurityScheme>` | optional | OpenAPI 3.2 style | Security scheme definitions (e.g., `BearerAuth` → HTTP bearer JWT). AVIS agents declare `BearerAuth` backed by Azure Entra ID. |
| `securityRequirements` | `SecurityRequirement[]` | optional | Maps scheme name to scopes | Global security requirements (e.g., `[{"BearerAuth": []}]`). |

#### AVIS Platform Extension Fields

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | `string` | ✅ | `{agentId}@{version}` (e.g., `climate-risk-agent@1.0.0`) | Unique Agent Card identifier |
| `agentId` | `string` | ✅ | Matches parent Agent.agentId | Owning agent identifier; globally unique, enforced at registry onboarding |
| `inputSchemas` | `DataContractRef[]` | ✅ | At least 1 entry | Service Bus payload schemas this agent consumes |
| `outputSchemas` | `DataContractRef[]` | ✅ | At least 1 entry | Service Bus payload schemas this agent produces |
| `supportedTopics` | `TopicBinding[]` | ✅ | At least 1 entry | Topic names + roles (publisher/subscriber) |
| `publishedAt` | `datetime` | ✅ | ISO 8601 UTC | When this card was published |
| `expiresAt` | `datetime` | optional | ISO 8601 UTC; > `publishedAt` | TTL for this card version; set by Cosmos DB document TTL |

### DataContractRef (nested object)

| Field | Type | Required | Description |
|---|---|---|---|
| `schemaId` | `string` | ✅ | Stable schema identifier (e.g., `climate-advisory-v1`) |
| `schemaVersion` | `string` | ✅ | Semantic version of the schema |
| `schemaUrl` | `string` | optional | URL to the JSON Schema file for validation |
| `compatibleVersions` | `string[]` | optional | Earlier schema versions this agent can also handle |

### TopicBinding (nested object)

| Field | Type | Required | Description |
|---|---|---|---|
| `topicName` | `string` | ✅ | Matches Service Bus topic name |
| `role` | `enum` | ✅ | `publisher` or `subscriber` |
| `subscriptionName` | `string` | conditional | Required when `role` is `subscriber` |

### Validation Rules

- `inputSchemas` and `outputSchemas` must each have at least one entry; agents with no I/O
  produce or consume at least a heartbeat schema.
- `supportedInterfaces[0].url` must be reachable from within the ACA Environment at registration time; the registry pings `GET {url}/.well-known/agent-card.json` to confirm liveness.
- `expiresAt` is automatically set to 30 days after `publishedAt` if not specified; the registry
  garbage-collects expired cards to keep the registry current.

### Storage

- **Primary store**: Azure Cosmos DB, database `avis-platform`, container `agent-cards`
- **Partition key**: `/agentId`
- **Document TTL**: Configurable per card; default 30 days after publication

---

## Entity 3: Data Contract

A versioned schema definition for messages produced or consumed by an agent. Data Contracts
are referenced within Agent Cards and validated during A2A discovery. The canonical schema
is stored as a JSON Schema file in Azure Blob Storage.

### Fields

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `schemaId` | `string` | ✅ | `^[a-z0-9-]{3,64}$`; unique across all contracts | Stable schema identifier (e.g., `climate-advisory`) |
| `schemaVersion` | `string` | ✅ | Semantic version | Version of this contract |
| `title` | `string` | ✅ | 1–120 characters | Human-readable schema name |
| `description` | `string` | ✅ | 1–500 characters | What data this contract describes |
| `producingAgent` | `string` | ✅ | Matches Agent.agentId | Agent that produces this schema |
| `jsonSchemaUrl` | `string` | ✅ | Valid HTTPS URL to Blob Storage | Location of the canonical JSON Schema file |
| `topicName` | `string` | ✅ | Matches Service Bus topic | Topic on which this schema is exchanged |
| `createdAt` | `datetime` | ✅ | ISO 8601 UTC | When this contract version was created |
| `deprecatedAt` | `datetime` | optional | ISO 8601 UTC | When this version was superseded |
| `status` | `enum` | ✅ | `active`, `deprecated`, `retired` | Lifecycle state of this contract version |

### Storage

- **Schema files**: Azure Blob Storage, container `data-contracts/{schemaId}/{schemaVersion}/schema.json`
- **Registry metadata**: Azure Cosmos DB, database `avis-platform`, container `data-contracts`
- **Partition key**: `/schemaId`

---

## Entity 4: Topic

Represents a named channel on the Azure Service Bus messaging layer. Topics define
routing, retention, and partitioning configuration. Topic configuration is managed as
infrastructure-as-code (Bicep) and reflected in App Configuration.

### Fields

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `topicName` | `string` | ✅ | `^[a-z0-9-]{3,128}$`; matches Service Bus topic name | Unique topic identifier |
| `description` | `string` | ✅ | 1–500 characters | What data flows on this topic |
| `retentionHours` | `integer` | ✅ | 1–336 (14 days); default 72 | Message retention period in hours (FR-009) |
| `maxSizeGb` | `integer` | ✅ | 1–80 (Standard tier); default 5 | Maximum topic storage size in GB (FR-009a) |
| `alertThresholdPct` | `integer` | ✅ | 1–100; default 80 | Alert fires when utilization reaches this % (FR-009a) |
| `partitionCount` | `integer` | ✅ | 1–2048; default 1 for ordered topics | Number of partitions |
| `sessionEnabled` | `boolean` | ✅ | Default `true` | Enables ordering sessions (FR-008) |
| `publishers` | `string[]` | ✅ | Agent IDs authorized to publish | Controls RBAC role assignment at provisioning time |
| `subscribers` | `TopicSubscription[]` | ✅ | At least 1 entry | Named subscriptions with consumer agent mapping |

### TopicSubscription (nested object)

| Field | Type | Required | Description |
|---|---|---|---|
| `subscriptionName` | `string` | ✅ | Unique within topic |
| `subscribingAgent` | `string` | ✅ | Matches Agent.agentId |
| `filterExpression` | `string` | optional | SQL filter expression for selective subscription |
| `deadLetterOnFilterEvalErrors` | `boolean` | ✅ | Default `true` |
| `maxDeliveryCount` | `integer` | ✅ | Default 10; max retry before DLQ routing |
| `lockDurationSeconds` | `integer` | ✅ | Default 60; message processing deadline |

### Storage

- **Infrastructure**: Azure Bicep (Bicep module `service-bus.bicep`) — topics are provisioned as code
- **Configuration mirror**: Azure App Configuration (key `messaging/topics/{topicName}/...`) for
  runtime-queryable topic metadata

---

## Entity 5: Message (In-Flight)

A unit of inter-agent communication. Messages are not persisted in Cosmos DB; they exist on
the Service Bus topic for their configured TTL. The envelope schema is enforced by the agent
SDK at publish time.

> **Contract reference**: The canonical JSON Schema for the message envelope is defined in
> [`contracts/message-envelope.schema.json`](./contracts/message-envelope.schema.json).
> That file is the authoritative validation source; this section describes the fields and
> their semantics for design and implementation guidance.

### Message Envelope Fields

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `messageId` | `string` | ✅ | UUID v4; set by Service Bus if not provided | Globally unique message identifier |
| `sourceAgentId` | `string` | ✅ | Matches Agent.agentId | Agent that published this message |
| `correlationId` | `string` | ✅ | W3C Trace Context `traceparent` format | Enables cross-agent log correlation (FR-015) |
| `timestamp` | `string` | ✅ | ISO 8601 UTC | Message publication time |
| `schemaVersion` | `string` | ✅ | Semantic version of the payload schema | Used by consumers for schema compatibility check |
| `schemaId` | `string` | ✅ | Matches DataContract.schemaId | Schema identifier for the payload |
| `topicName` | `string` | ✅ | Matches Topic.topicName | Topic on which this message is published |
| `sessionId` | `string` | ✅ | Set to `topicName` for ordering; `messageId` if no ordering needed | Service Bus session key for ordered delivery (FR-008) |
| `payload` | `object` | ✅ | Must conform to the JSON Schema at `schemaId@schemaVersion` | Message content |
| `traceContext` | `object` | optional | W3C Trace Context headers | For distributed tracing propagation |

### Validation Rules

- `correlationId` must be propagated from the incoming message when an agent is forwarding or
  transforming data, enabling end-to-end trace reconstruction in Application Insights.
- `payload` must be validated against the JSON Schema referenced by `schemaId` + `schemaVersion`
  before publishing; the SDK rejects malformed payloads with a `PayloadValidationError`.
- `sessionId` must be set consistently for all messages on ordered topics; the SDK sets this
  automatically based on topic configuration.

### Dead-Letter Queue (DLQ) Behavior

When a message exceeds `maxDeliveryCount` retries, Service Bus routes it to the topic's DLQ.
The platform emits an Application Insights alert event on every DLQ arrival. Operations team
queries the DLQ via Azure Monitor Log Analytics or the health API.

---

## Entity 6: Configuration Entry

A key-value configuration setting scoped to system, region, or village level. Persisted in
Azure App Configuration.

### Fields

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `key` | `string` | ✅ | Hierarchical path, e.g., `messaging/default-ttl-hours` | Setting identifier |
| `value` | `string` | ✅ | UTF-8 string; JSON-encoded for complex values | Setting value (strings, numbers, JSON objects) |
| `scope` | `enum` | ✅ | `system`, `region`, `village` | Hierarchy level |
| `scopeId` | `string` | conditional | Required for `region` and `village` scope | Region or village identifier |
| `label` | `string` | ✅ (computed) | Format: `system`, `region:{scopeId}`, `village:{scopeId}` | App Configuration label (computed from scope + scopeId) |
| `contentType` | `string` | optional | MIME type; `application/json` for structured values | Signals value format to consumers |
| `isKeyVaultRef` | `boolean` | optional | Default `false` | If `true`, value is a Key Vault secret URI |

### Resolution Order

When an agent queries a configuration key, the SDK resolves overrides in descending specificity:

```
village:{village-id}  →  region:{region-id}  →  system
```

If a village-level value exists, it takes precedence over region and system. If no village-level
value exists, the region-level value is returned. If neither exists, the system-level default
is returned. If none of the three levels has a value, the SDK returns `None` and the agent
uses its compiled-in fallback (as documented in its Agent Card).

### Storage

- **Primary store**: Azure App Configuration (Standard tier)
- **Audit log**: Azure Activity Log (automatic) + optionally streamed to Cosmos DB container
  `config-audit-log` for custom querying (see AuditLogEntry below)

---

## Entity 7: Audit Log Entry

An immutable record of a configuration change, satisfying FR-012. Written to Cosmos DB for
queryable audit history beyond Azure Activity Log's 90-day retention.

### Fields

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | `string` | ✅ | UUID v4 | Unique entry identifier |
| `eventType` | `enum` | ✅ | `config.created`, `config.updated`, `config.deleted` | Type of change |
| `key` | `string` | ✅ | Matches ConfigurationEntry.key | Which configuration key changed |
| `label` | `string` | ✅ | Matches ConfigurationEntry.label | Which scope changed |
| `actorIdentity` | `string` | ✅ | Entra ID UPN or Managed Identity object ID | Who made the change (FR-012) |
| `actorType` | `enum` | ✅ | `user`, `service-principal`, `managed-identity` | Type of actor |
| `previousValue` | `string` | optional | Null for `config.created` events | Value before the change (FR-012) |
| `newValue` | `string` | optional | Null for `config.deleted` events | Value after the change (FR-012) |
| `timestamp` | `datetime` | ✅ | ISO 8601 UTC | When the change was made (FR-012) |
| `correlationId` | `string` | optional | W3C `traceparent` or workflow ID | Traces the change to a workflow or deployment |

### Storage

- **Primary store**: Azure Cosmos DB, database `avis-platform`, container `config-audit-log`
- **Partition key**: `/key` (query by configuration key)
- **TTL**: None (audit logs are retained indefinitely; apply Cosmos DB archival policy separately)

---

## Entity 8: Stored Dataset

A versioned normalized dataset blob produced by an agent and stored in Azure Blob Storage,
satisfying FR-022 and FR-023.

### Blob Path Convention

```
{container}/{agentId}/{schemaId}/{year}/{month}/{day}/{correlationId}-{timestamp}.json

Example:
  normalized-datasets/climate-risk-agent/climate-advisory/2026/03/13/
      workflow-1234-20260313T143000Z.json
```

### Blob Metadata Properties (set at upload time)

| Metadata Key | Value Description |
|---|---|
| `producing-agent-id` | Matches Agent.agentId (FR-023) |
| `schema-version` | Data contract schema version (FR-023) |
| `schema-id` | Matches DataContract.schemaId |
| `produced-at` | ISO 8601 UTC timestamp (FR-023) |
| `correlation-id` | W3C `traceparent` value for trace linkage (FR-015) |
| `village-id` | Village this dataset pertains to (supports data sovereignty in S02) |
| `region-id` | Region this dataset pertains to |

### Access Control

- Blobs are read-write only to the producing agent's Managed Identity (`Storage Blob Data Contributor`).
- Consuming agents receive read-only access (`Storage Blob Data Reader`) scoped to their
  authorized container paths. Paths are provisioned in Bicep role assignments.
- **Encryption at rest**: Azure SSE with platform-managed keys by default (FR-020). All blobs
  in this storage account are encrypted automatically.

---

## Entity Relationship Diagram

```
Agent ──── has ──────────► AgentCard
  │                           │
  │ authorized to              │ references
  │                            ▼
  │                       DataContract ──── schema stored in ──► StoredDataset (Blob)
  │
  │ publishes/subscribes to
  ▼
 Topic ──── carries ────────► Message (in-flight on Service Bus)
              │
              └── envelope field: schemaId resolves to ──► DataContract

ConfigurationEntry ──── scoped to ──► (system / region / village)
ConfigurationEntry ──── on change ──► AuditLogEntry
```

---

## State Transition Summary

| Entity | States | Terminal State |
|---|---|---|
| Agent | `STARTING` → `ACTIVE` → `INACTIVE` / `ERROR` → `STOPPED` | `STOPPED` |
| DataContract | `active` → `deprecated` → `retired` | `retired` |
| AgentCard | Published (active) → expired (auto-TTL) | TTL expiry |
| ConfigurationEntry | Created → Updated → Deleted | Deleted |
| Stored Dataset | Written → Archived (lifecycle policy) → Deleted | Deleted |

---

## Cosmos DB Container Summary

| Container | Partition Key | Primary Entities | Approximate Size (Phase 1) |
|---|---|---|---|
| `agent-registry` | `/agentId` | Agent lifecycle records | < 1 MB (15 agents) |
| `agent-cards` | `/agentId` | A2A Agent Cards (multi-version) | < 5 MB |
| `data-contracts` | `/schemaId` | DataContract metadata records | < 2 MB |
| `config-audit-log` | `/key` | AuditLogEntry records | < 100 MB/year |
