# Data Model: Platform Infrastructure & Agent Runtime

**Spec**: S01 — Platform Infrastructure & Agent Runtime  
**Branch**: `001-platform-infra-runtime`  
**Date**: 2026-03-13  
**Storage**: Azure Table Storage (registry), Azure Blob Storage (datasets), Azure App Configuration (config)

---

## Entity Overview

```
┌─────────────────┐       ┌─────────────────────┐
│     Agent       │1 ──── 1│     AgentCard        │
│  (lifecycle)    │       │   (A2A artifact)     │
└────────┬────────┘       └──────────┬──────────┘
         │ authorizes                │ declares
         │                          ▼
         │                  ┌───────────────┐
         │                  │  DataContract  │
         │                  │ (versioned     │
         │                  │  schema ref)  │
         │                  └───────┬───────┘
         │                          │ governs
         ▼                          ▼
┌─────────────────┐       ┌─────────────────────┐
│     Topic       │◄──────│     Message          │
│ (named channel) │1    * │ (envelope+payload)   │
└─────────────────┘       └─────────────────────┘

┌──────────────────────────────────────────────┐
│            ConfigurationEntry                 │
│  (key, value, scope: system/region/village)  │
└──────────────────────────────────────────────┘

┌──────────────────────────────────────────────┐
│                  Dataset                      │
│  (versioned blob produced by an agent)       │
└──────────────────────────────────────────────┘
```

---

## Entities

### 1. Agent

Represents a deployable unit of intelligence registered with the platform. Stored as a row in Azure Table Storage (`agents` table).

| Field | Type | Constraints | Description |
|---|---|---|---|
| `agentId` | `string` (UUID v4) | PK, immutable | Globally unique agent identifier |
| `name` | `string` | max 100 chars | Human-readable agent name |
| `version` | `string` | semver, required | Agent image version (e.g., `1.2.0`) |
| `state` | `enum` | required | Lifecycle state — see State Transitions |
| `containerImageUri` | `string` (URI) | required | Full ACR image reference (e.g., `avisacr.azurecr.io/climate-agent:1.2.0`) |
| `resourceLimits.cpu` | `number` | min 0.25, max 4.0 | CPU cores allocated |
| `resourceLimits.memoryGiB` | `number` | min 0.5, max 8.0 | Memory GiB allocated |
| `registeredAt` | `datetime` (ISO 8601) | immutable | UTC timestamp of first registration |
| `updatedAt` | `datetime` (ISO 8601) | required | UTC timestamp of last state change |
| `authorizedTopics` | `string[]` | min 1 item | Topic names the agent is permitted to publish/subscribe (enforced via Service Bus RBAC) |

**State Transitions**:

```
[registered] → starting → active → inactive → stopped
                 ↓           ↓
               error  ←─── error
```

Valid transitions:
- `registered` → `starting` (platform allocates Container App)
- `starting` → `active` (health probe passes)
- `starting` → `error` (startup failure)
- `active` → `inactive` (messaging layer unreachable — FR-009b)
- `active` → `error` (unhandled exception / health probe failure)
- `active` → `stopped` (admin deregistration — FR-004)
- `inactive` → `active` (messaging restored)
- `error` → `starting` (admin-triggered restart)
- `stopped` → `registered` (re-registration with new version)

**Validation Rules**:
- `agentId` must be a valid UUID v4.
- `version` must follow semver (`MAJOR.MINOR.PATCH`).
- `authorizedTopics` must reference existing Topic names.
- `containerImageUri` must reference a tag in the platform's Azure Container Registry.

---

### 2. AgentCard

An A2A protocol artifact published by each agent. Stored as JSON in Azure Table Storage (`agent-cards` table), keyed by `agentId`. Also served via the Registry API.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `name` | `string` | required, max 100 | Display name of the agent |
| `description` | `string` | required | Plain-language description of capabilities |
| `version` | `string` | semver, required | Agent version (matches `Agent.version`) |
| `provider.organization` | `string` | required | Organization publishing the agent (e.g., `AVIS Asia`) |
| `supportedInterfaces` | `object[]` | min 1 item | Array of interface definitions — see below |
| `supportedInterfaces[].protocol` | `enum` | `http` \| `grpc` | Transport protocol |
| `supportedInterfaces[].baseUrl` | `string` (URI) | required | Container App URL for this interface |
| `capabilities.streaming` | `boolean` | optional, default `false` | Whether agent supports SSE streaming |
| `capabilities.pushNotifications` | `boolean` | optional, default `false` | Whether agent supports push callbacks |
| `skills` | `object[]` | min 1 item | Array of skill definitions |
| `skills[].id` | `string` | required, unique per card | Skill identifier (e.g., `analyze-crop-risk`) |
| `skills[].name` | `string` | required | Human-readable skill name |
| `skills[].description` | `string` | required | What the skill does |
| `skills[].tags` | `string[]` | required, min 1 | Discovery tags (e.g., `["climate", "risk", "crop"]`) |
| `skills[].inputSchema` | `object` | JSON Schema Draft 2020-12 | Input payload schema |
| `skills[].outputSchema` | `object` | JSON Schema Draft 2020-12 | Output payload schema |
| `securitySchemes` | `object` | required | OpenAPI 3.1 security scheme definitions |
| `securityRequirements` | `object[]` | required | OpenAPI 3.1 security requirement list |

