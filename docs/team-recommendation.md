# AVIS Asia — Expert Team Recommendation

This document identifies the expert roles required to deliver the AVIS Asia platform
(Agentic Village Intelligence System for Climate-Resilient & Inclusive Agriculture)
successfully. Each role is mapped to the project's specifications (S01–S12), technical
stack, and domain requirements.

---

## 1. Azure Cloud / Platform Architect

**Why needed**: S01 defines a complex Azure-native platform (Container Apps, Service Bus,
Fabric OneLake, App Configuration, Entra ID, Key Vault, Monitor) with strict availability
(99.9%), zone redundancy, disaster recovery (RPO < 1 h, RTO < 15 min), and network
isolation requirements.

| Area | Details |
|------|---------|
| Core expertise | Azure PaaS/SaaS service selection, solution architecture, Well-Architected Framework |
| Key responsibilities | Overall system design, service topology, cost modelling, scalability planning, architecture reviews |
| Relevant specs | S01 (platform infra), S07 (village deployment), all specs (cross-cutting) |
| Key deliverables | Architecture decision records, reference architecture diagrams, capacity plan |

---

## 2. AI / ML Engineer — Agentic Systems

**Why needed**: The platform is built around a multi-agent architecture using the Microsoft
Agent Framework with A2A protocol v1.0 for agent discovery, communication, and
orchestration. Agents must autonomously collaborate, support human-in-the-loop checkpoints,
and integrate Azure AI services (Content Safety, AI models).

| Area | Details |
|------|---------|
| Core expertise | Multi-agent orchestration, A2A protocol, Microsoft Agent Framework (`agent-framework-a2a`), prompt engineering, Azure AI services |
| Key responsibilities | Agent base class design, A2A Agent Card integration, orchestration workflows, HITL checkpoint logic, Content Safety filtering |
| Relevant specs | S01 (agent runtime), S05 (orchestration & HITL), S08–S12 (domain agents) |
| Key deliverables | Base agent implementation, orchestration engine, agent interaction patterns |

---

## 3. Python Backend Developer

**Why needed**: All agents and the Agent Registry API are implemented in Python 3.11 with
FastAPI. The developer builds the registry REST API, Pydantic models, Service Bus messaging
wrappers, and the configuration client.

| Area | Details |
|------|---------|
| Core expertise | Python 3.11, FastAPI, Pydantic, async programming, Azure SDK for Python |
| Key responsibilities | Registry API (CRUD, A2ACardResolver), agent base class, Service Bus pub/sub wrappers, App Configuration client, health probe endpoints |
| Relevant specs | S01 (registry API, agent base, messaging), S02 (identity models), S05 (workflow logic) |
| Key deliverables | `src/registry/`, `src/agent_base/`, `src/agents/echo_agent/`, integration with Azure services |

---

## 4. Azure Infrastructure / DevOps Engineer

**Why needed**: All infrastructure is defined as Bicep IaC (FR-030). GitHub Actions
workflows automate contract validation (FR-031), container image builds, and deployment
pipelines. Village onboarding (S07) requires reproducible, parameterised deployments.

| Area | Details |
|------|---------|
| Core expertise | Bicep, Azure Resource Manager, GitHub Actions, Azure Container Registry, CI/CD pipelines |
| Key responsibilities | Bicep modules (Container Apps Env, Service Bus, App Configuration, Fabric, Monitor, ACR), parameterised environments (dev/prod), deployment automation, contract validation workflows |
| Relevant specs | S01 (IaC, FR-030/FR-031), S07 (village deployment & operations) |
| Key deliverables | `infra/` Bicep modules, GitHub Actions workflows, environment parameter files |

---

## 5. Data Engineer

**Why needed**: S03 (Data Ingestion & Normalization) and S04 (Data Quality & Observability)
require source connectors for weather, satellite, price, soil, and government data feeds.
Data is stored in Microsoft Fabric OneLake in Delta Lake format with versioning, lineage,
and quality checks.

