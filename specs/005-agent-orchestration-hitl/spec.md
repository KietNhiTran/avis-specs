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

### User Story 2 — Human Reviewer Validates Critical Advisories Before Delivery (Priority: P1)

Before a **critical** advisory reaches farmers, a designated human reviewer (facilitator, agricultural officer) reviews the output. The orchestrator classifies each advisory by criticality — critical advisories (e.g., flood warnings, pest outbreak alerts, significant recommendation changes) require mandatory HITL review, while routine advisories (e.g., daily weather summaries, standard market price updates, recurring crop care reminders) proceed automatically when quality thresholds are met. Rejected critical advisories are returned to the originating agent with the reviewer's feedback. Routine advisories are logged for post-delivery audit sampling.

**Why this priority**: Human-in-the-loop remains a core constitutional principle (Principle III), applied proportionally — critical advisories that can significantly impact livelihoods receive mandatory human review, while routine advisories maintain human oversight through quality thresholds, audit sampling, and the ability for reviewers to flag issues retroactively. This tiered approach ensures review capacity is focused where it matters most.

**Independent Test**: Configure a workflow with a HITL checkpoint. Submit a critical advisory — verify the workflow pauses and requires explicit approval. Submit a routine advisory meeting quality thresholds — verify it proceeds automatically with an audit log entry. Submit a routine advisory failing quality thresholds — verify it is escalated to HITL review.

**Acceptance Scenarios**:

1. **Given** a workflow produces an advisory, **When** the orchestrator evaluates it, **Then** it classifies the advisory as critical or routine based on configurable criticality rules.
2. **Given** a critical advisory reaches a HITL checkpoint, **When** the orchestrator encounters the checkpoint, **Then** the workflow pauses and the advisory output is queued for mandatory human review.
3. **Given** a routine advisory reaches a HITL checkpoint, **When** the advisory meets all quality thresholds, **Then** the workflow proceeds automatically and the advisory is logged for post-delivery audit sampling.
4. **Given** a routine advisory reaches a HITL checkpoint, **When** the advisory fails any quality threshold, **Then** it is escalated to mandatory HITL review as if it were a critical advisory.
5. **Given** a queued advisory, **When** the reviewer views the review queue, **Then** they see the advisory content, its criticality classification, source data quality flags, the originating agent, and the target audience (village/region).
6. **Given** a queued advisory, **When** the reviewer approves it, **Then** the workflow resumes and the advisory proceeds to delivery.
7. **Given** a queued advisory, **When** the reviewer rejects it with feedback, **Then** the workflow is halted, the rejection and feedback are logged, and the originating agent is notified.
8. **Given** a queued advisory that has not been reviewed within a configurable time window (default: 4 hours), **When** the timeout is reached, **Then** the system escalates to a secondary reviewer and raises an alert.

---

### User Story 3 — Workflow Parameters Are Configured Without Code Changes (Priority: P2)

A platform administrator configures workflow parameters — specifying trigger conditions, HITL checkpoint placement, advisory criticality rules, quality thresholds, and timeout values — without modifying the workflow code. Workflow structures (agent sequences, step types) are defined programmatically using the platform's agent framework built-in capabilities. Parameter changes take effect without redeploying the platform or agents.

**Why this priority**: Operational flexibility enables the system to adapt to different village needs and evolving processes without engineering changes, while the agent framework's native patterns ensure reliable orchestration.

**Independent Test**: Modify a workflow parameter (e.g., change the criticality threshold or add a HITL checkpoint) through configuration. Trigger the workflow — verify it runs with the updated parameters. Verify in-progress workflows are not affected.

**Acceptance Scenarios**:

1. **Given** a platform administrator, **When** they configure workflow parameters (HITL checkpoint placement, criticality rules, trigger conditions, quality thresholds), **Then** the parameters are saved and applied to new workflow executions.
2. **Given** an existing workflow, **When** the administrator modifies parameters (adjusts criticality rules, moves HITL checkpoints, changes thresholds), **Then** the changes apply to new workflow executions without affecting in-progress ones.
3. **Given** a workflow definition, **When** it references an agent that is not registered in the platform, **Then** the system rejects the definition with a clear validation error.
4. **Given** a workflow parameter modification, **When** it is saved, **Then** an audit log records the change, the actor, and the previous configuration.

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

- ~~What happens when a HITL reviewer is unavailable for an extended period and no secondary reviewer is configured?~~ → Resolved: Advisory is held indefinitely; alert escalated to ops team. No critical advisory bypasses human review.
- How does the system handle a workflow where two steps could logically run in parallel — does Phase 1 support parallel steps?
- ~~What happens when a workflow is triggered while a previous instance for the same village/data type is still running?~~ → Resolved: New trigger is queued and processed after the current workflow completes.
- How does the system behave when the orchestrator itself restarts mid-workflow?
- What happens when a critical advisory is misclassified as routine (or vice versa)? → Reviewers can retroactively flag routine advisories during audit sampling and reclassify them, triggering a review of the criticality rules. Quality threshold failures also act as a safety net — a critical advisory with unusual content will likely fail quality checks and be escalated to HITL review automatically.

