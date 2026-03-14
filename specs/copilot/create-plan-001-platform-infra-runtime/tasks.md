# Tasks: Platform Infrastructure & Agent Runtime

**Input**: Design documents from `/specs/001-platform-infra-runtime/`  
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Infrastructure**: `infra/` (Bicep IaC modules and parameter files)
- **Registry API**: `src/registry/` (FastAPI application — models, routers, services)
- **Base Agent**: `src/agent_base/` (shared agent container image and base class)
- **Agents**: `src/agents/` (individual agent implementations, e.g., echo_agent)
- **Tests**: `tests/` (contract, integration, unit sub-trees)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialisation, directory structure, and dependency configuration

- [ ] T001 Create project directory structure per implementation plan (infra/modules/, infra/parameters/, src/registry/models/, src/registry/routers/, src/registry/services/, src/registry/middleware/, src/agent_base/, src/agents/echo_agent/, tests/contract/, tests/integration/, tests/unit/, infra/dashboards/, docs/)
- [ ] T002 [P] Initialise Python project with pyproject.toml and per-component requirements files (src/registry/requirements.txt, src/agent_base/requirements.txt, src/agents/echo_agent/requirements.txt) including agent-framework-a2a, FastAPI, azure-servicebus, azure-identity, azure-appconfiguration, azure-data-tables, pydantic, and pytest
- [ ] T003 [P] Configure Python linting and formatting tools (ruff, black, mypy) with settings in pyproject.toml
- [ ] T004 [P] Create Bicep parameter files for dev and prod environments in infra/parameters/dev.bicepparam and infra/parameters/prod.bicepparam with location, environmentName, and fabricWorkspaceId parameters

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure, shared models, and base agent image that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Infrastructure as Code (Bicep Modules)

- [ ] T005 [P] Create Azure Container Registry Bicep module with Standard SKU and admin access configuration in infra/modules/acr.bicep
- [ ] T006 [P] Create Container Apps Environment Bicep module with Log Analytics binding, internal VNet, and zone redundancy in infra/modules/container-apps-env.bicep
- [ ] T007 [P] Create Service Bus namespace Bicep module (Standard tier) with default topics, subscriptions, 72-hour retention, dead-letter queues, and session support per data-model.md Topic entity in infra/modules/service-bus.bicep
- [ ] T008 [P] Create App Configuration store Bicep module with well-known system config keys (avis/messaging/retention-hours, avis/agent/heartbeat-interval-seconds, etc.) and label hierarchy in infra/modules/app-configuration.bicep
- [ ] T009 [P] Create Fabric workspace and OneLake lakehouse Bicep module for shared dataset storage in Delta Lake format in infra/modules/fabric-workspace.bicep
- [ ] T010 [P] Create Log Analytics workspace and Application Insights Bicep module with 90-day retention in infra/modules/monitor.bicep
- [ ] T011 Create top-level Bicep orchestration file composing all modules with resource group, Managed Identity definitions, and output variables (registryApiUrl, serviceBusNamespace, appConfigEndpoint, containerAppsEnvironment) in infra/main.bicep

### Core Pydantic Models (Registry API)

- [ ] T012 [P] Create Agent and AgentStatus Pydantic models with lifecycle state enum (pending, starting, active, inactive, error, stopped, rejected), state machine transition validation, and all fields from data-model.md Agent entity in src/registry/models/agent.py
- [ ] T013 [P] Create AgentCard, AgentInterface, AgentSkill, SecuritySchemeDefinition, and SecurityRequirement Pydantic models per contracts/agent-card.schema.json with full A2A v1.0 field validation in src/registry/models/agent_card.py
- [ ] T014 [P] Create Topic Pydantic model with name pattern validation (^[a-z][a-z0-9-]{0,49}$), retention, partition count, and alert threshold fields per data-model.md in src/registry/models/topic.py
- [ ] T015 [P] Create MessageEnvelope Pydantic model with all required fields (protocolVersion, messageId, correlationId, sourceAgentId, targetTopic, schemaVersion, timestamp, payload) and optional fields (claimCheckUri, replyToTopic, sessionId) per contracts/message-envelope.schema.json in src/registry/models/message_envelope.py
- [ ] T016 [P] Create ConfigEntry and ConfigAuditEvent Pydantic models with scope enum (system, region, village), key pattern validation, and ETag versioning per data-model.md in src/registry/models/config.py
- [ ] T017 [P] Create HealthEvent Pydantic model with status enum, CPU/memory metrics, and correlation ID per data-model.md in src/registry/models/health.py
- [ ] T018 Create shared API response models (ProblemDetails, ValidationProblemDetails, AgentListResponse with pagination, RegisterAgentRequest, UpdateAgentStatusRequest, HeartbeatRequest) per contracts/registry-api.yaml components in src/registry/models/api.py