| Area | Details |
|------|---------|
| Core expertise | Microsoft Fabric, OneLake, Delta Lake, data pipelines, ETL/ELT, data quality frameworks |
| Key responsibilities | Source connectors, format harmonisation, scheduling, quality flags, anomaly detection, staleness checks, data lineage tracking |
| Relevant specs | S03 (data ingestion), S04 (data quality), S01 (OneLake storage layer) |
| Key deliverables | Ingestion pipelines, data quality rules, lineage metadata, normalised dataset schemas |

---

## 6. Security Engineer

**Why needed**: The platform enforces a strict security baseline (FR-017 through FR-021c):
Managed Identity (no API keys), OAuth 2.0 client credentials, VNet with Private Endpoints,
Key Vault with RBAC, TLS 1.2+/mTLS, and Azure AI Content Safety filtering. S02 adds
village-level RBAC and data sovereignty.

| Area | Details |
|------|---------|
| Core expertise | Azure Entra ID, Managed Identity, OAuth 2.0, network security (VNet/Private Endpoints), Key Vault, RBAC, Content Safety |
| Key responsibilities | Identity architecture, topic-level authorisation, network isolation, secret management, content filtering, security event logging, threat modelling |
| Relevant specs | S01 (security baseline), S02 (data governance & sovereignty), all specs (cross-cutting) |
| Key deliverables | Security architecture, RBAC role definitions, network topology, Key Vault policies, Content Safety configuration |

---

## 7. Site Reliability / Observability Engineer

**Why needed**: FR-013 through FR-016 and FR-032 through FR-034 require distributed
tracing (OpenTelemetry + App Insights), structured JSON logging with correlation IDs,
alerting rules for agent health, queue depth, dead-letter growth, and resource utilisation.
The 99.9% uptime SLA requires proactive monitoring and incident response.

| Area | Details |
|------|---------|
| Core expertise | Azure Monitor, Application Insights, OpenTelemetry, Log Analytics, alerting, incident response |
| Key responsibilities | Observability instrumentation, W3C traceparent propagation, structured logging, alert rule configuration, health dashboards, SLA/SLO tracking, circuit breaker tuning |
| Relevant specs | S01 (observability, reliability), S04 (data quality observability), S07 (ops runbook) |
| Key deliverables | Monitoring dashboards, alert rules, runbooks, distributed tracing setup |

---

## 8. UX / Accessibility Designer — Last-Mile Interfaces

**Why needed**: S06 (Last-Mile Delivery) requires voice-first, multilingual interfaces
targeting farmers without smartphones or digital literacy. Delivery channels include voice
scripts, SMS, dashboard cards, and village noticeboards. The design must be inclusive,
explainable, and culturally appropriate across South and Southeast Asia.

| Area | Details |
|------|---------|
| Core expertise | Voice-first UX, inclusive design, low-literacy interfaces, multilingual content design, accessibility standards |
| Key responsibilities | Voice script design, SMS alert templates, dashboard card layouts, noticeboard formats, user testing with farmers and facilitators |
| Relevant specs | S06 (last-mile delivery), S07 (facilitator tools), S08–S10 (domain agent output formats) |
| Key deliverables | Interface prototypes, voice interaction flows, content templates, accessibility guidelines |

---

## 9. Domain Expert — Climate & Meteorology

**Why needed**: S08 (Climate Risk & Early Alerts) requires an expert who can interpret
weather forecasts, satellite-derived indicators, local sensor data, and government
advisories to produce localised 5-day early warnings for floods, droughts, pests, and
salinity intrusion across diverse Asian agro-ecological zones.

| Area | Details |
|------|---------|
| Core expertise | Tropical meteorology, climate risk modelling, remote sensing / satellite imagery interpretation, disaster early-warning systems |
| Key responsibilities | Define climate alert thresholds (flood, drought, pest, salinity), calibrate risk models to local agro-ecological zones, translate raw weather signals into actionable farmer-level alerts, validate alert accuracy |
| Relevant specs | S08 (climate risk & early alerts) |
| Key deliverables | Climate risk models, alert threshold definitions, signal-to-alert mapping rules, validation metrics |

---

## 10. Domain Expert — Agronomy