## Requirements *(mandatory)*

### Functional Requirements

**Workflow Orchestration**
- **FR-001**: The orchestrator MUST support defining workflows as ordered sequences of agent steps with configurable trigger conditions.
- **FR-001a**: The orchestrator MUST leverage the platform's agent framework built-in capabilities for agent handoff workflows, including sequencing, termination conditions, streaming, and human-in-the-loop checkpoints. Workflows MUST be defined programmatically using the framework's native patterns rather than a custom orchestration engine.
- **FR-002**: The orchestrator MUST invoke each agent step in sequence, passing the output of one step as input to the next.
- **FR-003**: The orchestrator MUST track workflow execution state: pending, running, waiting-for-review, completed, failed.
- **FR-004**: When an agent step fails, the orchestrator MUST halt the workflow, log the failure context, and raise an alert.
- **FR-005**: The orchestrator MUST support concurrent execution of multiple independent workflows (e.g., different villages, different data types).
- **FR-005a**: When a workflow is triggered while a previous instance for the same village and data type is still running, the new trigger MUST be queued and processed after the current workflow completes. Concurrent duplicate workflows for the same village/data type MUST NOT run in parallel.
- **FR-006**: In-progress workflows MUST be recoverable after an orchestrator restart — state must not be lost.

**Human-in-the-Loop**
- **FR-007**: Workflows MUST support designating HITL checkpoints at any step in the sequence.
- **FR-007a**: The orchestrator MUST classify each advisory at a HITL checkpoint as either **critical** or **routine** based on configurable criticality rules. Criticality rules MUST consider advisory type (e.g., disaster alerts, pest outbreaks vs. daily updates), data anomaly flags, and confidence scores.
- **FR-008**: When a **critical** advisory reaches a HITL checkpoint, the workflow MUST pause and queue the output for mandatory human review. Critical advisories MUST NOT proceed without explicit human approval.
- **FR-008a**: When a **routine** advisory reaches a HITL checkpoint and meets all configured quality thresholds, it MAY proceed automatically without human review. The advisory MUST be logged for post-delivery audit sampling.
- **FR-008b**: When a **routine** advisory reaches a HITL checkpoint but fails any quality threshold, it MUST be escalated to mandatory HITL review (treated as critical).
- **FR-009**: The review queue MUST present: advisory content, criticality classification, source data quality flags, originating agent, target audience, and workflow context.
- **FR-010**: Reviewers MUST be able to approve (resume workflow) or reject (halt workflow with feedback).
- **FR-010a**: Reviewers MUST be able to retroactively flag auto-approved routine advisories during audit sampling for reclassification and review of criticality rules.
- **FR-011**: Unapproved critical advisories that exceed a configurable timeout MUST be escalated to a secondary reviewer with an alert.
- **FR-011a**: When no secondary reviewer is configured or available, the critical advisory MUST remain queued indefinitely (never auto-approved or auto-rejected). The system MUST escalate an alert to the operations team for manual resolution. No critical advisory bypasses human review.
- **FR-012**: All review decisions (approve/reject/auto-approve, reviewer identity or system attribution, timestamp, feedback) MUST be logged.
- **FR-012a**: The system MUST maintain audit sampling records for auto-approved routine advisories, including a configurable sampling rate (default: 10% of routine advisories are flagged for post-delivery human review).

**Workflow Configuration**
- **FR-013**: Workflow structures (agent sequences, step types) MUST be defined programmatically using the platform's agent framework built-in workflow capabilities. Workflow parameters (trigger conditions, HITL checkpoint placement, criticality rules, timeout values, quality thresholds) MUST be configurable without code changes or platform redeployment.
- **FR-014**: Workflow definitions MUST be validated at save time — referencing non-existent agents or invalid sequences MUST be rejected.
- **FR-015**: Workflow modifications MUST only affect new executions; in-progress workflows continue under their original definition.
- **FR-016**: All workflow definition and parameter changes MUST be recorded in an audit log.

**Role-Based Output Filtering**
- **FR-017**: The orchestrator MUST apply role-based output filtering before passing advisories to the delivery layer.
- **FR-018**: Filtering rules MUST be derived from the access roles defined in S02 (Village Identity & Data Governance).
- **FR-019**: Individual farmer data MUST be stripped from all outputs destined for government, exporter, or trader roles.
- **FR-020**: Filtering decisions MUST be logged for auditability.

### Key Entities