**Full schema**: See `contracts/agent-card.schema.json`.

**Validation Rules**:
- `skills[].tags` must have at least one entry (required by A2A v0.2.x).
- `supportedInterfaces` must include at least one HTTP interface.
- `securitySchemes` must define the Entra ID OAuth2 scheme used by all AVIS agents.
- `version` in AgentCard must match the registered `Agent.version`.

---

### 3. DataContract

A versioned schema reference embedded within an AgentCard skill. Not stored as a separate entity — represented as inline JSON Schema within `skills[].inputSchema` / `skills[].outputSchema`.

| Field | Type | Description |
|---|---|---|
| `$schema` | `string` | Always `https://json-schema.org/draft/2020-12/schema` |
| `$id` | `string` (URI) | Globally unique schema ID (e.g., `https://avis.asia/schemas/crop-risk-report/v1.0.0`) |
| `title` | `string` | Human-readable schema name |
| `version` | `string` | Semver string embedded in `$id` |
| `type` | `string` | Root JSON type (usually `object`) |
| `properties` | `object` | Schema properties |
| `required` | `string[]` | Required property names |

**Validation Rules**:
- `$id` must follow the pattern `https://avis.asia/schemas/{schema-name}/v{semver}`.
- Schema changes that remove required fields or change field types constitute a MAJOR version bump.
- Additive changes (new optional fields) constitute a MINOR version bump.
- Incompatible schemas between publisher and subscriber MUST cause registry to reject agent registration (FR-001/FR-002).

---

### 4. Topic

A named publish/subscribe channel on Azure Service Bus. Configuration stored in Azure App Configuration under the `topics/` prefix.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `name` | `string` | required, kebab-case, max 50 | Topic name (e.g., `crop-risk-reports`) |
| `description` | `string` | optional | Human-readable purpose |
| `retentionHours` | `integer` | min 1, max 168, default 72 | Message retention period (FR-009) |
| `maxSizeMb` | `integer` | min 1024, max 81920 | Maximum topic size in MB (FR-009a) |
| `alertThresholdPercent` | `integer` | min 1, max 100, default 80 | Alert ops when utilization reaches this % (FR-009a) |
| `partitionCount` | `integer` | 1 or 16 (Service Bus Premium) | Number of partitions (FR-008) |
| `authorizedPublishers` | `string[]` | agent IDs | Agents permitted to publish |
| `authorizedSubscribers` | `string[]` | agent IDs | Agents permitted to subscribe |
| `createdAt` | `datetime` | immutable | UTC creation timestamp |

**Validation Rules**:
- `name` must be unique across the platform.
- `authorizedPublishers` and `authorizedSubscribers` must reference valid `agentId` values.
- `partitionCount` must be 1 or 16 (Azure Service Bus Premium constraint).

---

### 5. Message

A unit of inter-agent communication. The envelope is defined by the platform; the payload conforms to the publisher's declared DataContract. Messages are never stored in Table Storage — they transit Azure Service Bus only (persisted by Service Bus for `retentionHours`).

**Message Envelope** (platform-defined header):

| Field | Type | Constraints | Description |
|---|---|---|---|
| `messageId` | `string` (UUID v4) | required, immutable | Unique message identifier |
| `correlationId` | `string` (UUID v4) | required | Workflow trace identifier; same across all messages in one workflow execution |
| `sourceAgentId` | `string` (UUID v4) | required | Publishing agent's `agentId` |
| `topic` | `string` | required | Target topic name |
| `schemaVersion` | `string` | semver, required | Version of the payload's DataContract |
| `timestamp` | `datetime` (ISO 8601) | required | UTC publish time |
| `contentType` | `string` | default `application/json` | MIME type of payload |
| `payload` | `object` | required | Message body, conforming to declared DataContract |

**Full schema**: See `contracts/message-envelope.schema.json`.