**Why needed**: S09 (Agronomic Advisory) delivers crop- and season-specific guidance on
planting timing, input use, and harvest timing. This requires deep knowledge of tropical
crop science, soil conditions, pest management, and how climate signals translate into
practical field-level advice for smallholder farmers.

| Area | Details |
|------|---------|
| Core expertise | Tropical agronomy, crop science, soil science, integrated pest management, smallholder farming systems in South/Southeast Asia |
| Key responsibilities | Design crop-specific guidance models (planting, input, harvest), adapt agronomic advice to local soil and climate conditions, define decision trees for actionable field recommendations, validate guidance with extension services |
| Relevant specs | S09 (agronomic advisory) |
| Key deliverables | Agronomic decision trees, crop calendars, input recommendation rules, soil-climate adaptation matrices |

---

## 11. Domain Expert — Agricultural Markets & Economics

**Why needed**: S10 (Market Intelligence) monitors local, regional, and cross-border price
trends and identifies favourable selling windows. This requires expertise in commodity
markets, price analysis, supply-demand dynamics, and trade patterns specific to Asian
agricultural value chains.

| Area | Details |
|------|---------|
| Core expertise | Agricultural commodity markets, price analysis, supply-demand forecasting, trade economics, Asian value chains |
| Key responsibilities | Define market signal interpretation rules, identify favourable selling windows, design price trend indicators, calibrate demand signal detection, support trader portal requirements |
| Relevant specs | S10 (market intelligence) |
| Key deliverables | Price trend models, selling-window signal rules, demand indicator definitions, market data source specifications |

---

## 12. Domain Expert — Cooperative & Supply Chain

**Why needed**: S11 (Cooperative Coordination) aggregates village-level supply signals to
enable coordinated sales, input purchases, and buyer negotiations. This requires expertise
in cooperative governance, collective bargaining, supply chain aggregation, and the
specific dynamics of smallholder cooperative structures across Asia.

| Area | Details |
|------|---------|
| Core expertise | Cooperative governance, collective bargaining, agricultural supply chain management, village-level aggregation models |
| Key responsibilities | Design supply aggregation logic, define coordination signals for collective sales and input planning, model negotiation preparation workflows, align with existing cooperative structures |
| Relevant specs | S11 (cooperative coordination) |
| Key deliverables | Supply aggregation models, coordination signal definitions, cooperative workflow designs, negotiation readiness criteria |

---

## 13. Domain Expert — Agricultural Finance & Insurance

**Why needed**: S12 (Micro-Insurance & Credit Readiness) provides risk and readiness
summaries to support financial inclusion. This requires expertise in micro-insurance
products, agricultural credit, climate-indexed insurance, and financial literacy
programmes — without crossing into automated underwriting (Phase 1 constraint).

| Area | Details |
|------|---------|
| Core expertise | Micro-insurance product design, agricultural credit assessment, climate-indexed insurance, financial inclusion programmes, rural financial literacy |
| Key responsibilities | Define risk/readiness scoring criteria, design preparedness guidance, ensure Phase 1 informational-only constraints are met, align readiness outputs with insurer/lender expectations |
| Relevant specs | S12 (micro-insurance & credit readiness) |
| Key deliverables | Risk/readiness assessment criteria, preparedness guidance frameworks, financial awareness content, insurer integration specifications |

---

## 14. QA / Test Engineer

**Why needed**: The project uses contract tests (OpenAPI 3.1, JSON Schema Draft 2020-12),
integration tests, and schema validation (FR-031). Each spec defines detailed acceptance
scenarios with measurable success criteria. Automated testing is critical for a
multi-agent platform where contract compatibility determines system reliability.

| Area | Details |
|------|---------|
| Core expertise | pytest, contract testing, OpenAPI/JSON Schema validation, integration testing, CI test automation |
| Key responsibilities | Contract test suites, integration test scenarios, schema validation on PR, acceptance scenario verification, load/performance testing against SLAs |
| Relevant specs | S01 (contract validation, acceptance scenarios), all specs (each has defined acceptance criteria) |
| Key deliverables | `tests/contract/`, `tests/integration/`, `tests/unit/`, CI test pipelines |

