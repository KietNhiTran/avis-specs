# Data Model: Platform Infrastructure & Agent Runtime

**Phase**: 1 — Design & Contracts  
**Date**: 2026-03-14  
**Feature**: 001-platform-infra-runtime  
**Storage**: Azure Table Storage (registry index + audit log), Microsoft Fabric OneLake (datasets), Azure Service Bus (messages), Azure App Configuration (config entries)

---

## Entity Overview

```
┌──────────────┐     1..*  ┌────────────────┐
│    Agent     │──────────▶│   AgentCard    │  (A2A v1.0, served at /.well-known/agent-card.json)
└──────┬───────┘           └────────────────┘
       │ 1
       │ publishes to / subscribes from
       ▼ *
┌──────────────┐  1     *  ┌────────────────┐
│    Topic     │──────────▶│    Message     │  (envelope + payload on Service Bus)
└──────────────┘           └────────────────┘

┌──────────────┐
│ConfigEntry   │  (scoped: system / region / village)
└──────┬───────┘
       │ 1
       │ creates
       ▼ *
┌──────────────────┐
│ ConfigAuditEvent │
└──────────────────┘

┌──────────────┐
│  HealthEvent │  (emitted by agent heartbeat → Log Analytics)
└──────────────┘

┌──────────────┐
│AgentDataset  │  (normalised outputs stored in OneLake, Delta format)
└──────────────┘
```

---

## Entity Definitions

### 1. Agent

The central deployable unit. Each agent has exactly one current lifecycle state and one registered Agent Card.

**Storage**: Azure Table Storage  
**Partition key**: `AgentId` (UUID v4)  
**Row key**: `"AGENT"`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `agentId` | `string (UUID v4)` | ✅ | Globally unique agent identifier. Immutable once assigned. |
| `name` | `string (1–100 chars)` | ✅ | Human-readable name (e.g., `"climate-risk-agent"`). |
| `version` | `string (SemVer)` | ✅ | Agent software version (e.g., `"1.0.0"`). |
| `status` | `enum` | ✅ | Lifecycle state. See State Machine below. |
| `agentCardUrl` | `string (HTTPS URL)` | ✅ | URL to agent's `/.well-known/agent-card.json` endpoint. |
| `containerImage` | `string` | ✅ | ACR image reference (e.g., `avisacr.azurecr.io/climate-risk:1.0.0`). |
| `resourceLimitsCpu` | `string` | ✅ | ACA CPU limit (e.g., `"0.5"`). |
| `resourceLimitsMemoryMb` | `integer` | ✅ | ACA memory limit in MB (e.g., `512`). |
| `registeredAt` | `datetime (ISO 8601 UTC)` | ✅ | Timestamp when agent was first registered. |
| `updatedAt` | `datetime (ISO 8601 UTC)` | ✅ | Last status change timestamp. |
| `registeredBy` | `string` | ✅ | Entra ID object ID of registering principal. |
| `publishedTopics` | `string[]` | ✅ | Service Bus topic names this agent publishes to. |
| `subscribedTopics` | `string[]` | ✅ | Service Bus topic names this agent subscribes to. |
| `tags` | `map<string, string>` | ❌ | Arbitrary metadata (e.g., `{"region": "sea", "village": "v001"}`). |

**Validation Rules**:
- `agentId` MUST be a valid UUID v4. Immutable after creation.
- `version` MUST follow SemVer (MAJOR.MINOR.PATCH).
- `agentCardUrl` MUST be a valid HTTPS URL. Platform fetches and validates card on registration.
- `resourceLimitsCpu` MUST be one of the ACA-supported values (`"0.25"`, `"0.5"`, `"0.75"`, `"1.0"`, `"1.25"`, `"1.5"`, `"1.75"`, `"2.0"`).
- `publishedTopics` and `subscribedTopics` MUST reference topics that exist in the platform registry. Verified at registration.

#### Agent Lifecycle State Machine

```
          [register]               [start]
PENDING ──────────────▶ STARTING ──────────▶ ACTIVE
   │                        │                   │
   │ [reject]        [fail] │             [fail]│ [stop]
   ▼                        ▼                   ▼
REJECTED                  ERROR ◀──────── INACTIVE
                            │
                     [recover] │
                               ▼
                            ACTIVE
```

