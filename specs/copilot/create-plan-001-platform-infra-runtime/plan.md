# Implementation Plan: Platform Infrastructure & Agent Runtime

**Branch**: `copilot/create-plan-001-platform-infra-runtime` | **Date**: 2026-03-14 | **Spec**: [spec.md](../../../001-platform-infra-runtime/spec.md)  
**Input**: Feature specification from `/specs/001-platform-infra-runtime/spec.md`

## Summary

Build the shared platform infrastructure that all AVIS agents run on: A2A-compliant agent registry and runtime using **Microsoft Agent Framework** on Azure Container Apps, topic-based pub/sub messaging via Azure Service Bus, synchronous A2A request-response via Agent Framework's built-in A2A layer, hierarchical configuration via Azure App Configuration, unified data storage via Microsoft Fabric OneLake, and end-to-end observability via Azure Monitor + Application Insights. All agents are containerised (one container per agent), built with Microsoft Agent Framework which auto-serves A2A v1.0 Agent Cards. The platform targets 99.9% uptime with single-region redundancy and supports at least 10 concurrent agents.

## Technical Context

**Language/Version**: Python 3.11 (agents + registry API); Bicep (infrastructure as code)  
**Primary Dependencies**: Microsoft Agent Framework (`agent-framework-a2a`) for agent implementation + built-in A2A protocol; Azure Container Apps (compute/isolation); Azure Service Bus Standard (async pub/sub messaging); Azure App Configuration (hierarchical config); Azure Monitor + Application Insights (observability); Microsoft Fabric OneLake (shared dataset storage); Azure Container Registry (image storage); Azure Entra ID + Managed Identity (auth/authz); A2A protocol v1.0 (agent registry + sync communication)  
**Storage**: Microsoft Fabric OneLake (normalised datasets, versioned by agent + timestamp); Azure Service Bus (message retention up to 72 h); Azure Table Storage (agent registry URL index + audit log); Azure Blob Storage (agent artefacts / deployment artefacts)  
**Testing**: pytest (unit + integration); Azure Container Apps test environments; contract tests against OpenAPI/JSON Schema definitions  
**Target Platform**: Azure Cloud — single region (e.g., Southeast Asia — Singapore) with zone redundancy on Service Bus and App Configuration  
**Project Type**: Platform / infrastructure service (registry API + agent base container image + IaC)  
**Performance Goals**: Message delivery p95 < 5 s (FR per SC-003); agent registration < 30 min end-to-end (SC-001); configuration propagation < 60 s (SC-005)  
**Constraints**: 99.9% uptime SLA (SC-009); container-per-agent isolation (FR-003a); A2A v1.0 protocol compliance (FR-001, FR-002); at-least-once message delivery (FR-007); topic-level RBAC (FR-018)  
**Scale/Scope**: 10 concurrent agents (SC-006); single region; ~7 domain agents + orchestrator + test/staging slots per AVIS roadmap

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Evidence |
|---|-----------|--------|----------|
| I | **Farmer-First & Last-Mile Inclusion** | ✅ PASS | This is infrastructure only — no direct farmer interaction. It enables all farmer-facing agents (S02–S12). No compliance concern. |
| II | **Modular Agent Architecture** | ✅ PASS | Container-per-agent (FR-003a), A2A protocol for stable contracts (FR-001/002), independent lifecycle (FR-004), topic-based decoupling (FR-005). |
| III | **Human-in-the-Loop (NON-NEGOTIABLE)** | ✅ PASS | Platform makes no autonomous decisions. All advisory outputs produced by higher-level agents (S03–S12) which must comply separately. |
| IV | **Village-Centric Governance & Data Ownership** | ✅ PASS | Hierarchical config supports per-village overrides (FR-010); topic-level RBAC (FR-018); data sovereignty hooks deferred to S02 per spec assumptions. |
| V | **Ethical AI & Responsible Use** | ✅ PASS | Structured logs + correlation IDs (FR-015); config audit log with actor identity (FR-012); security event logging (FR-021). |
| VI | **Phased Evolution & MVP Discipline** | ✅ PASS | Scoped to 10 agents, single region, no auto-scaling in Phase 1 (noted as future enhancement in spec clarifications). YAGNI respected. |
| VII | **Regional Sensitivity & Inclusivity** | ✅ PASS | Region-level config overrides (FR-010) support per-country variance. Hosting region: Southeast Asia. |
| VIII | **Azure-First Platform Strategy** | ✅ PASS | ACA (compute), Service Bus (messaging), App Configuration (config), Monitor + AppInsights (observability), Fabric OneLake (data), ACR (registry), Entra ID (security), A2A via Managed API. All Azure/Microsoft PaaS. |

**Gate result: PASS — no violations. Proceed to Phase 0.**

### Post-Design Re-check (Phase 1)

