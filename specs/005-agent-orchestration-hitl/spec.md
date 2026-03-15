# Feature Specification: Agent Orchestration & HITL

**Feature Branch**: `005-agent-orchestration-hitl`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S05  
**Input**: User description: "Agent workflow coordination, sequencing, human review checkpoints, and role-based output access enforcement"

## Dependencies

- **Depends on**: S01 (Platform Infrastructure), S03 (Data Ingestion), S04 (Data Quality)
- **Depended on by**: S06 (Last-Mile Delivery), S08 (Climate Risk), S09 (Agronomic Advisory), S10 (Market Intelligence)

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Orchestrator Coordinates an End-to-End Advisory Workflow (Priority: P1)

When new data arrives (e.g., a weather forecast update), the orchestration layer triggers the appropriate workflow: Data Aggregation → Quality Assessment → Domain Agent (e.g., Climate Risk) → Human Review → Delivery. The orchestrator manages the sequencing, ensures each step completes before the next begins, and handles failures at any step.

**Why this priority**: Without orchestration, agents are isolated — data flows in but no coordinated advisory reaches farmers.

**Independent Test**: Configure a workflow with three test agents in sequence. Publish a trigger message. Verify each agent runs in order and the final output reaches the delivery stage.

**Acceptance Scenarios**:

1. **Given** a defined workflow (sequence of agent steps), **When** a trigger event occurs (e.g., new data published), **Then** the orchestrator invokes each agent in the defined order.
2. **Given** a running workflow, **When** one agent completes its step, **Then** the orchestrator passes the output to the next agent in the sequence.
3. **Given** a running workflow, **When** an agent step fails, **Then** the orchestrator halts the workflow, logs the failure with context, and raises an alert.
4. **Given** a workflow definition, **When** the orchestrator is queried for active workflows, **Then** it returns the current status of each (pending, running, completed, failed) with timestamps.

---

### User Story 2 — Human Reviewer Validates Advisory Before Delivery (Priority: P1)

Before any advisory reaches farmers, a designated human reviewer (facilitator, agricultural officer) reviews the output. The orchestrator pauses the workflow at a designated review checkpoint, presents the advisory to the reviewer, and proceeds only upon approval. Rejected advisories are returned to the originating agent with the reviewer's feedback.

**Why this priority**: Human-in-the-loop is a NON-NEGOTIABLE constitutional principle (Principle III). No advisory bypasses human review in Phase 1.

**Independent Test**: Configure a workflow with a HITL checkpoint. Run it to the checkpoint. Verify the workflow pauses, presents the advisory, and only continues after explicit approval.

**Acceptance Scenarios**:

1. **Given** a workflow reaches a HITL checkpoint, **When** the orchestrator encounters the checkpoint, **Then** the workflow pauses and the advisory output is queued for human review.
2. **Given** a queued advisory, **When** the reviewer views the review queue, **Then** they see the advisory content, its source data quality flags, the originating agent, and the target audience (village/region).
3. **Given** a queued advisory, **When** the reviewer approves it, **Then** the workflow resumes and the advisory proceeds to delivery.
4. **Given** a queued advisory, **When** the reviewer rejects it with feedback, **Then** the workflow is halted, the rejection and feedback are logged, and the originating agent is notified.
5. **Given** a queued advisory that has not been reviewed within a configurable time window (default: 4 hours), **When** the timeout is reached, **Then** the system escalates to a secondary reviewer and raises an alert.

---

### User Story 3 — Workflows Are Defined and Modified Without Code Changes (Priority: P2)

A platform administrator defines or modifies workflows — specifying which agents participate, their sequence, where HITL checkpoints are placed, and what triggers the workflow. Changes take effect without redeploying the platform or agents.

**Why this priority**: Workflow flexibility enables the system to adapt to different village needs and evolving processes without engineering changes.

**Independent Test**: Define a new workflow through configuration. Trigger it. Verify it runs as defined. Modify the workflow (add a step). Trigger again — verify the updated workflow runs correctly.

**Acceptance Scenarios**:

