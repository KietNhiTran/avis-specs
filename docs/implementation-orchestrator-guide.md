# Implementation Orchestrator — User Guide

> Automates parallel dispatch of implementation tasks from `tasks.md` files to specialist coding agents via GitHub Issues.

## Overview

The Implementation Orchestrator is a [GitHub Agentic Workflow](https://github.github.com/gh-aw/introduction/overview/) that reads a structured task file, analyses the dependency graph, and creates GitHub Issues for each parallelisable batch of tasks. Each issue is routed to the appropriate specialist agent based on file-path patterns.

**Workflow file**: `.github/workflows/implementation-orchestrator.md`
**Compiled lock**: `.github/workflows/implementation-orchestrator.lock.yml`

## How It Works

```
tasks.md → Parse phases & dependencies → Build parallel waves → Create GitHub Issues
                                                                      ↓
                                                            Agent picks up issue
                                                                      ↓
                                                            Mark task [x] done
                                                                      ↓
                                                            Re-run workflow
                                                                      ↓
                                                            Next wave dispatched
```

### Wave Lifecycle

1. **Read** — The workflow reads the specified `tasks.md` file
2. **Analyse** — Determines which phase is active and which tasks are unblocked (scans for `[x]` vs `[ ]`)
3. **Wave** — Groups unblocked tasks into parallel waves (respecting file collisions and dependencies)
4. **Dispatch** — Creates a GitHub Issue for each task in the current wave, plus a summary issue
5. **Execute** — Coding agents pick up and implement the tasks
6. **Complete** — Mark completed tasks as `[x]` in `tasks.md`
7. **Repeat** — Re-run the workflow to dispatch the next wave

## Running the Workflow

### Via GitHub UI

1. Go to **Actions** → **Implementation Orchestrator — Parallel Task Dispatcher**
2. Click **Run workflow**
3. Enter the path to the task file (default: `specs/001-platform-infra-runtime/tasks.md`)
4. Click **Run workflow**

### Via GitHub CLI

```bash
gh workflow run implementation-orchestrator.lock.yml \
  -f task_file="specs/001-platform-infra-runtime/tasks.md"
```

## Task File Format

The workflow expects a markdown file with this structure:

```markdown
## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Create project directory structure
- [ ] T002 [P] Initialise Python project with pyproject.toml
- [ ] T003 [P] Configure linting tools
- [ ] T004 [P] Create Bicep parameter files

---

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T005 [P] Create ACR Bicep module in infra/modules/acr.bicep
- [ ] T006 [P] Create Container Apps Bicep module in infra/modules/container-apps-env.bicep

---

## Dependencies & Execution Order

### Phase Dependencies
- Phase 2 depends on Phase 1
- Phase 3+ depends on Phase 2
```

### Key Annotations

| Marker | Meaning |
|--------|---------|
| `[P]` | Task can run in parallel with other `[P]` tasks (no file conflicts) |
| `[US1]`, `[US2]` | User story grouping |
| `- [ ]` | Task not started |
| `- [x]` | Task completed |

### File Collision Detection

Even if two tasks are marked `[P]`, they are placed in separate waves if they modify the same file. For example:

- T002 creates `pyproject.toml`
- T003 modifies `pyproject.toml` (adds linting config)
- → T003 must wait for T002, despite both being `[P]`

## Agent Routing

Tasks are routed to specialist agents based on their target file paths:

| Domain | File Pattern | Agent |
|--------|-------------|-------|
| Infrastructure | `infra/**/*.bicep` | `@devops-engineer` / `@azure-cloud` |
| Registry API | `src/registry/**` | `@python-backend-dev` |
| Agent Framework | `src/agent_base/**` | `@ai-ml-engineer` |
| Security | `**/auth.py`, `**/security*` | `@security-engineer` |
| Monitoring | `infra/dashboards/**`, `**/observability*` | `@sre-engineer` |
| Tests | `tests/**` | `@qa-engineer` |
| Documentation | `docs/**` | `@product-manager` |
| Climate Risk | `src/agents/climate_risk/**` | `@domain-climate` |
| Agronomic | `src/agents/agronomic_advisory/**` | `@domain-agronomy` |
| Market Intel | `src/agents/market_intelligence/**` | `@domain-markets` |
| Cooperative | `src/agents/cooperative/**` | `@domain-cooperative` |
| Micro-Insurance | `src/agents/microinsurance/**` | `@domain-finance` |
| Data Pipeline | `src/data/**` | `@data-engineer` |
| Delivery | `src/delivery/**` | `@ux-designer` |
| Localisation | `**/locales/**`, `**/voice/**` | `@localisation-nlp` |

## Issue Structure

Each dispatched issue follows this format:

**Title**: `⚡ [Wave N] [TXXX] Brief task description`

**Body** includes:
- Task metadata (ID, phase, wave, parallel status, user story)
- Full task description (copied verbatim from tasks.md)
- Target files with create/modify annotations
- Dependency information (completed prerequisites, blocking tasks)
- Spec directory context (sibling artifacts for reference)
- Recommended agent and routing rationale
- Acceptance criteria checklist

## Issue Limits

| Setting | Value |
|---------|-------|
| Max issues per run | 25 (including summary) |
| Max comments per run | 5 |
| Issue grouping | Sub-issues under parent (via `group: true`) |
| Labels | `implementation`, `auto-orchestrated` |

For waves with more than 23 tasks, the workflow splits into sub-waves by dependency order.

## Output

Each workflow run produces:

1. **Task Issues** — One per unblocked task in the current wave
2. **Summary Issue** — Shows progress table, wave schedule, file collision map, and parallelisation metrics
3. **Parent Issue** — Auto-created grouping issue that links all sub-issues (created once on first run)

## After Wave Completion

1. Update `tasks.md` to mark completed tasks: change `- [ ]` to `- [x]`
2. Commit and push the updated `tasks.md`
3. Re-run the workflow to dispatch the next wave
4. The summary issue will show updated progress

## Available Task Files

| Spec | Task File | Status |
|------|-----------|--------|
| S01 — Platform Infrastructure & Agent Runtime | `specs/001-platform-infra-runtime/tasks.md` | ✅ Available |
| S02 — Village Identity & Data Governance | `specs/002-village-identity-governance/tasks.md` | ⏳ Needs `plan.md` first |
| S03 — Data Ingestion & Normalisation | `specs/003-data-ingestion-normalization/tasks.md` | ⏳ Needs `plan.md` first |
| S04 — Data Quality & Observability | `specs/004-data-quality-observability/tasks.md` | ⏳ Needs `plan.md` first |
| S05 — Agent Orchestration & HITL | `specs/005-agent-orchestration-hitl/tasks.md` | ⏳ Needs `plan.md` first |
| S06 — Last-Mile Delivery | `specs/006-last-mile-delivery/tasks.md` | ⏳ Needs `plan.md` first |
| S07 — Village Deployment & Operations | `specs/007-village-deployment-ops/tasks.md` | ⏳ Needs `plan.md` first |
| S08 — Climate Risk & Early Alerts | `specs/008-climate-risk-alerts/tasks.md` | ⏳ Needs `plan.md` first |
| S09 — Agronomic Advisory | `specs/009-agronomic-advisory/tasks.md` | ⏳ Needs `plan.md` first |
| S10 — Market Intelligence | `specs/010-market-intelligence/tasks.md` | ⏳ Needs `plan.md` first |
| S11 — Cooperative Coordination | `specs/011-cooperative-coordination/tasks.md` | ⏳ Needs `plan.md` first |
| S12 — Micro-Insurance & Credit Readiness | `specs/012-microinsurance-credit/tasks.md` | ⏳ Needs `plan.md` first |

To generate a `tasks.md` for a spec, run the `speckit.tasks` command after creating `plan.md`.
