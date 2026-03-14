# Feature Specification: Hiring AMA Judge

**Feature Branch**: `013-ama-judge-agent`  
**Created**: 2026-03-14  
**Status**: Draft  
**Input**: User description: "Create me a github copilot custom agent at .github/agents as an AMA judge, grounded with AMA_rubric_asia knowledge. Her role is reviewing project outcome and provide me a comprehensive judgement on my project progress and mark for current achievements."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request a Full Project Evaluation (Priority: P1)

As a project owner, I want to invoke the AMA Judge agent within GitHub Copilot Chat so that she reviews my project's current state against the Azure Master Architect (Asia) rubric and provides a comprehensive, category-by-category score with actionable feedback.

**Why this priority**: This is the core value proposition — without the ability to get a structured evaluation against the official rubric, the agent has no purpose.

**Independent Test**: Can be fully tested by mentioning `@ama-judge` in GitHub Copilot Chat with a request like "Judge my project" and receiving a structured evaluation report covering all 7 rubric categories (Design, Development, Monitoring, AI Integration, Agentic Behavior, Additional Architecture Features, Presentation & Documentation) with scores and commentary.

**Acceptance Scenarios**:

1. **Given** the AMA Judge agent is installed in `.github/agents/`, **When** the user invokes the agent and asks for a project evaluation, **Then** the agent produces an assessment covering all 7 rubric categories with individual scores (1–5 per criterion) and a total score out of 70.
2. **Given** the user asks for a project evaluation, **When** the agent reviews the repository contents, **Then** each rubric criterion includes a score, a justification referencing specific project artifacts, and at least one actionable recommendation for improvement.
3. **Given** the agent completes an evaluation, **When** the results are presented, **Then** the output includes a final grade band (A/B/C/D-F) based on the total score using the official scoring guide.

---

### User Story 2 - Request a Category-Specific Review (Priority: P2)

As a project owner, I want to ask the AMA Judge agent to evaluate a specific rubric category (e.g., "How is my AI Integration?") so that I can focus improvement efforts on one area at a time.

**Why this priority**: Focused feedback on individual categories allows iterative improvement without requiring a full evaluation each time.

**Independent Test**: Can be tested by asking the agent about a single category such as "Evaluate my Agentic Behavior" and receiving a detailed assessment for just that category's criteria with scores and recommendations.

**Acceptance Scenarios**:

1. **Given** the user asks the agent to evaluate a specific rubric category, **When** the agent processes the request, **Then** it provides detailed scoring and feedback for only that category's criteria.
2. **Given** the user asks about a category, **When** the agent responds, **Then** the response includes the maximum possible points for that category and the user's current estimated score.

---

### User Story 3 - Receive Progress Tracking Feedback (Priority: P3)

As a project owner, I want the AMA Judge agent to highlight what I have achieved so far and what gaps remain so that I can plan my next development priorities.

**Why this priority**: Beyond scoring, understanding the gap between current state and excellence helps the user prioritize work.

**Independent Test**: Can be tested by asking the agent "What should I work on next?" and receiving a prioritized list of improvement areas based on the rubric criteria where the project scores lowest.

**Acceptance Scenarios**:

1. **Given** the user asks for progress tracking or next steps, **When** the agent reviews the project, **Then** it produces a summary of achievements (criteria met), gaps (criteria not met or partially met), and a prioritized list of recommendations ordered by point impact.

---

### Edge Cases

- What happens when the repository has no code or artifacts yet? The agent should still provide an evaluation noting that criteria cannot be assessed due to missing artifacts, scoring those as "Needs Improvement."
- What happens when the user asks about a rubric category that does not exist (e.g., "Evaluate my marketing")? The agent should clarify the valid rubric categories and offer to evaluate the closest matching one.
- What happens when the project only partially covers some rubric areas? The agent should score based on what is present and explicitly note which aspects could not be evaluated.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The agent MUST be defined as a `.agent.md` file located in the `.github/agents/` directory following GitHub Copilot custom agent conventions (YAML frontmatter with name, description, and tools).
- **FR-002**: The agent MUST be grounded with the full AMA rubric knowledge from `docs/AMA_Rubric_Asia.md`, including all 7 evaluation categories, their criteria, scoring levels (Excellent/Good/Satisfactory/Needs Improvement), and the scoring guide (total 70 points, grade bands A through D/F).
- **FR-003**: The agent MUST evaluate project artifacts by referencing repository contents (code, documentation, configuration, specs) accessible through the `codebase` tool.
- **FR-004**: The agent MUST produce structured evaluations that include: a per-criterion score (1–5 points), a justification for each score, and at least one actionable recommendation per criterion.
- **FR-005**: The agent MUST calculate and present a total score out of 70 and map it to the correct grade band (A: 64–70, B: 58–63, C: 50–57, D/F: <50).
- **FR-006**: The agent MUST support both full evaluations (all categories) and category-specific evaluations (single category on request).
- **FR-007**: The agent MUST provide a progress summary when asked, identifying achievements, gaps, and prioritized next steps based on point impact.
- **FR-008**: The agent MUST use a professional, constructive, and encouraging tone appropriate for a judge providing feedback to a learner.
- **FR-009**: The agent MUST reference the official rubric criteria descriptions when justifying scores, ensuring consistency with the published grading standards.

### Key Entities

- **Rubric Category**: One of the 7 evaluation areas (Design, Development, Monitoring, AI Integration, Agentic Behavior, Additional Architecture Features, Presentation & Documentation), each containing 1–3 criteria.
- **Criterion**: A specific evaluation dimension within a category (e.g., "System architecture, modularity, scalability" under Design), scored on a 4-level scale from Needs Improvement (1–2 pts) to Excellent (5 pts).
- **Evaluation Report**: The structured output of a full project assessment containing per-criterion scores, justifications, recommendations, total score, and grade band.
- **Grade Band**: The final classification (A/B/C/D-F) derived from the total score out of 70 points.

## Assumptions

- The AMA Judge agent operates within GitHub Copilot Chat and has access to the repository codebase through the `codebase` tool.
- The rubric content from `docs/AMA_Rubric_Asia.md` is embedded directly in the agent's instructions (YAML body) since GitHub Copilot custom agents do not support dynamic file references at runtime — the rubric must be hardcoded in the agent definition.
- The agent provides qualitative estimates of scores based on observable project artifacts; it does not replace human judges but serves as a self-assessment and preparation tool.
- The agent uses the `fetch` tool to retrieve external references if needed, but the primary evaluation is based on repository contents.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The AMA Judge agent can be invoked within GitHub Copilot Chat and produces a structured evaluation within a single conversation turn.
- **SC-002**: Full evaluations cover all 14 criteria across 7 categories with individual scores and a total out of 70.
- **SC-003**: Each criterion in an evaluation includes a score, a justification referencing specific project artifacts, and at least one actionable recommendation.
- **SC-004**: Category-specific evaluations correctly scope responses to only the requested category's criteria.
- **SC-005**: The agent correctly calculates total scores and assigns the appropriate grade band (A/B/C/D-F) per the official scoring guide.
- **SC-006**: The agent provides a prioritized improvement plan when asked for progress tracking or next steps.
