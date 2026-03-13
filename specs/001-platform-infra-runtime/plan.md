# Implementation Plan: Platform Infrastructure & Agent Runtime

**Branch**: `001-platform-infra-runtime` | **Date**: 2026-03-13 | **Spec**: [spec.md](./spec.md)  
**Input**: Feature specification from `/specs/001-platform-infra-runtime/spec.md`

## Summary

Build the shared Azure-native platform that powers all AVIS agents: a managed container runtime
using **Azure Container Apps** (one container per agent with enforced resource limits), an
**A2A-compliant agent registry** backed by Azure Cosmos DB, a topic-based publish/subscribe
messaging layer using **Azure Service Bus** (Standard tier, sessions for ordering), hierarchical
runtime configuration via **Azure App Configuration**, end-to-end observability through
**Azure Monitor + Application Insights**, and a security baseline using **Azure Entra ID Managed
Identities** with Service Bus RBAC. All Azure services enforce encryption in transit (TLS 1.2+)
and at rest by default, satisfying the security baseline with zero custom cryptography code.
This is the Tier 0 foundation spec (S01) — every other AVIS spec depends on it.

## Technical Context

**Language/Version**: Python 3.12 (agent SDK, registry microservice, config gateway); Bicep + Azure CLI (IaC)  
**Primary Dependencies**: Azure Container Apps, Azure Service Bus (Standard tier), Azure Cosmos DB (NoSQL API), Azure App Configuration (Standard), Azure Monitor + Application Insights, Azure Blob Storage, Azure Entra ID + Managed Identity, Azure Key Vault  
**Storage**: Azure Cosmos DB (agent registry, audit log entries); Azure Blob Storage (normalized datasets, versioned); Azure Service Bus (in-flight messages, 72-hour retention per FR-009)  
**Testing**: pytest + Azure SDK test doubles; JSON Schema validation (jsonschema library); integration tests via ephemeral Azure preview environment; e2e acceptance tests mapped to all 5 user stories  
**Target Platform**: Azure Cloud — single-region with redundancy (East Asia or Southeast Asia); Azure Container Apps Environment per deployment stage (dev / staging / prod)  
**Project Type**: Cloud platform / infrastructure-as-code + platform microservices + agent SDK library  
**Performance Goals**: Message delivery p95 < 5 s (SC-003); ≥ 10 concurrent agents without degradation (SC-006); config refresh within 60 s (SC-005); platform restart recovery < 10 min (SC-008)  
**Constraints**: 99.9% uptime (SC-009); zero unauthorized topic access (SC-007); at-least-once message delivery (FR-007); message ordering within a single topic partition (FR-008)  
**Scale/Scope**: 10–15 agents (7 domain + orchestration + ops + test/staging agents); multi-village, multi-region configuration hierarchy; Phase 1 MVP — informational only, no financial transactions

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked post-design below.*

| # | Principle | Requirement | Status | Notes |
|---|-----------|-------------|--------|-------|
| I | Farmer-First & Last-Mile Inclusion | Platform must enable last-mile delivery | ✅ PASS | This spec is infrastructure only; it does not interact with farmers directly. Downstream agents (S06, S08, S09) handle farmer-facing delivery. Platform enables those agents. |
| II | Modular Agent Architecture | Each agent performs a single role; independently deployable/replaceable | ✅ PASS | Container-per-agent with enforced resource limits (FR-003a); rolling updates without platform restart (FR-004); A2A Agent Cards declare single-role contracts (FR-001/002). |
| III | Human-in-the-Loop (NON-NEGOTIABLE) | No autonomous financial/legal/high-impact decisions | ✅ PASS | This spec delivers infrastructure only — no advisory or financial output. HITL enforcement is the responsibility of S05 (Agent Orchestration). |
| IV | Village Data Ownership | Village-owned data; RBAC; data sovereignty | ✅ PASS | Topic-level RBAC via Entra ID (FR-018); configuration hierarchy supports per-village scoping (FR-010); data sovereignty policy enforcement deferred to S02 per spec assumptions; storage hooks provided (FR-022/023). |
| V | Ethical AI & Responsible Use | Explainability; auditability; structured logging | ✅ PASS | Structured logs with W3C correlation IDs (FR-015); config audit log with actor + timestamps (FR-012); security event logging (FR-021); no opaque scoring or AI decision-making in this spec. |
| VI | Phased Evolution & MVP Discipline | Justify complexity; YAGNI | ✅ PASS | No auto-scaling of consumers (deferred per spec clarification); no local message queuing fallback (future enhancement per spec); Service Bus Standard (not Premium) chosen for Phase 1 cost efficiency; complexity justified in research.md. |
| VII | Regional Sensitivity & Inclusivity | Asia-specific deployment; multilingual support | ✅ PASS | Azure Container Apps deployable in East/Southeast Asia regions; hierarchical config supports per-village language settings (FR-010); region-level config overrides support country-specific settings. |
| VIII | Azure-First Platform Strategy | Prefer Azure PaaS; minimize operational overhead; document exceptions | ✅ PASS | All services are Azure PaaS/SaaS with no self-managed infrastructure: Container Apps, Service Bus, Cosmos DB, App Configuration, Monitor/Application Insights, Blob Storage, Entra ID, Key Vault. No exceptions required. |