### Base Agent Image

- [ ] T019 Create AVIS base agent class extending Microsoft Agent Framework Agent with constructor accepting registry URL, Service Bus namespace, App Config endpoint, and Azure credential in src/agent_base/avis_agent.py
- [ ] T020 [P] Create OpenTelemetry and Application Insights observability bootstrap with AzureMonitorTraceExporter, correlation ID propagation (W3C traceparent), and structured logging configuration in src/agent_base/observability.py
- [ ] T021 Create base agent Dockerfile with Python 3.11 slim base image, agent-framework-a2a, Azure SDK dependencies, and health check command in src/agent_base/Dockerfile

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel

---

## Phase 3: User Story 1 — Agent Developer Deploys a New Agent (Priority: P1) 🎯 MVP

**Goal**: An agent developer can register an agent with the platform, the platform validates its A2A Agent Card, allocates compute resources, and makes it discoverable in the agent registry.

**Independent Test**: Deploy a minimal "echo" agent that registers with the platform via POST /v1/registry/agents. Verify it appears in the agent registry with status "active" via GET /v1/registry/agents, its Agent Card is discoverable via GET /v1/registry/agents/{agentId}, and registration is rejected (422) for invalid Agent Cards.

### Registry Services

- [ ] T022 [US1] Implement Azure Table Storage client for agent and agent card CRUD operations (create, read, update, delete, list with filtering by status and tags, pagination via continuation token) in src/registry/services/table_storage.py
- [ ] T023 [P] [US1] Implement A2ACardResolver integration for fetching Agent Cards from agent /.well-known/agent-card.json endpoints, validating against agent-card.schema.json, and caching resolved cards in Table Storage in src/registry/services/card_resolver.py
- [ ] T024 [US1] Implement agent registration business logic (fetch card via A2ACardResolver, validate schema, verify declared topics exist, assign initial "pending" state, create Service Bus subscriptions for declared subscribedTopics, transition to "starting") in src/registry/services/registry_service.py

### Registry API Endpoints

- [ ] T025 [US1] Implement agent registration endpoint (POST /v1/registry/agents) accepting RegisterAgentRequest, returning 201 with AgentRegistration and Location header, 409 for duplicate, 422 for validation failures, per contracts/registry-api.yaml in src/registry/routers/agents.py
- [ ] T026 [US1] Implement agent listing and discovery endpoint (GET /v1/registry/agents) with query parameters for status filter, skill tag filter (comma-separated, AND logic), pageSize, and continuationToken, returning AgentListResponse per contracts/registry-api.yaml in src/registry/routers/agents.py
- [ ] T027 [US1] Implement agent detail retrieval (GET /v1/registry/agents/{agentId}) returning AgentDetail with cached Agent Card, agent status update (PUT /v1/registry/agents/{agentId}/status) with state machine validation returning 409 for invalid transitions, and agent deregistration (DELETE /v1/registry/agents/{agentId}) with idempotent 204 response in src/registry/routers/agents.py
- [ ] T028 [US1] Implement heartbeat endpoint (POST /v1/registry/agents/{agentId}/heartbeat) accepting HeartbeatRequest with CPU/memory metrics, updating lastHeartbeat timestamp and agent status in src/registry/routers/agents.py
- [ ] T029 [US1] Implement card refresh endpoint (POST /v1/registry/agents/{agentId}/card/refresh) that re-fetches Agent Card from agent endpoint via A2ACardResolver, re-validates, and updates cache, returning 422 if refreshed card fails validation in src/registry/routers/agents.py

