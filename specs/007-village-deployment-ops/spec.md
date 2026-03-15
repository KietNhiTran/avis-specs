# Feature Specification: Village Deployment & Operations

**Feature Branch**: `007-village-deployment-ops`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S07  
**Input**: User description: "Village onboarding workflow, deployment pipeline, offline/low-connectivity resilience, monitoring and alerting for ops team, facilitator tools, and rollback/incident response"

## Dependencies

- **Depends on**: S01 (Platform Infrastructure), S02 (Village Identity & Data Governance)
- **Depended on by**: All domain agents (S08–S12) rely on villages being deployed and operational

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Operations Team Onboards a New Village (Priority: P1)

An operations team member onboards a new village into the AVIS platform. They follow a guided workflow: register the village identity (via S02), configure which agents are active, set up delivery channels, assign a facilitator, and run a readiness check. Once complete, the village begins receiving advisories.

**Why this priority**: Without onboarding, no village can receive AVIS services. This is the entry point for every deployment.

**Independent Test**: Follow the onboarding workflow for a test village. Complete all steps. Verify the village is registered, agents are active, delivery channels are configured, and a test advisory flows through end-to-end.

**Acceptance Scenarios**:

1. **Given** an operations team member starts village onboarding, **When** they follow the guided workflow, **Then** each step (register village, configure agents, set channels, assign facilitator) is tracked as complete/incomplete.
2. **Given** all onboarding steps are complete, **When** the readiness check runs, **Then** it verifies: village identity exists, at least one agent is active, at least one delivery channel is configured, and a facilitator is assigned.
3. **Given** a readiness check passes, **When** onboarding is finalized, **Then** the village status changes to "active" and it begins receiving advisories.
4. **Given** a readiness check fails (e.g., no delivery channel configured), **When** reviewed, **Then** it reports the specific missing prerequisites clearly.

---

### User Story 2 — Facilitator Checks Village System Status (Priority: P1)

A village facilitator checks whether the AVIS system is healthy for their village. They see which agents are active, when the last advisory was delivered, whether data sources are current, and any alerts. This is a simple status view — not a technical dashboard.

**Why this priority**: Facilitators are the bridge between the platform and farmers. They need to know if the system is working without technical knowledge.

**Independent Test**: Set up a test village with active agents. View the facilitator status page. Verify it shows agent status, last advisory time, and data freshness in plain language.

**Acceptance Scenarios**:

1. **Given** a facilitator accesses their village status view, **When** the page loads, **Then** they see: system health (healthy/needs attention/offline), last advisory date and topic, and active agent count.
2. **Given** all agents are active and data is fresh, **When** the facilitator views status, **Then** the health indicator shows "healthy" with a green indicator.
3. **Given** a data source is stale or an agent is in error state, **When** the facilitator views status, **Then** the health indicator shows "needs attention" with a plain-language description of the issue.
4. **Given** the facilitator's village has not received an advisory in more than 48 hours, **When** they view status, **Then** a prominent notice explains that advisories are delayed.

---

### User Story 3 — Platform Updates Are Deployed Without Disrupting Villages (Priority: P2)

The operations team deploys a platform update (new agent version, configuration change, infrastructure update) without interrupting active villages. Updates are rolled out incrementally and can be rolled back if issues are detected.

**Why this priority**: Continuous updates are necessary for improvement, but disruption risks farmer trust. Controlled deployment is essential.

**Independent Test**: Deploy a test update to one village. Verify other villages are unaffected. Trigger a rollback. Verify the village returns to the previous version.

**Acceptance Scenarios**:

1. **Given** a platform update is ready, **When** the operations team initiates deployment, **Then** it is applied to a subset of villages first (canary deployment).
2. **Given** a canary deployment, **When** the update runs successfully for a configurable observation period, **Then** the operations team can promote it to all villages.
3. **Given** a canary deployment, **When** issues are detected (errors, alerts, degraded metrics), **Then** the operations team can roll back the affected villages to the previous version.
4. **Given** a rollback is initiated, **When** it completes, **Then** the affected villages return to full functionality on the previous version within 15 minutes.

---

### User Story 4 — System Operates During Low Connectivity (Priority: P2)

Villages in remote areas experience intermittent or low-bandwidth connectivity. The platform caches recent advisories locally so that facilitators can access the last known advisories even when offline. When connectivity is restored, the system syncs pending deliveries and new data.

**Why this priority**: Many target villages have unreliable internet. Without offline resilience, the system is useless in the most vulnerable communities.

**Independent Test**: Deliver advisories to a test village. Simulate connectivity loss. Verify the facilitator can still access the last cached advisories. Restore connectivity. Verify new advisories sync.

**Acceptance Scenarios**:

1. **Given** advisories have been delivered to a village, **When** connectivity to the platform is lost, **Then** the most recent advisories remain accessible through the facilitator's local interface.
2. **Given** the village is offline, **When** new advisories are generated by the platform, **Then** they are queued and delivered when connectivity is restored.
3. **Given** connectivity is restored after an outage, **When** sync runs, **Then** queued advisories are delivered in order and the facilitator's status view updates.
4. **Given** a prolonged offline period (more than 24 hours), **When** the facilitator views cached advisories, **Then** a visible indicator shows the data age and warns that information may be outdated.

---

### User Story 5 — Operations Team Monitors All Villages Centrally (Priority: P3)

The operations team views a central dashboard showing the status of all deployed villages: health, active agents, delivery success rates, connectivity, and alerts. They can filter by region, status, or alert severity to focus on villages that need attention.

**Why this priority**: As deployment scales beyond a few villages, centralized monitoring is essential for operational efficiency.