**Gate Result**: ✅ ALL PASS — proceed to Phase 0 research and Phase 1 design.

**Post-Design Re-check**: ✅ ALL PASS — design artifacts (data-model.md, contracts/) introduce no new violations. Service Bus Standard + Cosmos DB choices are documented with Azure-first rationale in research.md. No autonomous decision-making introduced.

## Project Structure

### Documentation (this feature)

```text
specs/001-platform-infra-runtime/
├── plan.md              # This file
├── research.md          # Phase 0 — Azure service selection rationale and decisions
├── data-model.md        # Phase 1 — Entity model, state machines, validation rules
├── quickstart.md        # Phase 1 — Developer onboarding and agent deployment guide
├── contracts/           # Phase 1 — API schemas and interface contracts
│   ├── agent-card.schema.json         # JSON Schema for A2A Agent Card (FR-001/002)
│   ├── message-envelope.schema.json   # JSON Schema for inter-agent message envelope (FR-006)
│   ├── registry-api.yaml              # OpenAPI spec for Agent Registry service (FR-001–004)
│   ├── config-api.yaml                # OpenAPI spec for Configuration Gateway (FR-010–012)
│   └── health-api.yaml                # OpenAPI spec for Platform Health endpoint (FR-013–016)
└── tasks.md             # Phase 2 output (/speckit.tasks command — NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
infra/
├── bicep/
│   ├── main.bicep                   # Top-level deployment orchestration
│   ├── modules/
│   │   ├── container-apps.bicep     # ACA environment + per-agent app template
│   │   ├── service-bus.bicep        # Namespace, topics, subscriptions, alert rules
│   │   ├── cosmos-db.bicep          # Database + agent-registry and audit-log containers
│   │   ├── app-config.bicep         # App Configuration store + seed key-values
│   │   ├── storage.bicep            # Blob storage account + dataset containers
│   │   ├── monitoring.bicep         # Log Analytics workspace, App Insights, alert rules
│   │   └── identity.bicep           # Managed Identities, RBAC role assignments
│   └── parameters/
│       ├── dev.bicepparam
│       ├── staging.bicepparam
│       └── prod.bicepparam
└── scripts/
    ├── deploy.sh                    # IaC deployment entry point
    ├── register-agent.sh            # CLI wrapper for agent registration via Registry API
    └── validate-contract.sh         # JSON Schema validation helper

platform/
├── registry/                        # Agent Registry microservice (Python / FastAPI)
│   ├── src/
│   │   ├── models/                  # AgentCard, DataContract, RegistryEntry (Pydantic)
│   │   ├── services/                # Registration, discovery, schema validation logic
│   │   └── api/                     # FastAPI routes: POST /agents, GET /agents, GET /agents/{id}
│   ├── Dockerfile
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── contract/                # JSON Schema contract tests
├── config-gateway/                  # Configuration Gateway microservice (Python / FastAPI)
│   ├── src/
│   │   ├── models/                  # ConfigEntry, AuditLogEntry (Pydantic)
│   │   ├── services/                # Hierarchical resolution, App Config SDK + refresh cache
│   │   └── api/                     # FastAPI routes: GET /config, PUT /config, GET /config/audit
│   ├── Dockerfile
│   └── tests/
│       ├── unit/
│       └── integration/
└── sdk/                             # avis-platform SDK — shared library for all agent developers
    ├── avis_platform/
    │   ├── __init__.py
    │   ├── messaging.py             # Service Bus publish / subscribe helpers
    │   ├── registry.py              # Agent Card registration + discovery client
    │   ├── config.py                # App Configuration client with 60-second refresh
    │   ├── telemetry.py             # Application Insights instrumentation (correlation IDs)
    │   └── auth.py                  # DefaultAzureCredential + Managed Identity helpers
    └── tests/

agents/
└── echo/                            # Minimal "echo" acceptance-test agent (US1 / US2)
    ├── Dockerfile
    ├── main.py                      # Subscribes to echo-in, publishes to echo-out
    └── agent-card.json              # A2A Agent Card for the echo agent

tests/
├── e2e/
│   ├── test_agent_deploy.py         # US1: agent deploys → appears in registry as active
│   ├── test_messaging.py            # US2: publisher → subscriber message delivery
│   ├── test_observability.py        # US3: health dashboard + 5-min alert trigger
│   └── test_config.py              # US4: runtime config change without restart
└── security/
    └── test_auth.py                 # US5: valid/invalid credentials + topic RBAC enforcement
```

**Structure Decision**: Multi-package layout with `infra/` (Bicep IaC), `platform/` (registry
microservice + config-gateway + agent SDK), `agents/echo/` (acceptance-test agent), and `tests/`
(e2e + security acceptance suite). This separation keeps infrastructure, platform services, and
agent code independently deployable and testable — aligned with Constitution Principle II
(Modular Agent Architecture). Platform services and the echo agent are deployed as Azure Container
Apps, provisioned entirely from `infra/bicep/`.

## Complexity Tracking

No Constitution violations requiring justification. All selected services are standard Azure PaaS
with lower operational overhead than the alternatives evaluated. See `research.md` for full
comparison of rejected alternatives (AKS, Event Hubs, Event Grid, Azure SQL, custom config
service) with documented rationale per Constitution Principle VIII.