### Registry Application

- [ ] T030 [US1] Implement registry well-known Agent Card endpoint (GET /.well-known/agent-card.json) serving the registry's own A2A v1.0 card with discovery and health-check skills in src/registry/routers/well_known.py
- [ ] T031 [US1] Implement platform health summary endpoint (GET /health) returning overall platform status and per-component status (registry, Service Bus, App Configuration) with 200 for healthy/degraded and 503 for unhealthy in src/registry/routers/health.py
- [ ] T032 [US1] Create FastAPI application entry point with CORS middleware, X-Correlation-Id header injection middleware, global exception handlers mapping to ProblemDetails format, and router includes for agents, well_known, and health in src/registry/main.py
- [ ] T033 [US1] Create registry API Dockerfile for ACA deployment (Python 3.11, FastAPI + uvicorn, exposes port 8080, includes health check) in src/registry/Dockerfile

### Echo Agent (Reference Implementation)

- [ ] T034 [US1] Create echo agent implementation using Microsoft Agent Framework with auto-served A2A Agent Card declaring echo skills, self-registration with registry API on startup, and heartbeat loop (30-second interval) in src/agents/echo_agent/echo_agent.py
- [ ] T035 [US1] Create echo agent Dockerfile (extends base agent image) and requirements.txt for ACA deployment in src/agents/echo_agent/Dockerfile and src/agents/echo_agent/requirements.txt

**Checkpoint**: Agents can be registered, discovered, and managed via the registry API. Echo agent runs on ACA, serves its A2A Agent Card, and is discoverable.

---

## Phase 4: User Story 2 — Agents Exchange Messages Through the Platform (Priority: P1)

**Goal**: Agents publish and subscribe to Service Bus topics using the standard message envelope with at-least-once delivery, configurable retry, dead-letter handling, and message ordering within a topic partition.

**Independent Test**: Deploy two test agents — a publisher and subscriber. Publisher emits a message to a topic; verify the subscriber receives it with correct envelope fields (protocolVersion, messageId, correlationId, sourceAgentId, schemaVersion) and payload intact. Verify message latency is below 5 seconds (SC-003).

### Messaging Layer

- [ ] T036 [US2] Implement Service Bus async publisher with envelope wrapping per message-envelope.schema.json, messageId-based deduplication, correlation ID propagation, and topic validation against agent's publishedTopics in src/agent_base/messaging.py
- [ ] T037 [US2] Implement Service Bus async subscriber with envelope validation, configurable retry policy, dead-letter handling for malformed messages, and session-based ordering support (FR-008) in src/agent_base/messaging.py
- [ ] T038 [P] [US2] Implement claim-check pattern for payloads exceeding 200 KB — store payload in OneLake at Files/claim-check/{messageId}.json, set envelope payload to empty object, and populate claimCheckUri field in src/agent_base/messaging.py

### Echo Agent Messaging Integration

- [ ] T039 [US2] Integrate echo agent with Service Bus pub/sub — subscribe to echo-requests topic, echo received payload back to echo-responses topic with original correlationId preserved, handle dead-letter scenarios in src/agents/echo_agent/echo_agent.py
- [ ] T040 [US2] Extend registry service to create Service Bus topic subscriptions and assign topic-level RBAC roles (Service Bus Data Sender/Receiver) to agent Managed Identity during registration in src/registry/services/registry_service.py

**Checkpoint**: Agents exchange messages via Service Bus with proper envelope formatting, at-least-once delivery, dead-letter handling, and correlation ID tracing.

---

## Phase 5: User Story 3 — Operations Team Monitors Platform Health (Priority: P2)

