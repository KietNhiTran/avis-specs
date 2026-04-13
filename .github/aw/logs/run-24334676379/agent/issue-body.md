## 🏛️ AMA Evaluation Report

> **Evaluator:** AMA Judge — Azure Master Architect Program (Asia)
> **Repository:** KietNhiTran/avis-prototype
> **Date:** 2026-04-13
> **Rubric:** AMA Rubric Asia — 7 categories, 14 criteria, 70 pts total

---

### Category 1: Design (7/10)

- **System architecture, modularity, scalability**: 4/5
  - **Justification:** The repository demonstrates a well-conceived stamp deployment pattern in Bicep, with infrastructure organised into four clearly scoped layers (foundation → data → ai-services → compute). Dedicated documentation in `docs/system/` covers architecture principles, technology stack, and modularity/scalability explicitly. A Mermaid architecture diagram in `concept/docs/ARCHITECTURE.md` illustrates the full agent topology, data flows, and authentication paths. Four ADRs document significant design decisions. The stamp pattern enables multi-region scaling by adding parameterised deployments rather than rearchitecting.
  - **Recommendation:** The application-level modular decomposition (Orchestrator, Climate, Market, Dashboard as separate Container Apps) is architectural intent only — no `src/` directory yet exists. Implement even a skeleton service per agent to demonstrate the modularity in practice, not just in documentation.

- **Use of design patterns**: 3/5
  - **Justification:** Infrastructure demonstrates the Module pattern (per-concern Bicep modules), RBAC Separation pattern (dedicated `rbac-*.bicep` per resource), and Stamp pattern. The A2A adapter pattern is thoroughly documented in `docs/decisions/2026-04-01-a2a-wrapper-over-full-compliance.md`, citing specific file paths (`src/app/a2a_adapter.py`, `src/app/routes/a2a.py`). However, none of these referenced files exist. The consent-by-design and privacy-gate patterns are described in architecture docs but not implemented.
  - **Recommendation:** Implement the A2A adapter pattern that is already designed — it is one file (`a2a_adapter.py`) and would convert a documented pattern into demonstrated code. This would meaningfully raise both Design and Agentic Behavior scores.

---

### Category 2: Development (3/10)

- **Application demo**: 2/5
  - **Justification:** `docs/demo/demo-mvp-scenario-vietnam.md` is an exceptionally detailed demo narrative with a compelling persona (Nguyễn Văn Minh, 1.8ha Mekong Delta farmer), specific financial stakes (₫216M at risk), voice enrolment flow, autonomous alert sequence, and behind-the-scenes agent orchestration tables. The executive hook is strong. However, there is no runnable application — no `src/` directory, no Dockerfiles, no entry points. The demo exists only as a script, not a demonstration.
  - **Recommendation:** Build the minimum viable demo path: a single voice interaction (CLI or web) that invokes the orchestrator, retrieves from RAG, and returns a climate alert. Even a mocked pipeline that exercises real Azure services would transform this from a compelling story into a compelling proof.

- **Implementation completeness**: 1/5
  - **Justification:** No `src/` directory exists in the repository. Zero application code has been implemented for: Orchestrator Agent, Climate Risk Agent, Market Intelligence Agent, Operations Dashboard, Voice Gateway, Data Generator, or A2A Agent Registry. Only two data utility scripts (`data/rag/ingest.py`, `data/rag/download_documents.py`) contain Python code. The infrastructure (Bicep IaC) is fully implemented, but infrastructure alone does not constitute an application.
  - **Recommendation:** This is the single most impactful gap. Prioritise implementing the Orchestrator Agent and Climate Risk Agent as the minimal demonstration path, even with simulated data sources, to unlock scores across Development, Monitoring, AI Integration, and Agentic Behavior categories simultaneously.

---

### Category 3: Monitoring (5/10)

- **Logging and metrics**: 3/5
  - **Justification:** Infrastructure-level monitoring is comprehensive. `infra/modules/stamp/foundation/monitoring.bicep` provisions Log Analytics (PerGB2018, daily ingestion cap, 30-day retention) and Application Insights (workspace-based, OpenTelemetry ingestion enabled). Diagnostic settings are configured on every PaaS resource: Cosmos DB, all four Storage sub-services (blob/table/queue/file), Key Vault (audit + allLogs), Azure AI Foundry (Audit + RequestResponse), APIM, and Container Apps Environment. The architecture documentation references OpenTelemetry distributed tracing and custom agricultural metrics (advisory accuracy, voice recognition success rate, orchestration flow tracing).
  - **Recommendation:** Application-level structured logging and custom metrics cannot be evaluated without application code. When implementing agents, instrument with `azure-monitor-opentelemetry` from day one — add `APPLICATIONINSIGHTS_CONNECTION_STRING` to Container App env vars (the infra already outputs this connection string) and emit a `climate_alert_issued` custom metric to make the monitoring infrastructure meaningful.