**Independent Test**: Deploy 3 test villages with different statuses (healthy, degraded, offline). View the central dashboard. Verify all 3 appear with correct statuses and filtering works.

**Acceptance Scenarios**:

1. **Given** multiple deployed villages, **When** the operations team views the central dashboard, **Then** each village is listed with: name, region, health status, active agent count, last advisory time, and alert count.
2. **Given** the dashboard, **When** the team filters by region or health status, **Then** only matching villages are shown.
3. **Given** a village with an active alert, **When** the team selects it, **Then** they see alert details, recommended actions, and links to relevant logs.
4. **Given** a village goes offline, **When** the dashboard updates, **Then** the village status changes to "offline" within 10 minutes.

---

### Edge Cases

- ~~What happens during onboarding if the village identity creation (S02) succeeds but the agent activation fails — is the village left in a partial state?~~ → Resolved: Village is marked "onboarding-incomplete" (non-operational); operator resumes from the failed step.
- How does the system handle a village that has been onboarded but has no farmers registered yet?
- What happens when a rollback is initiated while a village is mid-workflow (advisory in HITL review)?
- How does the system handle updates to critical agents (e.g., Climate Risk) during an active weather event?

## Requirements *(mandatory)*

### Functional Requirements

**Village Onboarding**
- **FR-001**: The system MUST provide a guided onboarding workflow that tracks completion of steps: village registration, agent activation, delivery channel configuration, and facilitator assignment.
- **FR-002**: The system MUST run a readiness check before finalizing onboarding, verifying all prerequisites are met.
- **FR-003**: Partially completed onboarding MUST be resumable — progress is saved between sessions.
- **FR-003a**: When an onboarding step fails (e.g., agent activation fails after village registration succeeds), the village MUST be marked as "onboarding-incomplete" and remain non-operational (no advisories flow). The operator MUST be able to resume onboarding from the specific failed step without repeating completed steps.
- **FR-004**: Onboarding completion MUST be logged with the onboarding operator, village, timestamp, and configuration summary.

**Facilitator Tools**
- **FR-005**: The system MUST provide a simple, non-technical status view for village facilitators showing: system health, last advisory, data freshness, and alerts.
- **FR-006**: The facilitator status view MUST use plain language and visual indicators (green/yellow/red) — no technical jargon or error codes.
- **FR-007**: The facilitator MUST receive a prominent notice when advisories are delayed beyond a configurable threshold (default: 48 hours).

**Deployment Pipeline**
- **FR-008**: Platform updates MUST support incremental rollout (canary deployment to a subset of villages before full promotion).
- **FR-009**: The operations team MUST be able to roll back a deployment for specific villages within 15 minutes.
- **FR-010**: Updates to in-progress villages MUST NOT interrupt active workflows — running workflows complete under their original version.
- **FR-011**: All deployments and rollbacks MUST be logged with operator, affected villages, version, and timestamp.

**Offline Resilience**
- **FR-012**: The system MUST cache the most recent advisories locally for facilitator access during connectivity loss.
- **FR-013**: Advisories generated during an offline period MUST be queued and delivered in order when connectivity is restored.
- **FR-014**: Cached advisories MUST display a visible age indicator when older than 12 hours.

**Central Monitoring**
- **FR-015**: The system MUST provide a central operations dashboard showing all deployed villages with health, agents, delivery rates, and alerts.
- **FR-016**: The central dashboard MUST support filtering by region, health status, and alert severity.
- **FR-017**: Village status changes (offline, degraded) MUST be reflected on the central dashboard within 10 minutes.

### Key Entities

- **Village Deployment**: A record of a village's onboarding and operational state. Includes onboarding status, active agents, configured channels, assigned facilitator, and deployment version.
- **Onboarding Workflow**: A tracked sequence of setup steps for a new village. Tracks step completion, readiness check results, and operator.
- **Facilitator Status View**: A simplified village health display for non-technical users. Shows health indicator, last advisory, data freshness, and alerts.
- **Deployment Record**: A log entry for each platform update applied to villages. Includes version, affected villages, operator, timestamp, and rollback status.
- **Advisory Cache**: Locally stored recent advisories for offline access. Includes advisory content, delivery time, and age indicator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new village can be onboarded and receiving its first advisory within 2 hours using the guided workflow.
- **SC-002**: Facilitators can determine village system health within 30 seconds of accessing the status view.
- **SC-003**: Platform updates can be rolled back within 15 minutes for any affected village.
- **SC-004**: Cached advisories remain accessible to facilitators during connectivity outages of up to 72 hours.
- **SC-005**: Queued advisories are delivered within 30 minutes of connectivity restoration.
- **SC-006**: The central dashboard supports monitoring at least 100 villages without UI performance degradation.
- **SC-007**: Zero advisory loss due to deployment updates — in-progress workflows complete under their original version.

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Facilitators access the status view through a web interface on a shared device; a native app is Phase 2.
- Offline advisory caching stores the last 50 advisories per village by default; storage limits are configurable.
- Canary deployments target 10% of villages by default; the percentage is configurable.
- The deployment pipeline assumes container-based agent packaging (per S01 planning decisions) hosted on Azure per Constitution Principle VIII (Azure-First Platform Strategy). Specific Azure services for deployment pipeline, container hosting, and offline caching will be selected during planning, preferring managed PaaS over self-managed alternatives.
- Central monitoring dashboard is used by a small operations team (5–10 users); scaling for large ops teams is Phase 2.

## Clarifications

### Session 2026-03-13

- Q: How should the system handle a partial onboarding failure? → A: Village is marked "onboarding-incomplete" and remains non-operational; operator resumes from the specific failed step.

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