**Goal**: Operations team has visibility into agent status (active/inactive/error), message throughput, queue depth, consumer lag, error rates, and resource utilisation via dashboards with configurable alerting.

**Independent Test**: Deploy two agents that exchange messages. Verify the health dashboard shows both agents as active, displays message throughput metrics, and triggers an alert within 5 minutes when one agent is stopped.

### Health Monitoring

- [ ] T041 [US3] Implement agent heartbeat monitoring service with background task that checks lastHeartbeat timestamps, transitions agents to error state if heartbeat timeout (90 seconds default per avis/agent/inactive-timeout-seconds config) is exceeded, and raises alerts in src/registry/services/health_monitor.py
- [ ] T042 [US3] Extend observability module with health event emission — custom metrics (avis.agent.status gauge, avis.agent.cpu_pct, avis.agent.memory_mb) emitted every heartbeat interval via OpenTelemetry to Application Insights in src/agent_base/observability.py
- [ ] T043 [US3] Create structured logging middleware with correlation ID extraction from X-Correlation-Id header, request/response logging, and W3C traceparent propagation for cross-agent tracing in src/registry/middleware/logging.py

### Alerting and Dashboards

- [ ] T044 [P] [US3] Add Azure Monitor alert rules to monitor Bicep module — agent error state alert, Service Bus queue depth >80% threshold alert (FR-009a), dead-letter message count alert, and Action Group for email/webhook notification in infra/modules/monitor.bicep
- [ ] T045 [P] [US3] Create Azure Monitor Workbook dashboard template with panels for agent status table, message throughput (messages/second), queue depth and consumer lag per topic, agent CPU/memory utilisation, and error rate timeline in infra/dashboards/platform-health.json

**Checkpoint**: Operations team can monitor all agents and messaging via dashboards and receive alerts for anomalies within the 5-minute detection window (SC-004).

---

## Phase 6: User Story 4 — Platform Administrator Manages Village Configuration (Priority: P2)

**Goal**: Platform administrator can set hierarchical configuration values (system → region → village override priority) that agents read at runtime, with changes taking effect within 60 seconds without restart, and all changes recorded in an audit log.

**Independent Test**: Set a configuration value for a test village via Azure App Configuration. Deploy a test agent that reads the configuration. Update the value and verify the agent picks up the new value within 60 seconds without container restart. Verify the audit log records who changed what, when, and the previous value.

### Configuration Client

- [ ] T046 [US4] Implement App Configuration client with hierarchical label resolution (village:{village-id} > region:{region-id} > system fallback), dynamic refresh polling with configurable interval (< 60 seconds for SC-005), and type-safe value parsing in src/agent_base/config.py
- [ ] T047 [US4] Implement configuration audit logging service — on every config write, record ConfigAuditEvent (auditId, key, scope, actorIdentity, oldValue, newValue, changeType, timestamp) to Azure Table Storage append-only table in src/registry/services/config_audit.py
- [ ] T048 [US4] Integrate echo agent with App Configuration client — demonstrate runtime config reads for heartbeat interval and messaging retention, log config changes on refresh to verify hot-reload works without restart in src/agents/echo_agent/echo_agent.py

**Checkpoint**: Configuration values can be set at system/region/village scope, agents dynamically read updated values within 60 seconds without restart, and an audit log records all changes.

---

## Phase 7: User Story 5 — Platform Enforces Security Baseline (Priority: P3)

**Goal**: All agent communication is authenticated via Azure Entra ID Managed Identity, authorised at topic level (agents can only access their declared topics), encrypted in transit (TLS 1.2+) and at rest (AES-256), with all security events logged.

**Independent Test**: Deploy an agent with valid Managed Identity credentials — verify it can publish/consume on its declared topics. Attempt access with invalid credentials — verify rejection with clear error. Attempt publish to an undeclared topic — verify denial and security event log entry. Inspect network traffic to verify TLS 1.2+.

### Authentication and Authorisation