1. **Given** a platform administrator, **When** they define a workflow specifying agent sequence, HITL checkpoints, and trigger conditions, **Then** the workflow is saved and available for execution.
2. **Given** an existing workflow, **When** the administrator modifies it (adds/removes steps, moves HITL checkpoints), **Then** the changes apply to new workflow executions without affecting in-progress ones.
3. **Given** a workflow definition, **When** it references an agent that is not registered in the platform, **Then** the system rejects the definition with a clear validation error.
4. **Given** a workflow modification, **When** it is saved, **Then** an audit log records the change, the actor, and the previous definition.

---

### User Story 4 — Role-Based Output Filtering Is Applied Before Delivery (Priority: P2)

Before an advisory or data output is delivered, the orchestrator applies role-based filtering to ensure each recipient sees only what they are authorized to see. Farmer outputs include village-level guidance. Government outputs include regional aggregates only. Exporter outputs include market-level signals only. Individual farmer data is never included in external outputs.

**Why this priority**: Enforces Constitution Principle IV (data ownership) at the orchestration layer — the last checkpoint before information reaches users.

**Independent Test**: Generate an advisory containing both farmer-level and regional-level data. Route it through the orchestrator for a government stakeholder role. Verify the output contains only regional aggregates.

**Acceptance Scenarios**:

1. **Given** an advisory output, **When** the orchestrator prepares it for delivery to a farmer, **Then** the output includes village-level and farmer-relevant guidance only.
2. **Given** an advisory output, **When** the orchestrator prepares it for a government stakeholder, **Then** individual farmer data and village-specific details are removed; only regional aggregates are included.
3. **Given** market intelligence output, **When** the orchestrator prepares it for an exporter/trader, **Then** only market-level price and supply signals are included — no farmer, village, or cooperative identifiers.
4. **Given** any output destined for an external role, **When** it is filtered, **Then** a log entry records what was filtered and for which role.

---

### Edge Cases

- ~~What happens when a HITL reviewer is unavailable for an extended period and no secondary reviewer is configured?~~ → Resolved: Advisory is held indefinitely; alert escalated to ops team. No advisory ever bypasses human review.
- How does the system handle a workflow where two steps could logically run in parallel — does Phase 1 support parallel steps?
- ~~What happens when a workflow is triggered while a previous instance for the same village/data type is still running?~~ → Resolved: New trigger is queued and processed after the current workflow completes.
- How does the system behave when the orchestrator itself restarts mid-workflow?

## Requirements *(mandatory)*

### Functional Requirements

**Workflow Orchestration**
- **FR-001**: The orchestrator MUST support defining workflows as ordered sequences of agent steps with configurable trigger conditions.
- **FR-001a**: The orchestrator MUST use the `HandoffBuilder` pattern from Microsoft Agent Framework as the canonical orchestration mechanism. HandoffBuilder provides agent handoff workflows, termination conditions, streaming support, and human-in-the-loop via `HandoffAgentUserRequest`.
- **FR-002**: The orchestrator MUST invoke each agent step in sequence, passing the output of one step as input to the next.
- **FR-003**: The orchestrator MUST track workflow execution state: pending, running, waiting-for-review, completed, failed.
- **FR-004**: When an agent step fails, the orchestrator MUST halt the workflow, log the failure context, and raise an alert.
- **FR-005**: The orchestrator MUST support concurrent execution of multiple independent workflows (e.g., different villages, different data types).
- **FR-005a**: When a workflow is triggered while a previous instance for the same village and data type is still running, the new trigger MUST be queued and processed after the current workflow completes. Concurrent duplicate workflows for the same village/data type MUST NOT run in parallel.
- **FR-006**: In-progress workflows MUST be recoverable after an orchestrator restart — state must not be lost.