- **Error handling and alerting**: 2/5
  - **Justification:** Health probes (liveness at `/healthz`, readiness at `/readyz`) are defined in `infra/modules/stamp/compute/container-app.bicep` with appropriate initial delays and failure thresholds. Diagnostic settings capture audit and request logs. However, no Azure Monitor alert rules or action groups are provisioned anywhere in the Bicep modules. No application-level error handling code exists.
  - **Recommendation:** Add at least one Azure Monitor alert rule in Bicep — for example, an alert on `requests/failed` in Application Insights with an Action Group sending email to `apimPublisherEmail`. This would be ~20 lines of Bicep and would meaningfully demonstrate alerting intent without requiring application code.

---

### Category 4: AI Integration (7/10)

- **Use of AI technologies**: 3/5
  - **Justification:** Azure AI Foundry V2 (GPT-4.1 + text-embedding-3-large) is fully provisioned in `infra/modules/stamp/ai-services/foundry.bicep`. Azure AI Search (Basic SKU) is provisioned for RAG. The knowledge corpus is substantive: 11 prioritised PDF documents from IRRI and FAO covering rice agronomy, climate adaptation, and regional best practices, plus web-scraped content from the IRRI Knowledge Bank (20+ markdown files across rice doctor, training, and postharvest topics). Voice Live API replaces standalone Speech Service (ADR documented). The RAG ingestion script (`data/rag/ingest.py`) is a complete, well-structured Python module with vector search configuration.
  - **Recommendation:** Run the ingestion pipeline against the provisioned Azure AI Search instance to populate the index and provide evidence of end-to-end AI integration. Even a `dry-run-output.json` showing chunked documents and embedding counts would demonstrate pipeline execution.

- **AI model selection and deployment**: 4/5
  - **Justification:** Model selection is well-reasoned and documented. GPT-4.1 on GlobalStandard SKU is correct for Southeast Asia (gpt-4o GlobalStandard is not available in `southeastasia`; explicitly documented in `docs/decisions/2026-06-13-model-sku-region-availability-southeastasia.md`). text-embedding-3-large (3072 dimensions) is the strongest available embedding model with superior multilingual performance. `disableLocalAuth: true` enforces zero-key architecture. `raiPolicyName: 'Microsoft.Default'` and `versionUpgradeOption: 'OnceNewDefaultVersionAvailable'` are both set. The Voice Live API ADR shows thoughtful model consolidation.
  - **Recommendation:** Add a model evaluation step — even a simple benchmark comparing response quality for Vietnamese agricultural queries. Document it in `docs/decisions/` to demonstrate rigorous model selection rather than assumed correctness.

---

### Category 5: Agentic Behavior (2/10)

- **Autonomy and orchestration**: 1/5
  - **Justification:** The autonomous orchestration design is one of the most detailed parts of the repository. `docs/future-specs/autonomous-agent-orchestration.md` describes a two-phase model (simulated pipeline for MVP, Event Grid-driven for production). The Vietnam demo scenario illustrates overnight autonomous alert generation with four simulated data sources correlated by the Orchestrator Agent. But without a `src/` directory, there is no implemented agent runtime, no Microsoft Agent Framework integration, and no orchestration logic.
  - **Recommendation:** Implement the Orchestrator Agent as a FastAPI service with a single `/orchestrate` endpoint that accepts a farmer query, calls the Climate Risk Agent and a RAG retrieval function, and returns a consolidated response. This is the critical path item — the backbone of the entire demo.

- **Multi-agent coordination**: 1/5
  - **Justification:** The A2A adapter pattern is documented in a detailed ADR citing specific files (`src/app/a2a_adapter.py`, `tests/test_a2a_adapter.py`) — neither of which exists. Cosmos DB containers for `agent-registry` are defined in the architecture, but no agent registry service has been implemented. No inter-agent communication code of any kind exists.
  - **Recommendation:** Implement the Agent Registry as the second priority after the Orchestrator — it is a simple CRUD FastAPI service over Cosmos DB. The ADR already has the design; it just needs to be coded.

---

### Category 6: Additional Architecture Features (11/15)

- **Security**: 4/5
  - **Justification:** Security posture is strong at the infrastructure level. Managed identity is used throughout (system-assigned on Container Apps, AI Foundry, and APIM; user-assigned for ACR image pulls). Key Vault uses `enableRbacAuthorization: true`. AI Foundry has `disableLocalAuth: true`. GitHub Actions uses OIDC federation — no stored long-lived credentials. APIM enforces TLS 1.2 minimum (TLS 1.0, 1.1, SSL 3.0 explicitly disabled). Key Vault has purge protection and 90-day soft delete. Dedicated `rbac-*.bicep` modules enforce least privilege per service. Ethical AI governance documented in `docs/governance/ethical-ai.md`.
  - **Recommendation:** Private endpoints for AI services remain the most important security gap (tracked in `docs/backlog/p1-private-endpoints-ai-services.md`). For the prototype, add at least one Network Security Group to demonstrate network-level defence-in-depth.