**Validation Rules**:
- `messageId` must be UUID v4.
- `correlationId` must be carried forward from the triggering event (injected by orchestration layer or agent SDK).
- `schemaVersion` must match a version declared in the publisher's AgentCard skill.
- `payload` must validate against the schema identified by `schemaVersion`.
- Messages exceeding 1 MB will be rejected by Service Bus Premium; agents MUST store large datasets in Blob Storage and include a reference URI in the payload.

---

### 6. ConfigurationEntry

A key-value configuration setting with hierarchical scope. Stored in Azure App Configuration using label conventions.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `key` | `string` | required, max 512 chars | Configuration key (e.g., `agents/climate/data-source-url`) |
| `value` | `string` | required | Configuration value (may be a Key Vault reference) |
| `contentType` | `string` | optional | MIME type hint (e.g., `application/json`) |
| `scope` | `enum` | `system` \| `region` \| `village` | Override level (FR-010) |
| `scopeId` | `string` | required if scope != system | Region ID or Village ID |
| `changedBy` | `string` | required | Entra ID object ID of user/service that made the change |
| `changedAt` | `datetime` | immutable | UTC timestamp of change |
| `previousValue` | `string` | nullable | Previous value before this change (for audit log — FR-012) |
| `eTag` | `string` | system-managed | Optimistic concurrency tag |

**Azure App Configuration Label Convention**:

```
key: "agents/climate/data-source-url"
  No label    → system-level default
  Label: "region:apac-south"  → APAC South region override
  Label: "village:village-123" → Village 123 override
```

**Hierarchy Resolution** (FR-010):
1. Lookup `village:<id>` label → if found, return value.
2. Lookup `region:<id>` label → if found, return value.
3. Lookup no label (system default) → return value.
4. If no entry exists at any level → return application-defined default or error.

**Validation Rules**:
- `key` must not contain null bytes.
- `scopeId` is required when `scope` is `region` or `village`.
- `previousValue` must be populated by the registry API before writing a new value (not by the caller).
- Key Vault reference values must follow the pattern `{\"uri\":\"https://<vault>.vault.azure.net/secrets/<name>\"}`.

---

### 7. Dataset

A versioned data artifact produced by an agent and stored in Azure Blob Storage. Metadata stored in Azure Table Storage (`datasets` table).

| Field | Type | Constraints | Description |
|---|---|---|---|
| `datasetId` | `string` (UUID v4) | PK, immutable | Unique dataset identifier |
| `producerAgentId` | `string` (UUID v4) | required | Agent that produced this dataset |
| `schemaVersion` | `string` | semver, required | Version of the DataContract governing this dataset |
| `storageUri` | `string` (URI) | required | Azure Blob Storage URI (e.g., `https://avisdata.blob.core.windows.net/datasets/agent-id/v1.0.0/2026-03-13T12:00:00Z/output.parquet`) |
| `contentType` | `string` | required | MIME type of stored blob (e.g., `application/x-parquet`, `application/json`) |
| `sizeBytes` | `integer` | required | Blob size in bytes |
| `correlationId` | `string` (UUID v4) | required | Correlation ID of the workflow that produced this dataset |
| `producedAt` | `datetime` | immutable | UTC production timestamp |
| `tags` | `object` | optional | Key-value metadata tags (e.g., `{"region": "apac-south", "crop": "rice"}`) |

**Storage Path Convention** (FR-023):
```
datasets/{producerAgentId}/{schemaVersion}/{producedAt}/{filename}
```
Where `producedAt` is formatted as `YYYY-MM-DDTHH:mm:ssZ` (e.g., `2026-03-13T12:00:00Z`).

Example:
```
datasets/550e8400-e29b-41d4-a716-446655440000/v1.2.0/2026-03-13T12:00:00Z/crop-risk-report.parquet
```

**Validation Rules**:
- `storageUri` must reference the platform's designated Blob Storage account.
- `schemaVersion` must match a version declared in the producer agent's AgentCard.
- `producerAgentId` must reference a registered `Agent`.

---

## Relationships Summary

| From | Relationship | To | Cardinality |
|---|---|---|---|
| Agent | publishes | AgentCard | 1:1 |
| AgentCard | declares skills with | DataContract | 1:N (per skill) |
| Agent | authorized for | Topic | N:M |
| Agent | produces | Message | 1:N |
| Topic | contains | Message | 1:N |
| Agent | produces | Dataset | 1:N |
| Dataset | governed by | DataContract | N:1 |
| ConfigurationEntry | scoped to | (system/region/village) | N:1 hierarchy |
