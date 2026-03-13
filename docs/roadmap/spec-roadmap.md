# AVIS Asia — Feature Specification Roadmap

## Tier 0 — Platform Foundation

| Spec | Name | Depends on | Purpose |
|------|------|-----------|---------|
| **S01** | Platform Infrastructure & Agent Runtime | — | Shared compute, inter-agent messaging, storage, config, security, observability |

## Tier 1 — Core Data & Governance

| Spec | Name | Depends on | Purpose |
|------|------|-----------|---------|
| **S02** | Village Identity & Data Governance | S01 | Entity model (villages, farmers, cooperatives), RBAC, data ownership, sovereignty |
| **S03** | Data Ingestion & Normalization | S01 | Source connectors (weather, satellite, prices, soil, gov), format harmonization, scheduling |
| **S04** | Data Quality & Observability | S03 | Quality flags, anomaly detection, staleness checks, data lineage |

## Tier 2 — Orchestration & Delivery

| Spec | Name | Depends on | Purpose |
|------|------|-----------|---------|
| **S05** | Agent Orchestration & HITL | S01, S03, S04 | Agent workflow coordination, sequencing, human review checkpoints |
| **S06** | Last-Mile Delivery Channels | S05 | Voice scripts, SMS, dashboard cards, noticeboards, multilingual output |
| **S07** | Village Deployment & Operations | S01, S02 | Village onboarding, deployment pipeline, offline resilience, facilitator tools |

## Tier 3 — Domain Agents (can be parallel)

| Spec | Name | Depends on | Purpose |
|------|------|-----------|---------|
| **S08** | Climate Risk & Early Alerts | S03, S04, S05, S06 | 5-day localized alerts (flood, drought, pest, salinity), preventive guidance |
| **S09** | Agronomic Advisory | S03, S04, S05, S06 | Crop/season-specific planting, input, harvest guidance |
| **S10** | Market Intelligence | S03, S04, S05, S06 | Price trends, selling windows, demand signals, read-only trader portal |

## Tier 4 — Extended Capabilities

| Spec | Name | Depends on | Purpose |
|------|------|-----------|---------|
| **S11** | Cooperative Coordination | S10 | Village-level supply aggregation, coordinated sales/input planning |
| **S12** | Micro-Insurance & Credit Readiness | S04, S08 | Risk/readiness summaries, preparedness guidance, financial awareness |

## Dependency Graph

```
S01 ─────────────────────────────────────────┐
 ├── S02 ──── S07                            │
 ├── S03 ──── S04                            │
 │             │                             │
 │         S05 ┘ (S01 + S03 + S04)           │
 │          │                                │
 │         S06                               │
 │          │                                │
 │    ┌─────┼─────┐                          │
 │   S08   S09   S10                         │
 │    │           │                          │
 │   S12         S11                         │
 └───────────────────────────────────────────┘
```

## Build Order Summary

1. **S01** first (everything depends on it)
2. **S02, S03** in parallel (both depend only on S01)
3. **S04** after S03
4. **S05** after S03 + S04
5. **S06, S07** in parallel (S06 after S05; S07 after S01 + S02)
6. **S08, S09, S10** in parallel (all share same dependencies)
7. **S11** after S10; **S12** after S04 + S08