- [ ] T049 [US5] Implement Entra ID Bearer token authentication middleware for registry API — validate JWT from Authorization header, extract caller identity (Managed Identity object ID), return 401 for missing/invalid tokens, and attach caller identity to request context in src/registry/middleware/auth.py
- [ ] T050 [US5] Implement topic-level authorisation validation — verify that a publishing/subscribing agent's Managed Identity is only permitted to access topics declared in its registration (Agent.publishedTopics, Agent.subscribedTopics), return 403 for undeclared topic access in src/registry/services/authorization.py
- [ ] T051 [US5] Extend base agent class with explicit Managed Identity token acquisition for Service Bus (azure.servicebus), App Configuration (azure.appconfiguration), and Fabric OneLake (azure.identity.ManagedIdentityCredential), ensuring no connection strings or shared keys are used in src/agent_base/avis_agent.py

### Security Infrastructure

- [ ] T052 [P] [US5] Add per-agent Managed Identity and RBAC role assignments to Bicep — Azure Service Bus Data Sender/Receiver scoped to specific topics, App Configuration Data Reader for agents, Fabric Workspace Contributor/Viewer per producing/consuming role in infra/main.bicep
- [ ] T053 [P] [US5] Enforce TLS 1.2+ minimum version on ACA ingress configuration and Service Bus namespace, configure encryption-at-rest (AES-256 platform-managed keys) on Storage Accounts and Service Bus in infra/modules/container-apps-env.bicep and infra/modules/service-bus.bicep
- [ ] T054 [US5] Implement security event logging for failed authentication attempts and unauthorised topic access — log structured security events with caller identity, attempted resource, timestamp, and denial reason to Log Analytics for ops team investigation (FR-021) in src/registry/middleware/security_events.py

**Checkpoint**: All platform communication is authenticated via Entra ID, authorised at topic level, encrypted in transit and at rest, with security events logged for investigation.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, validation, and improvements that affect multiple user stories

- [ ] T055 [P] Create platform developer guide with architecture overview, agent development workflow, and API reference in docs/platform-guide.md
- [ ] T056 [P] Add comprehensive type hints (PEP 484) and docstrings (PEP 257) across all Python modules in src/registry/ and src/agent_base/
- [ ] T057 Validate end-to-end workflow per quickstart.md scenarios — deploy infrastructure via Bicep, register echo agent, send and receive a message via Service Bus, read hierarchical configuration value, verify observability dashboards and alerts
- [ ] T058 [P] Create contract validation tests for registry-api.yaml (OpenAPI 3.1), agent-card.schema.json, and message-envelope.schema.json using pytest and jsonschema in tests/contract/
- [ ] T059 Code cleanup — consistent error handling, input sanitisation, and response format alignment across all API endpoints in src/registry/

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational (Phase 2) completion
- **User Story 2 (Phase 4)**: Depends on Foundational (Phase 2) completion; integrates with echo agent from US1 but messaging layer is independently testable
- **User Story 3 (Phase 5)**: Depends on Foundational (Phase 2) completion
- **User Story 4 (Phase 6)**: Depends on Foundational (Phase 2) completion
- **User Story 5 (Phase 7)**: Depends on Foundational (Phase 2) completion; enhances US1/US2 with security controls but is independently testable
- **Polish (Phase 8)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational — independent, no dependencies on other stories
- **US2 (P1)**: Can start after Foundational — integrates with echo agent from US1 but messaging layer is independently testable with any two agents
- **US3 (P2)**: Can start after Foundational — uses agent health data from US1 for meaningful metrics but health infrastructure is independently testable
- **US4 (P2)**: Can start after Foundational — fully independent, no dependencies on other stories
- **US5 (P3)**: Can start after Foundational — enhances US1/US2 with security controls but auth middleware and RBAC are independently testable

### Within Each User Story

- Models before services
- Services before API endpoints/routers
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- All IaC Bicep modules (T005–T010) can run in parallel
- All Pydantic models (T012–T017) can run in parallel
- Once Foundational phase completes:
  - US1 and US4 can proceed fully in parallel (no shared files)
  - US3 can proceed in parallel with US1 (different files)