| # | Principle | Status | Notes |
|---|-----------|--------|-------|
| II | **Modular Agent Architecture** | ✅ PASS | Contracts directory defines stable OpenAPI + JSON Schema boundaries before implementation. Microsoft Agent Framework enforces per-agent A2A card isolation. |
| VIII | **Azure-First Platform Strategy** | ✅ PASS | Research confirmed Azure Service Bus over Kafka (managed, lower ops); Fabric OneLake over ADLS Gen2 direct (higher abstraction per Principle VIII); ACA over AKS (lower operational overhead); **Microsoft Agent Framework** adopted per Principle VIII "Consider Agent Framework for agent implementation" — auto-serves A2A cards and provides built-in A2A communication, eliminating custom SDK. |

## Project Structure

### Documentation (this feature)

```text
specs/copilot/create-plan-001-platform-infra-runtime/
├── plan.md                                 # This file
├── research.md                             # Phase 0 output
├── data-model.md                           # Phase 1 output
├── quickstart.md                           # Phase 1 output
├── contracts/
│   ├── registry-api.yaml                   # OpenAPI 3.1 — Agent Registry REST API
│   ├── agent-card.schema.json              # JSON Schema — A2A v1.0 AgentCard
│   └── message-envelope.schema.json        # JSON Schema — standard message envelope
└── tasks.md                                # Phase 2 output (speckit.tasks — NOT created here)
```

### Source Code (repository root)

```text
infra/
├── main.bicep                              # Top-level Bicep orchestration
├── modules/
│   ├── container-apps-env.bicep            # Azure Container Apps Environment
│   ├── service-bus.bicep                   # Service Bus namespace + topics
│   ├── app-configuration.bicep             # App Configuration store
│   ├── fabric-workspace.bicep              # Fabric workspace + OneLake
│   ├── monitor.bicep                       # Log Analytics + App Insights
│   └── acr.bicep                           # Azure Container Registry
└── parameters/
    ├── dev.bicepparam
    └── prod.bicepparam

src/
├── registry/                               # Agent Registry REST API (FastAPI)
│   ├── main.py
│   ├── models/                             # Pydantic models (AgentRegistration, etc.)
│   ├── routers/                            # API route handlers
│   └── services/                           # Registry logic: URL index + A2ACardResolver
├── agent_base/                             # Base agent container image + Dockerfile
│   ├── Dockerfile                          # Base image: Python 3.11 + agent-framework-a2a
│   ├── avis_agent.py                       # AVIS base agent class (extends agent-framework Agent)
│   ├── messaging.py                        # Service Bus async pub/sub wrappers (thin)
│   ├── config.py                           # App Configuration client (dynamic refresh)
│   └── observability.py                    # OpenTelemetry + App Insights setup
└── agents/                                 # (Placeholder) individual agent containers (S02–S12)
    └── echo_agent/                         # Example/test agent using Microsoft Agent Framework

tests/
├── contract/                               # Schema validation tests (registry-api.yaml, JSON Schema)
├── integration/                            # ACA + Service Bus end-to-end tests
└── unit/                                   # Pure logic unit tests
```

**Structure Decision**: Platform-as-service with three top-level concerns — `infra/` (Bicep IaC), `src/registry/` (registry API deployed as ACA container), `src/agent_base/` (base container image extended by all domain agents using Microsoft Agent Framework). The previously planned `src/runtime_sdk/` custom SDK is eliminated — Microsoft Agent Framework provides A2A serving and `A2ACardResolver` for discovery. Separate `tests/` tree with contract, integration, and unit sub-trees per constitution Development & Quality Standards.

## Complexity Tracking

> No constitution violations — this table is informational only.

| Decision | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|--------------------------------------|
| Azure Service Bus (Standard tier) over Azure Queue Storage | Topics + subscriptions, dead-letter, 72 h retention, session ordering, RBAC | Queue Storage lacks pub/sub fan-out and per-topic RBAC |
| Microsoft Fabric OneLake over raw Azure Blob Storage | Constitution Principle VIII explicitly recommends Fabric; unified governance, Delta Lake format, Fabric pipelines ready for S03–S12 agents | Blob Storage lacks semantic versioning and Fabric ecosystem integration |
| Separate Registry API container vs embedding in each agent | Enables runtime discovery (FR-002), centralised health tracking (FR-013), single well-known endpoint per A2A spec | Embedding registry in each agent creates peer-to-peer coupling and violates Principle II modular contracts |
| Microsoft Agent Framework over custom Python SDK | Constitution Principle VIII: "Consider Agent Framework for agent implementation"; auto-serves A2A cards, built-in A2A communication, `A2ACardResolver` for discovery — eliminates custom `runtime_sdk/` entirely | Custom SDK requires implementing A2A card serialisation, task lifecycle, and streaming protocol from scratch |
