<!--
  Sync Impact Report
  ==================
  Version change: 1.1.0 → 1.2.0 (MINOR — new standard added)
  Modified principles: None renamed or redefined
  Added sections:
    - Principle VIII. Azure-First Platform Strategy (1.1.0)
    - Development & Quality Standards: Definition of Done bullet (1.2.0)
  Removed sections: None
  Templates requiring updates:
    - .specify/templates/plan-template.md ✅ no changes needed
      (Constitution Check section dynamically references this file)
    - .specify/templates/spec-template.md ✅ no changes needed
      (mandatory sections align with principles)
    - .specify/templates/tasks-template.md ✅ no changes needed
      (phased structure and checkpoints align with principles)
  Follow-up TODOs: None
-->

# AVIS Asia Constitution

## Core Principles

### I. Farmer-First & Last-Mile Inclusion
- Every feature MUST be usable by farmers without smartphones,
  continuous internet, or digital literacy.
- Voice-first and multilingual interaction models are the default
  delivery channel; text and app interfaces are secondary.
- Intelligence MUST be delivered through shared village
  infrastructure (noticeboards, kiosks, cooperative dashboards)
  rather than requiring individual devices.
- Outputs MUST be simple, explainable, and suitable for low
  digital literacy environments.

### II. Modular Agent Architecture
- Each agent MUST perform a single, clearly defined role and
  communicate through stable data contracts and protocols.
- Agents MUST be independently deployable, testable, and
  replaceable without disrupting other agents or workflows.
- New agents and data sources MUST be addable without
  requiring system redesign or redeployment of existing agents.
- Deployment MUST scale from a single village to regional
  networks without architectural changes.

### III. Human-in-the-Loop (NON-NEGOTIABLE)
- No fully autonomous financial, legal, or high-impact
  decisions are permitted.
- Human validation MUST precede delivery of critical outputs
  (climate alerts, market recommendations, agronomic guidance).
- Phase 1 is strictly informational — no automated payments,
  insurance underwriting, credit approval, or settlements.
- Autonomous orchestration may only be introduced in Phase 2+
  after demonstrated impact and governance readiness.

### IV. Village-Centric Governance & Data Ownership
- Village-level or council-level entities own all locally
  generated data.
- Clear separation MUST exist between data producers,
  processors, and consumers with role-based access controls.
- External stakeholders (governments, traders, insurers) MUST
  receive only aggregated views; individual farmer data MUST
  NOT be exposed.
- Country-specific data sovereignty requirements MUST be
  respected and enforced.

### V. Ethical AI & Responsible Use
- Recommendations MUST be explainable and understandable by
  non-technical users; no opaque scoring or black-box
  decision-making.
- Uncertainty and limitations MUST be clearly communicated
  alongside every advisory output.
- The system MUST empower farmers and reinforce trust rather
  than displace agency or create dependency.
- Structured logging and auditability MUST be maintained for
  all advisory outputs.

### VI. Phased Evolution & MVP Discipline
- Phase 1 (MVP) is scoped to informational insights only;
  features MUST validate human impact before scope expansion.
- Read-only access for exporters and traders in Phase 1; no
  transactional capabilities until Phase 2.
- Every new capability MUST justify its complexity against a
  simpler alternative; YAGNI principles apply.
- A 3-month pilot window applies for MVP validation against
  defined success criteria.

### VII. Regional Sensitivity & Inclusivity
- The system MUST adapt to Asia-specific agricultural
  challenges: fragmented landholdings, cooperative farming
  models, informal markets, and intermediary reliance.
- Multilingual support MUST cover South and Southeast Asian
  languages relevant to each deployment region.
- Varied government subsidy schemes, regulations, and
  compliance standards MUST be accommodated per country.
- Agro-ecological zone diversity (monsoon, delta, highland)
  MUST be reflected in climate and agronomic advisory logic.

### VIII. Azure and Microsoft First Platform Strategy
- Generative and Agentic first design.
- Consider Microsoft Foundry for model and agent hosting
- Consider Microsoft Agent Framework for agent implementation
- Consider Microsoft Fabric as unified data platform
- Consider M365, M365 copilot, copilot studio as collaboration tool and channels for delivery too.
- All technical decisions MUST prefer Azure and Microsoft eco system serice, PaaS and SaaS
  services over IaaS or self-managed alternatives unless the
  intented service is deprecated, scheduled for retirement, or
  does not meet a functional requirement.
- Solutions MUST minimize operational maintenance effort;
  managed services, serverless compute, and platform-managed
  scaling are preferred over custom-hosted equivalents.
- Azure cloud MUST be the primary hosting platform for all
  AVIS Asia workloads, data stores, and integration services.
- When multiple Azure services can fulfill a requirement, the
  option with lower operational overhead and higher platform
  abstraction MUST be selected.
- Exceptions to Azure and Microsoft services first selection MUST be documented with
  a rationale explaining why the Azure alternative was
  rejected (e.g., regional unavailability, cost
  disproportionality, missing capability).

## Development & Quality Standards

- Agent data contracts MUST be defined and versioned before
  implementation begins.
- All agents MUST include integration tests covering
  inter-agent communication and shared data schemas.
- Specifications MUST include measurable success criteria
  tied to human impact metrics (income stability, climate
  loss reduction, last-mile reach).
- Features MUST be scoped and delivered as independently
  testable user stories ordered by priority.
- Documentation for village-facing outputs MUST be reviewed
  for clarity and accessibility before delivery.
- A user story is DONE only when code is merged, deployed to
  the target environment via the CI/CD pipeline, and
  post-deployment smoke tests pass. Manual deployment or
  local-only testing does not satisfy the Definition of Done.

## Review & Compliance Process

- All feature specifications MUST pass a Constitution Check
  gate before design and implementation proceed.
- Reviews MUST verify alignment with Farmer-First inclusion,
  Human-in-the-Loop enforcement, and Data Ownership policies.
- Outputs delivered to farmers MUST undergo human review for
  accuracy, explainability, and cultural appropriateness.
- Complexity additions MUST be justified in writing with a
  rationale for why a simpler alternative was rejected.
- Success criteria from `docs/metrics/success-criteria.md`
  and `docs/metrics/human-impact.md` MUST be referenced
  during feature validation.

## Governance

This constitution is the authoritative source of project
principles and standards. It supersedes all other guidance
documents where conflicts arise.

- **Amendment procedure**: Amendments MUST be documented with
  a rationale, reviewed by at least one project stakeholder,
  and accompanied by a version bump and migration plan for
  affected artifacts.
- **Versioning policy**: The constitution follows semantic
  versioning (MAJOR.MINOR.PATCH). MAJOR for principle
  removals or redefinitions; MINOR for new principles or
  material expansions; PATCH for clarifications and wording
  fixes.
- **Compliance review**: All PRs and design reviews MUST
  verify compliance with this constitution. Non-compliance
  MUST be flagged and resolved before merge.

**Version**: 1.2.0 | **Ratified**: 2026-03-12 | **Last Amended**: 2026-03-15