| State | Description |
|-------|-------------|
| `pending` | Registered but not yet started. Resources being allocated. |
| `starting` | Container starting up. Awaiting first heartbeat. |
| `active` | Running normally. Receiving/publishing messages. |
| `inactive` | Gracefully stopped. Registration retained. |
| `error` | Runtime failure. Alerts raised. Messaging suspended. |
| `stopped` | Permanently deregistered. Record retained for audit. |
| `rejected` | Registration rejected due to schema validation failure. |

---

### 2. AgentCard

A2A v1.0 artefact. Served live by the agent at `/.well-known/agent-card.json`. The registry caches a resolved copy in Table Storage.

**Storage**: Azure Table Storage (cached copy)  
**Partition key**: `AgentId` (UUID v4)  
**Row key**: `"AGENTCARD"`

| Field | Type | Required | A2A v1.0 Field | Description |
|-------|------|----------|----------------|-------------|
| `protocolVersion` | `string` (`"1.0"`) | ✅ | `protocolVersion` | MUST be `"1.0"` |
| `id` | `string (UUID v4)` | ✅ | `id` | Agent identifier — MUST match `Agent.agentId` |
| `name` | `string` | ✅ | `name` | Display name |
| `version` | `string (SemVer)` | ✅ | `version` | Agent software version |
| `description` | `string` | ✅ | `description` | Human-readable description of capabilities |
| `supportedInterfaces` | `Interface[]` | ✅ | `supportedInterfaces` | Communication interfaces. NOT `url`. |
| `skills` | `Skill[]` | ✅ | `skills` | Declared skills. Each MUST include `tags: string[]`. |
| `securitySchemes` | `map<string, SecurityScheme>` | ✅ | `securitySchemes` | NOT `authentication`. Follows OpenAPI 3.x model. |
| `securityRequirements` | `SecurityRequirement[]` | ✅ | `securityRequirements` | Which schemes callers must satisfy |
| `cachedAt` | `datetime` | ✅ | — | Platform-added: when registry last refreshed this card |

**Interface object**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `string` | ✅ | Interface type: `"https"` (sync REST), `"azure-service-bus"` (async pub/sub) |
| `endpoint` | `string (URL)` | ✅ | Fully qualified endpoint for this interface |
| `version` | `string` | ❌ | Interface protocol version |

**Skill object**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | ✅ | Unique skill identifier within this agent |
| `name` | `string` | ✅ | Human-readable skill name |
| `description` | `string` | ❌ | What the skill does |
| `tags` | `string[]` | ✅ | **REQUIRED by A2A v1.0** — e.g., `["messaging", "climate-risk", "publish"]` |
| `inputSchema` | `object (JSON Schema)` | ❌ | Input data contract (inline JSON Schema) |
| `outputSchema` | `object (JSON Schema)` | ❌ | Output data contract (inline JSON Schema) |

---

### 3. Topic

Named messaging channel on Azure Service Bus. Managed by the platform; agents may not create topics directly.

**Storage**: Azure Table Storage  
**Partition key**: `"TOPICS"`  
**Row key**: `TopicName`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `topicName` | `string (1–50 chars, a-z0-9-)` | ✅ | Unique topic name on Service Bus namespace. |
| `description` | `string` | ❌ | Human-readable purpose. |
| `retentionHours` | `integer (1–336)` | ✅ | Message retention (default: `72`). |
| `maxSizeMb` | `integer` | ✅ | Topic max size in MB (default: `1024`). |
| `partitionCount` | `integer (1–32)` | ✅ | Number of Service Bus partitions (default: `1`). |
| `ownerAgentId` | `string (UUID v4)` | ✅ | Agent that declared/owns this topic. |
| `createdAt` | `datetime` | ✅ | Creation timestamp. |
| `alertThresholdPct` | `integer (1–100)` | ✅ | Alert when utilisation ≥ this % (default: `80`). Per FR-009a. |

**Validation Rules**:
- `topicName` MUST match `^[a-z][a-z0-9-]{0,49}$`.
- `retentionHours` MUST be ≥ 1. Default 72 (FR-009). Maximum 336 (14 days, Service Bus limit).
- `partitionCount` MUST be 1 for ordering guarantees (FR-008). Values > 1 only allowed for non-ordered topics.