- **Performance and reliability**: 3/5
  - **Justification:** Container Apps have liveness and readiness health probes with appropriate thresholds. Min/max replica counts are parameterised (default 0–1 for prototype, extensible to 10). The stamp deployment pattern enables horizontal scaling by region. The `logDailyQuotaGb` parameter enforces a cost ceiling.
  - **Recommendation:** Add KEDA-based scaling rules to the Container App module (e.g., HTTP request-based autoscaling). Document an SLA target in `docs/metrics/` — even a prototype-tier target (e.g., 95% uptime, <3s voice latency) would show performance design intent.

- **Deployment and CI/CD**: 4/5
  - **Justification:** Three well-structured GitHub Actions workflows: `ci.yml` (PR validation: ruff lint, pytest, Bicep validate, Docker build with dynamic service discovery), `deploy-infra.yml` (OIDC auth, SP object ID auto-resolution, subscription-scoped deployment), `deploy-apps.yml` (ACR Tasks remote build, dynamic matrix from changed `src/` dirs, Container App create/update/verify). Path-based triggers, concurrency controls, and manual dispatch are all present.
  - **Recommendation:** Add a Bicep `--what-if` step to `deploy-infra.yml`. Add a manual approval gate (GitHub Environments protection rule) for production. Add an integration test stage to `ci.yml` running `pytest -k integration` after Docker build succeeds.

---

### Category 7: Presentation & Documentation (4/5)

- **Clarity of explanation and presentation**: 4/5
  - **Justification:** Documentation quality is consistently high across the full project lifecycle: problem statement, business case, vision, scope (MVP boundaries, regional context, last-mile inclusion), system design, governance (ethical AI, data ownership), research, demo scenarios (Vietnam primary + Australia reference), ADRs (4 decisions with context/options/trade-offs), metrics, and backlog. The Vietnam demo scenario is particularly strong and would work as a live presentation narrative. `concept/docs/ARCHITECTURE.md` provides a thorough solution overview suitable for an executive audience.
  - **Recommendation:** Correct the typos that degrade polish (`Microosft`, `aprpoach`, `obserbility` in `docs/system/Technology-stack.md`). Add a root-level `README.md` — the repository has no entry point for a first-time reviewer. Create a presentation deck or recorded demo video linked from the README.

---

### 📊 Score Summary

| Category | Score | Max |
|----------|-------|-----|
| Design | 7 | 10 |
| Development | 3 | 10 |
| Monitoring | 5 | 10 |
| AI Integration | 7 | 10 |
| Agentic Behavior | 2 | 10 |
| Additional Architecture Features | 11 | 15 |
| Presentation & Documentation | 4 | 5 |
| **Total** | **39** | **70** |

---

### 🎓 Grade: D/F

AVIS Asia is architecturally ambitious and intellectually coherent. The infrastructure is production-grade, the documentation is thorough, and the design decisions are well-reasoned. The foundation — stamp deployment, RBAC-everywhere, AI Foundry with region-aware model selection, comprehensive diagnostics, and a detailed demo narrative — is genuinely impressive for a solo developer within the project's stated timeline.

However, the scoring is constrained by a single critical fact: **there is no application code**. The `src/` directory does not exist. Without implemented agents, the rubric criteria for Development, Monitoring (application-level), AI Integration (in-practice), and Agentic Behavior cannot be assessed as anything other than intention. The current score of 39/70 reflects the strength of everything that exists while honestly accounting for the gap between architectural vision and working software.

---

### 🚀 Top 3 Priorities for Improvement

1. **Implement application code in `src/`** — The single highest-leverage action. Even a minimal FastAPI skeleton for the Orchestrator Agent and Climate Risk Agent with simulated data sources would move the Development score from 3/10 to at least 7/10 and unlock meaningful scores in Monitoring, AI Integration, and Agentic Behavior simultaneously. The architecture is designed; the code just needs to be written.

2. **Add Azure Monitor alert rules to Bicep** — The monitoring infrastructure (Log Analytics + App Insights + diagnostics on all PaaS) is complete, but no alert rules exist anywhere. Adding 20–30 lines of Bicep for a failed-requests alert and a Cosmos DB throttling alert with an Action Group would raise the Monitoring score without requiring application code.

3. **Populate the RAG index and produce a demo artefact** — Run `data/rag/ingest.py` against the provisioned Azure AI Search instance and commit the `dry-run-output.json` with actual chunk counts and embedding confirmation. Then record a 3-minute screen capture of a voice interaction (even mocked) to serve as the demo artefact. This would raise AI Integration and Presentation scores and give evaluators something concrete to assess against the compelling narrative already documented.

---

*Evaluated on 2026-04-13. Evidence-based assessment of observable artefacts in the repository at time of review.*