- **Workflow Definition**: A configured sequence of agent steps, trigger conditions, and HITL checkpoint placements. Has a unique ID, version, and status (active, draft, archived).
- **Workflow Execution**: A running instance of a workflow definition tied to a specific trigger event. Tracks current step, state, start time, and associated village/region.
- **Advisory Criticality Rule**: A configurable rule set that determines whether an advisory is classified as critical (mandatory HITL review) or routine (auto-approve eligible). Rules consider advisory type, data anomaly flags, confidence scores, and source agent.
- **HITL Review Item**: An advisory output queued for human review. Includes content, criticality classification, quality flags, originating agent, target audience, and timeout.
- **Review Decision**: A logged approval, rejection, or auto-approval by a reviewer or system. Includes reviewer identity (or system attribution for auto-approvals), decision, timestamp, and optional feedback.
- **Output Filter Rule**: A role-to-scope mapping defining what data elements are permitted for each access role.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of **critical** advisories reaching farmers pass through mandatory HITL review. Zero critical advisories are auto-approved.
- **SC-001a**: 100% of **routine** advisories are logged for audit trail. At least 10% of routine advisories are sampled for post-delivery human review (configurable).
- **SC-002**: Workflow execution from trigger to delivery completes within 30 minutes for standard advisory workflows (excluding review wait time).
- **SC-003**: The average review queue response time is under 4 hours; escalation triggers for 100% of critical items exceeding the timeout.
- **SC-004**: Zero instances of individual farmer data appearing in outputs for government, exporter, or trader roles.
- **SC-005**: Workflow parameters (trigger conditions, HITL placement, criticality rules, quality thresholds) can be modified and active within 15 minutes through configuration.
- **SC-006**: In-progress workflows survive orchestrator restarts — zero workflow state loss.
- **SC-007**: All review decisions (including auto-approvals) are logged with 100% completeness (reviewer/system, decision, timestamp).

## Assumptions

- Phase 1 workflows are sequential (no parallel agent steps); parallel execution is a Phase 2 enhancement.
- HITL reviewers access the review queue through a simple interface (dashboard or notification); the full reviewer UI design is deferred to the planning phase.
- Role-based filtering rules re-use the access role definitions from S02 — no separate role system is created.
- Workflow definitions are expected to be relatively simple in Phase 1 (3–5 steps); complex branching/conditional workflows are Phase 2.
- The orchestrator relies on S01's messaging layer for inter-agent communication — it does not implement its own transport.
- The orchestrator is built using the platform's agent framework (Microsoft Agent Framework) built-in workflow capabilities. The framework natively supports: sequential agent pipelines, decentralized agent handoff workflows with termination conditions and streaming, durable workflow checkpointing for state recovery across restarts, and granular human-in-the-loop control (enabling HITL for specific agents within an orchestration). Workflow structures are defined programmatically using these native patterns rather than through a custom orchestration engine. Workflow parameters (trigger conditions, HITL placement, criticality rules, quality thresholds) remain configurable without code changes. The framework also supports declarative (YAML-based) workflow definitions as an alternative for simpler workflows.
- Advisory criticality classification uses a tiered approach: **critical** advisories (disaster alerts, pest outbreaks, significant recommendation changes, novel advisory types) require mandatory HITL review; **routine** advisories (daily weather summaries, standard market price updates, recurring crop care reminders) are auto-approved when quality thresholds are met. This maintains the spirit of Constitution Principle III (human oversight) while focusing review capacity on high-impact decisions. Routine advisories remain subject to post-delivery audit sampling and retroactive flagging.
- Initial criticality rules are conservative — when in doubt, advisories default to critical. Rules are refined over time based on reviewer feedback and audit sampling results.

## Clarifications

### Session 2026-03-13

- Q: How should the orchestrator handle a new workflow trigger when a previous instance for the same village/data type is still running? → A: Queue the new trigger; process after the current workflow completes. No concurrent duplicates.
- Q: What happens when no HITL reviewer is available and the review timeout expires? → A: Advisory is held indefinitely; alert escalated to ops team. No advisory ever bypasses human review (Constitution Principle III).

### Session 2026-03-14

- Q: Should every single advisory require HITL review before delivery? → A: No. Only **critical** advisories (disaster alerts, pest outbreaks, significant recommendation changes) require mandatory HITL review. **Routine** advisories (daily weather summaries, standard market prices, recurring reminders) may be auto-approved when quality thresholds are met, with post-delivery audit sampling. This maintains Constitution Principle III (human oversight) proportionally while preventing review bottlenecks at scale. When in doubt, advisories default to critical. Criticality rules are configurable and refined over time based on reviewer feedback.
- Q: Should the orchestration layer use Microsoft Agent Framework's built-in capabilities programmatically? → A: Yes. The orchestration layer should leverage the platform's agent framework (Microsoft Agent Framework) built-in workflow capabilities — including agent handoff patterns, termination conditions, and HITL checkpoints — defined programmatically using native patterns rather than building a custom orchestration engine. Workflow parameters (trigger conditions, HITL placement, criticality rules, quality thresholds) remain configurable without code changes or redeployment.