---

### 4. Message (Envelope)

Standard message wrapper for all inter-agent communications. Transmitted via Azure Service Bus. The `payload` field carries the agent-specific data contract.

**Storage**: Azure Service Bus (in-flight + retention). Not persisted long-term except via OneLake for audit trail.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `protocolVersion` | `string` (`"1.0"`) | ✅ | AVIS platform envelope version. |
| `messageId` | `string (UUID v4)` | ✅ | Unique per message. Used as Service Bus `MessageId` for deduplication. |
| `correlationId` | `string (UUID v4)` | ✅ | Trace correlation ID propagated across all agent hops. Mapped to W3C `traceparent`. |
| `sourceAgentId` | `string (UUID v4)` | ✅ | Registry ID of publishing agent. Validated against registry on consume. |
| `targetTopic` | `string` | ✅ | Service Bus topic name. MUST match publisher's `publishedTopics`. |
| `schemaVersion` | `string (SemVer)` | ✅ | Version of the payload schema declared in the source agent's skill. |
| `timestamp` | `string (ISO 8601 UTC)` | ✅ | UTC time when message was published. |
| `payload` | `object` | ✅ | Agent-specific data contract. Structure defined by source agent's skill `outputSchema`. |
| `claimCheckUri` | `string (URI)` | ❌ | If payload exceeds 200 KB, `payload` is `{}` and the actual payload is stored at this OneLake URI. |

---

### 5. ConfigEntry

Hierarchical configuration key-value. Stored in Azure App Configuration with label-based override resolution.

**Storage**: Azure App Configuration  
**Key pattern**: `avis/{domain}/{key}`  
**Labels** (evaluated highest → lowest priority): `village:{village-id}` → `region:{region-id}` → `system`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `key` | `string` | ✅ | Full key path (e.g., `avis/messaging/retention-hours`). |
| `scope` | `enum` | ✅ | `"system"` \| `"region"` \| `"village"`. |
| `scopeId` | `string` | ❌ | Region or village ID. Null for system scope. |
| `value` | `string` | ✅ | Configuration value. Always stored as string; agents parse to their types. |
| `contentType` | `string` | ❌ | MIME type hint for parsing (e.g., `"application/json"`, `"text/plain"`). |
| `lastModifiedAt` | `datetime` | ✅ | Azure App Configuration tracks automatically. |
| `version` | `string (ETag)` | ✅ | Optimistic concurrency control via ETag. |

**Well-known system config keys**:

| Key | Default | Description |
|-----|---------|-------------|
| `avis/messaging/retention-hours` | `72` | Service Bus message retention |
| `avis/messaging/queue-alert-threshold-pct` | `80` | Queue depth alert threshold (FR-009a) |
| `avis/agent/heartbeat-interval-seconds` | `30` | Agent heartbeat frequency |
| `avis/agent/inactive-timeout-seconds` | `90` | Seconds without heartbeat → mark error state |

---

### 6. ConfigAuditEvent

Immutable audit record for every configuration change. Required by FR-012.

**Storage**: Azure Table Storage (append-only)  
**Partition key**: `key` (config key path)  
**Row key**: `timestamp` (ISO 8601 UTC, padded for chronological ordering)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `auditId` | `string (UUID v4)` | ✅ | Unique event ID. |
| `key` | `string` | ✅ | Config key that was modified. |
| `scope` | `enum` | ✅ | `"system"` \| `"region"` \| `"village"`. |
| `scopeId` | `string` | ❌ | Scope identifier if region or village. |
| `actorIdentity` | `string` | ✅ | Entra ID object ID (or UPN) of actor who made the change. |
| `actorDisplayName` | `string` | ❌ | Human-readable identity for dashboards. |
| `oldValue` | `string` | ❌ | Previous value. Null for first-time creation. |
| `newValue` | `string` | ❌ | New value. Null for deletion. |
| `changeType` | `enum` | ✅ | `"created"` \| `"updated"` \| `"deleted"`. |
| `timestamp` | `datetime (ISO 8601 UTC)` | ✅ | UTC time of change. |
| `correlationId` | `string (UUID v4)` | ❌ | Request correlation ID for tracing. |

