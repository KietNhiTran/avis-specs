# Implementation Plan: Platform Infrastructure & Agent Runtime

**Branch**: `001-platform-infra-runtime` | **Date**: 2026-03-13 | **Spec**: [specs/001-platform-infra-runtime/spec.md](../../001-platform-infra-runtime/spec.md)  
**Input**: Feature specification from `/specs/001-platform-infra-runtime/spec.md`

## Summary

Provision the shared Azure-hosted platform that all AVIS agents depend on. This covers the A2A-compliant agent registry, topic-based pub/sub messaging (Azure Service Bus), container-per-agent compute (Azure Container Apps), hierarchical configuration management (Azure App Configuration), structured observability (Azure Monitor + Log Analytics), and the security baseline (Microsoft Entra ID managed identities, Azure Key Vault, TLS-in-transit, encryption-at-rest). All service choices follow Constitution Principle VIII (Azure-First) and are validated in `research.md`.

## Technical Context

**Language/Version**: Bicep (IaC), Python 3.12 (agent SDK & registry service), YAML (pipeline definitions)  
**Primary Dependencies**: Azure Container Apps, Azure Service Bus (Premium), Azure App Configuration, Azure Monitor / Log Analytics / Application Insights, Microsoft Entra ID (workload managed identities), Azure Key Vault, Azure Container Registry, Azure Blob Storage  
**Storage**: Azure Blob Storage (datasets), Azure Table Storage (registry state / agent cards), Azure Key Vault (secrets)  
**Testing**: pytest + testcontainers (unit/integration), Bicep linter + `az deployment validate` (IaC), GitHub Actions CI  
**Target Platform**: Azure cloud — Australia East primary region (single-region, HA via zone-redundancy per SC-009)  
**Project Type**: Platform infrastructure — IaC + agent SDK library + registry microservice  
**Performance Goals**: ≤5 s p95 publish→consume latency (SC-003); ≥99.9% uptime (SC-009); platform supports ≥10 concurrent agents (SC-006)  
**Constraints**: 72 h default message retention (FR-009); queue alert at 80% capacity (FR-009a); agents fail-fast when messaging unavailable (FR-009b); config changes effective within 60 s (SC-005)  
**Scale/Scope**: Initial 10 agents (7 domain + orchestration + test/staging); single Azure region; village/region/system config hierarchy

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Assessment | Notes |
|---|-----------|------------|-------|
| I | Farmer-First & Last-Mile Inclusion | ✅ PASS | Infrastructure layer only; no farmer-facing surface in this spec. Downstream agents (S02–S12) enforce last-mile delivery. |
| II | Modular Agent Architecture | ✅ PASS | Container-per-agent (FR-003a), A2A protocol registry (FR-001/FR-002), stable data contracts per topic. Each agent independently deployable and replaceable. |
| III | Human-in-the-Loop (NON-NEGOTIABLE) | ✅ PASS | Platform is informational infrastructure. No advisory decisions are made here; all high-impact outputs remain with domain agents governed by Human-in-the-Loop rules. |
| IV | Village-Centric Governance & Data Ownership | ✅ PASS | Three-level config hierarchy (system → region → village) in FR-010. Audit log on every config change (FR-012). S02 will layer data-sovereignty enforcement on top. |
| V | Ethical AI & Responsible Use | ✅ PASS | Structured logs with correlation IDs (FR-015), full auditability of config changes and auth events (FR-021). No opaque AI decisions in this layer. |
| VI | Phased Evolution & MVP Discipline | ✅ PASS | Spec scoped to MVP platform primitives. Future enhancements (local queuing, auto-scaling consumers) explicitly deferred and labelled in spec. |
| VII | Regional Sensitivity & Inclusivity | ✅ PASS | Hierarchical config supports per-village language/endpoint settings. Infrastructure itself is region-agnostic. |
| VIII | Azure-First Platform Strategy | ✅ PASS | Azure Container Apps (managed containers), Azure Service Bus Premium (messaging), Azure App Configuration (hierarchical config), Azure Monitor/Log Analytics (observability), Microsoft Entra ID (auth), Azure Key Vault (secrets). All IaaS/self-managed alternatives explicitly rejected in `research.md`. |

**Gate result**: ✅ ALL GATES PASS — proceed to Phase 0.

**Post-Design Re-check** (after Phase 1): Contracts, data model, and quickstart all use Azure-native primitives with no self-managed services introduced. Gate remains PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-platform-infra-runtime/
├── plan.md              # This file
├── research.md          # Phase 0 — Azure service selection decisions
├── data-model.md        # Phase 1 — key entities and relationships
├── quickstart.md        # Phase 1 — developer getting-started guide
├── contracts/
│   ├── agent-card.schema.json        # A2A AgentCard — JSON Schema Draft 2020-12
│   ├── message-envelope.schema.json  # Message envelope — JSON Schema Draft 2020-12
│   └── registry-api.openapi.yaml     # Agent Registry REST API — OpenAPI 3.1
└── tasks.md             # Phase 2 output (generated by /speckit.tasks — NOT created here)
```

### Source Code (repository root, future implementation)

```text
infra/
├── main.bicep                    # Root IaC entrypoint
├── modules/
│   ├── container-apps-env.bicep  # Azure Container Apps environment
│   ├── service-bus.bicep         # Azure Service Bus namespace + topics
│   ├── app-configuration.bicep   # Azure App Configuration store
│   ├── monitoring.bicep          # Log Analytics workspace + App Insights
│   ├── key-vault.bicep           # Azure Key Vault
│   └── storage.bicep             # Azure Blob + Table Storage accounts
└── parameters/
    ├── dev.bicepparam
    └── prod.bicepparam

sdk/
├── python/
│   ├── avis_platform/
│   │   ├── registry.py           # Agent registry client (A2A)
│   │   ├── messaging.py          # Service Bus publish/subscribe wrapper
│   │   ├── config.py             # App Configuration hierarchical client
│   │   ├── observability.py      # Logging + metrics helpers
│   │   └── models/               # Pydantic data models (AgentCard, Message, etc.)
│   ├── tests/
│   │   ├── unit/
│   │   └── integration/
│   └── pyproject.toml

services/
└── registry-api/
    ├── src/                      # FastAPI registry service
    └── tests/

.github/
└── workflows/
    ├── infra-validate.yml        # Bicep lint + validate on PR
    └── sdk-test.yml              # Python SDK test suite on PR
```

**Structure Decision**: Monorepo layout with `infra/` (IaC), `sdk/python/` (agent SDK), and `services/registry-api/` (registry microservice). Separation mirrors the three independently deployable components of the platform. All live in the AVIS monorepo root.

## Complexity Tracking

> No Constitution Check violations — section included for completeness only.

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|--------------------------------------|
| Azure Service Bus Premium (vs Standard) | VNet integration required for private agent communication; 1 MB message size support; geo-redundancy eligible | Standard tier lacks VNet integration, 256 KB message limit too small for normalized datasets, no redundancy |
| Three-project layout (infra + sdk + registry-api) | IaC, SDK, and registry service have independent release cadences and test strategies | Single project would couple Bicep deployment lifecycle to Python service deploys, breaking independent agent deployability (Principle II) |
