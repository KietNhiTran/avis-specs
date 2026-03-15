# Phase 3 Implementation Issue Template

> **Action Required**: Create this as a GitHub issue with the title below.

## Title

`Platform Infrastructure & Agent Runtime | Phase 3 Implementation`

## Body

### Platform Infrastructure & Agent Runtime — Phase 3 Implementation

**Spec**: `specs/001-platform-infra-runtime/`  
**Phase**: 3 — User Story 1: Agent Developer Deploys a New Agent (Priority: P1) 🎯 MVP  
**Depends on**: Phase 2 (Foundational) — ✅ Completed  
**Task file**: `specs/001-platform-infra-runtime/tasks.md`

---

### Goal

An agent developer can register an agent with the platform, the platform validates its A2A Agent Card, allocates compute resources, and makes it discoverable in the agent registry.

### Acceptance Criteria

Deploy a minimal "echo" agent that registers with the platform via `POST /v1/registry/agents`. Verify it appears in the agent registry with status "active" via `GET /v1/registry/agents`, its Agent Card is discoverable via `GET /v1/registry/agents/{agentId}`, and registration is rejected (422) for invalid Agent Cards.

---

### Implementation Tasks (T022–T035)

#### Registry Services
- [ ] **T022** [US1] Implement Azure Table Storage client for agent and agent card CRUD operations in `src/registry/services/table_storage.py`
- [ ] **T023** [P] [US1] Implement A2ACardResolver for fetching and validating Agent Cards in `src/registry/services/card_resolver.py`
- [ ] **T024** [US1] Implement agent registration business logic in `src/registry/services/registry_service.py`

#### Registry API Endpoints
- [ ] **T025** [US1] Implement `POST /v1/registry/agents` (registration) in `src/registry/routers/agents.py`
- [ ] **T026** [US1] Implement `GET /v1/registry/agents` (discovery) in `src/registry/routers/agents.py`
- [ ] **T027** [US1] Implement `GET/PUT/DELETE /v1/registry/agents/{agentId}` in `src/registry/routers/agents.py`
- [ ] **T028** [US1] Implement `POST /v1/registry/agents/{agentId}/heartbeat` in `src/registry/routers/agents.py`
- [ ] **T029** [US1] Implement `POST /v1/registry/agents/{agentId}/card/refresh` in `src/registry/routers/agents.py`

#### Registry Application
- [ ] **T030** [US1] Implement `GET /.well-known/agent-card.json` in `src/registry/routers/well_known.py`
- [ ] **T031** [US1] Implement `GET /health` in `src/registry/routers/health.py`
- [ ] **T032** [US1] Create FastAPI entry point in `src/registry/main.py`
- [ ] **T033** [US1] Create registry Dockerfile in `src/registry/Dockerfile`

#### Echo Agent (Reference Implementation)
- [ ] **T034** [US1] Create echo agent in `src/agents/echo_agent/echo_agent.py`
- [ ] **T035** [US1] Create echo agent Dockerfile in `src/agents/echo_agent/Dockerfile`

---

### Phase 2 Foundation (Already Complete)

| Component | File | Description |
|-----------|------|-------------|
| Agent model | `src/registry/models/agent.py` | Lifecycle state machine, validation |
| AgentCard model | `src/registry/models/agent_card.py` | Full A2A v1.0 Agent Card |
| API models | `src/registry/models/api.py` | Request/response models |
| Base agent | `src/agent_base/avis_agent.py` | Health probes, circuit breaker |
| Observability | `src/agent_base/observability.py` | OpenTelemetry + Azure Monitor |
| Bicep IaC | `infra/main.bicep` | All infrastructure modules |

### References

- `specs/001-platform-infra-runtime/contracts/registry-api.yaml` — OpenAPI 3.1
- `specs/001-platform-infra-runtime/contracts/agent-card.schema.json` — A2A v1.0
- `specs/001-platform-infra-runtime/data-model.md` — Entity definitions

### Instructions

- DO NOT proceed further after Phase 3 is done.
- Draft a demo step-by-step guide upon completion.