---

### 7. HealthEvent

Point-in-time health signal emitted by each agent and the platform components. Used by Azure Monitor for alerting.

**Storage**: Azure Monitor Custom Metrics + Log Analytics (structured log)  
**Retention**: Log Analytics workspace (90 days default; configurable)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `eventId` | `string (UUID v4)` | ✅ | Unique event ID. |
| `agentId` | `string (UUID v4)` | ✅ | Agent emitting the event. |
| `agentName` | `string` | ✅ | Human-readable name (denormalised for log queries). |
| `status` | `enum` | ✅ | `"active"` \| `"inactive"` \| `"error"`. |
| `cpuUsagePct` | `number (0–100)` | ❌ | Container CPU utilisation at event time. |
| `memoryUsageMb` | `integer` | ❌ | Container memory usage in MB. |
| `errorMessage` | `string` | ❌ | Present if status is `"error"`. |
| `timestamp` | `datetime (ISO 8601 UTC)` | ✅ | UTC time of health signal. |
| `correlationId` | `string (UUID v4)` | ❌ | Correlation ID for tracing to triggering event. |

---

### 8. AgentDataset

Versioned output dataset stored in Microsoft Fabric OneLake in Delta Lake format. Produced by agents (e.g., normalised market prices, climate risk assessments). Required by FR-022 and FR-023.

**Storage**: Microsoft Fabric OneLake (Delta Lake tables)  
**Path pattern**: `OneLake/{workspace}/avis-lakehouse.Lakehouse/Tables/{agent-name}/{dataset-name}/`  
**Versioning**: Delta Lake transaction log (time-travel via `VERSION AS OF` or `TIMESTAMP AS OF`)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `datasetId` | `string (UUID v4)` | ✅ | Unique dataset write identifier. Stored as `_metadata.datasetId` column. |
| `producingAgentId` | `string (UUID v4)` | ✅ | Registry ID of the agent that produced this dataset. Stored as `_metadata.producingAgentId`. |
| `producingAgentVersion` | `string (SemVer)` | ✅ | Agent software version at time of write. |
| `schemaVersion` | `string (SemVer)` | ✅ | Version of the dataset schema. |
| `correlationId` | `string (UUID v4)` | ✅ | Correlation ID linking to the triggering Message. |
| `producedAt` | `datetime (ISO 8601 UTC)` | ✅ | UTC timestamp of dataset production. |
| `rowCount` | `integer` | ✅ | Number of rows in this write batch. |
| `payload` | `Delta table rows` | ✅ | Domain-specific tabular data. Schema defined per-agent in their skill `outputSchema`. |

---

## Relationships Summary

| Relationship | Cardinality | Notes |
|-------------|-------------|-------|
| Agent → AgentCard | 1 : 1 | One card per registered agent; refreshed on each `PUT /status` or manual refresh |
| Agent → Topic (publishes) | M : N | Via `Agent.publishedTopics`; validated at registration |
| Agent → Topic (subscribes) | M : N | Via `Agent.subscribedTopics`; each creates a Service Bus subscription |
| Topic → Message | 1 : N | Messages flow through topics; retained per `Topic.retentionHours` |
| ConfigEntry → ConfigAuditEvent | 1 : N | Every write to App Configuration produces an audit event |
| Agent → HealthEvent | 1 : N | Agents emit heartbeat HealthEvents every 30 s |
| Agent → AgentDataset | 1 : N | Agents write one or more datasets to OneLake |

---

## Storage Technology Map

| Entity | Technology | Rationale |
|--------|-----------|-----------|
| Agent, Topic, AgentCard (cache), ConfigAuditEvent | Azure Table Storage | Key-value, low-cost, high-throughput for small records |
| ConfigEntry | Azure App Configuration | Hierarchical labels, dynamic refresh, secrets reference |
| Message | Azure Service Bus (Standard) | Topics, at-least-once, retention, dead-letter, RBAC |
| HealthEvent | Azure Monitor (Log Analytics + Custom Metrics) | Native alerting, dashboard integration |
| AgentDataset | Microsoft Fabric OneLake (Delta Lake) | Versioned, ACID, Fabric ecosystem integration |
| Container images | Azure Container Registry | Private, geo-replicated, ACA native integration |