- Within US1: Table storage client (T022) and card resolver (T023) can run in parallel
- Within US3: Alert rules (T044) and dashboard (T045) can run in parallel
- Within US5: Bicep security updates (T052) and TLS enforcement (T053) can run in parallel
- Within Polish: Documentation (T055), type hints (T056), and contract tests (T058) can run in parallel

---

## Parallel Example: Foundational Phase

```bash
# Launch all Bicep IaC modules together (T005–T010):
Task: "Create ACR Bicep module in infra/modules/acr.bicep"
Task: "Create Container Apps Environment Bicep module in infra/modules/container-apps-env.bicep"
Task: "Create Service Bus Bicep module in infra/modules/service-bus.bicep"
Task: "Create App Configuration Bicep module in infra/modules/app-configuration.bicep"
Task: "Create Fabric workspace Bicep module in infra/modules/fabric-workspace.bicep"
Task: "Create Monitor Bicep module in infra/modules/monitor.bicep"

# Launch all Pydantic models together (T012–T017):
Task: "Create Agent model in src/registry/models/agent.py"
Task: "Create AgentCard model in src/registry/models/agent_card.py"
Task: "Create Topic model in src/registry/models/topic.py"
Task: "Create MessageEnvelope model in src/registry/models/message_envelope.py"
Task: "Create ConfigEntry model in src/registry/models/config.py"
Task: "Create HealthEvent model in src/registry/models/health.py"
```

## Parallel Example: User Stories After Foundational

```bash
# Developer A: User Story 1 (Agent Deployment + Registry API)
Task: "Implement Table Storage client in src/registry/services/table_storage.py"
Task: "Implement A2ACardResolver in src/registry/services/card_resolver.py"
Task: "Implement registry endpoints in src/registry/routers/agents.py"
Task: "Create echo agent in src/agents/echo_agent/"

# Developer B: User Story 4 (Configuration Management) — fully independent
Task: "Implement App Config client in src/agent_base/config.py"
Task: "Implement config audit service in src/registry/services/config_audit.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 (Agent Deployment + Registry API)
4. **STOP and VALIDATE**: Register echo agent via POST, verify it appears in GET /v1/registry/agents with status "active", verify Agent Card is discoverable
5. Deploy/demo if ready — agent registration works end-to-end

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (**MVP — agents can be registered and discovered**)
3. Add User Story 2 → Test independently → Deploy/Demo (agents can now exchange messages)
4. Add User Story 3 → Test independently → Deploy/Demo (ops team has visibility via dashboards and alerts)
5. Add User Story 4 → Test independently → Deploy/Demo (per-village configuration works at runtime)
6. Add User Story 5 → Test independently → Deploy/Demo (security baseline enforced)
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (Registry API + Echo Agent)
   - Developer B: User Story 4 (Configuration Management) — fully independent
3. After US1 + US4 complete:
   - Developer A: User Story 2 (Messaging Layer) — integrates with echo agent
   - Developer B: User Story 3 (Observability) — needs running agents for meaningful metrics
4. After US2 + US3 complete:
   - Developer A or B: User Story 5 (Security Baseline) — enhances existing infrastructure
5. Team completes Polish phase together

---

## Notes

- [P] tasks = different files, no dependencies on other tasks in the same phase
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Bicep modules follow Azure naming conventions per research.md IaC decision
- Pydantic models align with JSON Schema contracts in `contracts/` directory
- Registry API follows OpenAPI 3.1 spec in `contracts/registry-api.yaml`
- All agents use Microsoft Agent Framework (`agent-framework-a2a`) — auto-serves A2A cards, no custom card serialisation
- A2A protocol used for synchronous request-response; Azure Service Bus used for asynchronous pub/sub — both are needed per research.md
- Base agent image in `src/agent_base/` is extended by all domain agents (echo_agent and future S02–S12 agents)
- Azure Table Storage for registry index, Fabric OneLake for datasets, Service Bus for messages, App Configuration for config — per storage technology map in data-model.md