---

## 15. Localisation / NLP Specialist

**Why needed**: AVIS targets linguistically diverse regions across South and Southeast
Asia. Voice-first delivery (S06) requires local-language speech-to-text and text-to-speech.
Agronomic and climate advisory outputs must be understandable by farmers with low digital
literacy in their native language.

| Area | Details |
|------|---------|
| Core expertise | Multilingual NLP, speech-to-text/text-to-speech, Azure AI Speech, translation models, low-resource language processing |
| Key responsibilities | Local language support, voice script generation, translation pipelines, cultural adaptation of advisory content, multilingual content validation |
| Relevant specs | S06 (last-mile delivery), S08–S10 (domain agent output localisation) |
| Key deliverables | Language models/integrations, translation pipelines, voice interaction scripts, localised content templates |

---

## 16. Product Manager / Technical Project Lead

**Why needed**: AVIS has 12 interdependent specs across 5 tiers with a defined build
order. Village-level deployments require stakeholder coordination with farmers,
cooperatives, governments, and traders. The AMA (Azure Master Architect) rubric drives
evaluation across design, development, monitoring, AI integration, and presentation.

| Area | Details |
|------|---------|
| Core expertise | Agile project management, stakeholder coordination, agricultural/social impact programmes, Azure programme delivery |
| Key responsibilities | Roadmap execution (S01→S12 build order), sprint planning, stakeholder management (farmers, cooperatives, government, traders), risk management, AMA submission coordination |
| Relevant specs | All specs (cross-cutting), roadmap, business case |
| Key deliverables | Project plan, sprint backlogs, stakeholder communication, risk register, AMA submission |

---

## Team Summary

| # | Role | Count | Primary Tier |
|---|------|-------|-------------|
| 1 | Azure Cloud / Platform Architect | 1 | Tier 0 (S01) |
| 2 | AI / ML Engineer — Agentic Systems | 1–2 | Tier 0–2 (S01, S05) |
| 3 | Python Backend Developer | 2–3 | Tier 0–1 (S01, S02, S03) |
| 4 | Azure Infrastructure / DevOps Engineer | 1 | Tier 0, 2 (S01, S07) |
| 5 | Data Engineer | 1–2 | Tier 1 (S03, S04) |
| 6 | Security Engineer | 1 | Tier 0–1 (S01, S02) |
| 7 | Site Reliability / Observability Engineer | 1 | Tier 0 (S01) |
| 8 | UX / Accessibility Designer | 1 | Tier 2 (S06) |
| 9 | Domain Expert — Climate & Meteorology | 1 | Tier 3 (S08) |
| 10 | Domain Expert — Agronomy | 1 | Tier 3 (S09) |
| 11 | Domain Expert — Agricultural Markets & Economics | 1 | Tier 3 (S10) |
| 12 | Domain Expert — Cooperative & Supply Chain | 1 | Tier 4 (S11) |
| 13 | Domain Expert — Agricultural Finance & Insurance | 1 | Tier 4 (S12) |
| 14 | QA / Test Engineer | 1–2 | All tiers |
| 15 | Localisation / NLP Specialist | 1 | Tier 2–3 (S06, S08–S10) |
| 16 | Product Manager / Technical Project Lead | 1 | All tiers |

**Estimated team size**: 17–22 people (core team of ~17, scaling to ~22 during Tier 3–4
parallel agent development).

---

## Hiring Priority by Build Order

| Phase | Specs | Roles needed first |
|-------|-------|--------------------|
| **Phase 1** — Platform Foundation | S01 | Architect, Python Dev, DevOps, Security, SRE, QA, PM |
| **Phase 2** — Core Data & Governance | S02, S03, S04 | Data Engineer, Python Dev, Security (data sovereignty) |
| **Phase 3** — Orchestration & Delivery | S05, S06, S07 | AI/ML Engineer, UX Designer, Localisation/NLP, DevOps |
| **Phase 4** — Domain Agents | S08–S12 | Climate Expert, Agronomy Expert, Market Expert, Cooperative Expert, Finance/Insurance Expert, AI/ML Engineer, additional Python Devs |