**Human-in-the-Loop**
- **FR-007**: Workflows MUST support designating HITL checkpoints at any step in the sequence.
- **FR-008**: When a workflow reaches a HITL checkpoint, it MUST pause and queue the output for human review.
- **FR-009**: The review queue MUST present: advisory content, source data quality flags, originating agent, target audience, and workflow context.
- **FR-010**: Reviewers MUST be able to approve (resume workflow) or reject (halt workflow with feedback).
- **FR-011**: Unapproved advisories that exceed a configurable timeout MUST be escalated to a secondary reviewer with an alert.
- **FR-011a**: When no secondary reviewer is configured or available, the advisory MUST remain queued indefinitely (never auto-approved or auto-rejected). The system MUST escalate an alert to the operations team for manual resolution. No advisory bypasses human review.
- **FR-012**: All review decisions (approve/reject, reviewer identity, timestamp, feedback) MUST be logged.

**Workflow Configuration**
- **FR-013**: Workflows MUST be definable and modifiable through configuration without code changes or platform redeployment.
- **FR-014**: Workflow definitions MUST be validated at save time — referencing non-existent agents or invalid sequences MUST be rejected.
- **FR-015**: Workflow modifications MUST only affect new executions; in-progress workflows continue under their original definition.
- **FR-016**: All workflow definition changes MUST be recorded in an audit log.

**Role-Based Output Filtering**
- **FR-017**: The orchestrator MUST apply role-based output filtering before passing advisories to the delivery layer.
- **FR-018**: Filtering rules MUST be derived from the access roles defined in S02 (Village Identity & Data Governance).
- **FR-019**: Individual farmer data MUST be stripped from all outputs destined for government, exporter, or trader roles.
- **FR-020**: Filtering decisions MUST be logged for auditability.

### Key Entities

- **Workflow Definition**: A configured sequence of agent steps, trigger conditions, and HITL checkpoint placements. Has a unique ID, version, and status (active, draft, archived).
- **Workflow Execution**: A running instance of a workflow definition tied to a specific trigger event. Tracks current step, state, start time, and associated village/region.
- **HITL Review Item**: An advisory output queued for human review. Includes content, quality flags, originating agent, target audience, and timeout.
- **Review Decision**: A logged approval or rejection by a reviewer. Includes reviewer identity, decision, timestamp, and optional feedback.
- **Output Filter Rule**: A role-to-scope mapping defining what data elements are permitted for each access role.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of advisories reaching farmers pass through at least one HITL review checkpoint.
- **SC-002**: Workflow execution from trigger to delivery completes within 30 minutes for standard advisory workflows (excluding review wait time).
- **SC-003**: The average review queue response time is under 4 hours; escalation triggers for 100% of items exceeding the timeout.
- **SC-004**: Zero instances of individual farmer data appearing in outputs for government, exporter, or trader roles.
- **SC-005**: Workflow definitions can be created or modified and active within 15 minutes through configuration.
- **SC-006**: In-progress workflows survive orchestrator restarts — zero workflow state loss.
- **SC-007**: All review decisions are logged with 100% completeness (reviewer, decision, timestamp).

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Phase 1 workflows are sequential (no parallel agent steps); parallel execution is a Phase 2 enhancement.
- HITL reviewers access the review queue through a simple interface (dashboard or notification); the full reviewer UI design is deferred to the planning phase.
- Role-based filtering rules re-use the access role definitions from S02 — no separate role system is created.
- Workflow definitions are expected to be relatively simple in Phase 1 (3–5 steps); complex branching/conditional workflows are Phase 2.
- The orchestrator relies on S01's messaging layer for inter-agent communication — it does not implement its own transport.
- The orchestrator uses Microsoft Agent Framework's `HandoffBuilder` for agent-to-agent handoff workflows, including termination conditions, streaming, and human-in-the-loop via `HandoffAgentUserRequest`. This eliminates the need for a custom orchestration engine.

## Clarifications

### Session 2026-03-13

- Q: How should the orchestrator handle a new workflow trigger when a previous instance for the same village/data type is still running? → A: Queue the new trigger; process after the current workflow completes. No concurrent duplicates.
- Q: What happens when no HITL reviewer is available and the review timeout expires? → A: Advisory is held indefinitely; alert escalated to ops team. No advisory ever bypasses human review (Constitution Principle III).

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
