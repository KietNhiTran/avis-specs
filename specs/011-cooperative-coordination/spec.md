# Feature Specification: Cooperative Coordination

**Feature Branch**: `011-cooperative-coordination`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S11  
**Input**: User description: "Village-level supply aggregation, coordinated sales and input purchase planning, and negotiation preparation guidance for cooperatives and farmer groups"

## Dependencies

- **Depends on**: S10 (Market Intelligence), S05 (Agent Orchestration & HITL), S06 (Last-Mile Delivery)
- **Depended on by**: None (leaf spec)

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Cooperative Leader Views Aggregated Village Supply (Priority: P1)

A cooperative leader accesses a consolidated view showing the estimated supply volume of each crop across all villages in their cooperative, broken down by village. This view helps them understand the collective selling capacity and plan coordinated market engagement. The supply data is derived from village-level crop registrations and harvest estimates — no individual farmer data is exposed.

**Why this priority**: Cooperatives cannot coordinate sales without knowing what their collective supply looks like. This is the foundational capability enabling all other coordination features.

**Independent Test**: Register crop data for 3 villages in a cooperative. Verify the aggregated supply view shows total and per-village supply by crop type.

**Acceptance Scenarios**:

1. **Given** multiple villages in a cooperative with registered crop and harvest estimate data, **When** a cooperative leader accesses the supply view, **Then** it shows aggregated supply by crop with per-village breakdown.
2. **Given** the aggregated supply view, **When** data is displayed, **Then** individual farmer-level data is NOT shown — only village-level totals.
3. **Given** a village has not yet submitted harvest estimates, **When** the supply view is shown, **Then** that village is listed with a "pending" indicator rather than excluded.
4. **Given** supply data has been updated, **When** the cooperative leader refreshes the view, **Then** the latest data is reflected within 24 hours of village-level updates.

---

### User Story 2 — Cooperative Leader Receives Coordinated Selling Signal (Priority: P1)

Based on market intelligence from S10 (price trends, selling windows, demand signals) and the cooperative's aggregated supply, the agent generates a coordinated selling signal recommending when the cooperative should collectively engage the market. The signal includes the recommended timeframe, aggregated supply volume, relevant price context, and potential advantages of coordinated vs. individual selling.

**Why this priority**: Coordinated selling is the core value proposition of cooperative coordination — timing collective market entry to achieve better prices than individual farmers acting alone.

**Independent Test**: Publish market intelligence showing a favorable selling window for a crop. Configure a cooperative with aggregated supply for that crop. Verify a coordinated selling signal is generated.

**Acceptance Scenarios**:

1. **Given** a favorable selling window signal from S10 and aggregated supply data for the cooperative, **When** the agent generates a coordinated selling signal, **Then** it includes: recommended timeframe, total supply volume, price context, and advantage of coordinated selling.
2. **Given** a coordinated selling signal, **When** it is delivered to the cooperative leader, **Then** it is clearly labeled as informational guidance (no binding commitments).
3. **Given** conditions change after a coordinated signal was issued, **When** the agent detects the change, **Then** it generates an updated signal referencing the original.
4. **Given** no favorable selling window exists, **When** the agent analyzes market data, **Then** no coordinated selling signal is generated.

---

### User Story 3 — Cooperative Plans Coordinated Input Purchases (Priority: P2)

Before the planting season, a cooperative leader receives guidance on coordinating bulk input purchases (seeds, fertilizer) across villages. The guidance includes estimated demand volumes per input type, optimal purchasing timing based on market conditions, and potential cost advantages of bulk procurement.

**Why this priority**: Coordinated input purchasing reduces per-unit costs for farmers, but is seasonal and less time-sensitive than selling coordination.

**Independent Test**: Configure villages with crop plans and input requirements for the upcoming season. Verify input purchase planning guidance is generated with volume estimates and timing.

**Acceptance Scenarios**:

1. **Given** village-level crop plans and input requirements for the upcoming season, **When** the agent generates input purchase guidance, **Then** it includes: estimated demand by input type, recommended purchase timing, and estimated bulk savings vs. individual purchasing.
2. **Given** input purchase guidance, **When** delivered to the cooperative leader, **Then** it is clearly framed as planning support (no purchasing commitments made by the system).
3. **Given** input requirements differ across villages, **When** the guidance is generated, **Then** it aggregates total demand while showing per-village breakdowns.

---

### User Story 4 — Cooperative Leader Prepares for Market Negotiation (Priority: P3)

When a coordinated selling opportunity is approaching, the cooperative leader receives negotiation preparation guidance including: the cooperative's aggregate supply position, current market prices and trends, comparable transaction benchmarks when available, and suggested negotiation points. This helps the cooperative negotiate from a position of information strength.

**Why this priority**: Negotiation preparation adds value on top of selling signals but is an enhancement rather than a core coordination capability.

**Independent Test**: Generate a coordinated selling signal for a cooperative. Verify negotiation preparation guidance is generated with supply position, price context, and suggested talking points.

**Acceptance Scenarios**:

1. **Given** a coordinated selling signal has been issued, **When** the negotiation preparation guidance is generated, **Then** it includes: aggregate supply position, current and recent price data, and 2–3 suggested negotiation points.
2. **Given** negotiation guidance, **When** it references market data, **Then** the data is sourced from S10 and clearly dated.
3. **Given** negotiation guidance, **When** it is delivered, **Then** it is explicitly labeled as informational guidance and not legal or contractual advice.

---

### Edge Cases

- ~~What happens when only one village in a cooperative has submitted supply data — is a coordinated signal still meaningful?~~ → Resolved: Minimum 2 villages with supply data required for coordinated selling signals.
- How does the system handle a cooperative spanning villages with different crop calendars (e.g., early vs. late planting)?
- What happens when a cooperative leader disagrees with a coordinated selling signal and wants to override it?
- How does the system handle supply data that changes significantly after a coordinated signal was issued (e.g., crop loss reduces supply by 50%)?
- What happens when villages in a cooperative grow the same crop but at different quality grades?

## Requirements *(mandatory)*

### Functional Requirements

**Supply Aggregation**
- **FR-001**: The agent MUST aggregate crop supply data across all villages in a cooperative, organized by crop type.
- **FR-002**: Supply aggregation MUST show per-village breakdowns alongside cooperative totals.
- **FR-003**: Individual farmer data MUST NOT be exposed in cooperative-level views — only village-level aggregations.
- **FR-004**: Villages with missing or pending supply data MUST be clearly indicated rather than excluded from aggregations.

**Coordinated Selling**
- **FR-005**: The agent MUST generate coordinated selling signals by combining market intelligence (S10 selling windows, price trends) with the cooperative's aggregated supply position.
- **FR-005a**: Coordinated selling signals MUST only be generated when at least 2 villages in the cooperative have submitted supply data. A single village's supply does not constitute meaningful coordination.
- **FR-006**: Coordinated selling signals MUST include: recommended timeframe, total supply volume, price context, and estimated advantage of collective selling.
- **FR-007**: All coordinated signals MUST be explicitly labeled as informational guidance with no binding commitments.
- **FR-008**: When conditions change after a signal is issued, an updated signal MUST be generated referencing the original.

**Input Purchase Planning**
- **FR-009**: The agent MUST generate input purchase planning guidance before planting seasons, aggregating demand across villages.
- **FR-010**: Input purchase guidance MUST include estimated demand volumes, recommended timing, and estimated bulk savings.

**Negotiation Support**
- **FR-011**: When a coordinated selling opportunity is approaching, the agent MUST generate negotiation preparation guidance with supply position, price context, and suggested negotiation points.
- **FR-012**: Negotiation guidance MUST be sourced from current market data (S10) with clear dates on all referenced prices.

**Delivery & Review**
- **FR-013**: Cooperative coordination outputs MUST be routed through the orchestration layer (S05) with HITL review before delivery.
- **FR-014**: Approved outputs MUST be delivered through cooperative dashboards and shared village interfaces (S06).

### Key Entities

- **Cooperative Supply View**: An aggregated view of crop supply across all villages in a cooperative, broken down by crop and village.
- **Coordinated Selling Signal**: A recommendation for collective market engagement, combining market intelligence with supply position.
- **Input Purchase Plan**: Seasonal guidance aggregating input demand across villages with timing and bulk savings estimates.
- **Negotiation Brief**: A preparation document for cooperative market negotiations with supply, price, and talking point context.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Aggregated supply views are available for at least 80% of cooperatives in the pilot within 30 days of village onboarding.
- **SC-002**: Coordinated selling signals are generated for at least 2 selling seasons during the pilot period.
- **SC-003**: Cooperatives using coordinated selling achieve at least 8% higher average selling price compared to individual farmer sales in the same period.
- **SC-004**: Input purchase planning guidance is delivered at least 30 days before the planting season starts.
- **SC-005**: Cooperative leaders rate coordination guidance as useful in at least 70% of post-delivery feedback (where collected).
- **SC-006**: Zero instances of individual farmer data exposed through cooperative-level views (verified through access audits).

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Village-level supply estimates are populated through S07 (Village Deployment) onboarding and updated by facilitators; the system does not independently estimate supply.
- Cooperative organizational structures (which villages belong to which cooperative) are defined during S02 (Village Identity & Governance) registration.
- Coordinated selling and input purchase guidance are informational only — the system does not execute transactions, issue purchase orders, or create binding commitments.
- Negotiation preparation benchmarks are based on publicly available or system-observed market data; proprietary transaction data from traders is not used.
- "Bulk savings estimates" are based on historical price differentials between bulk and individual purchases where data is available; otherwise they are omitted.

## Clarifications

### Session 2026-03-13

- Q: What is the minimum number of villages with supply data before a coordinated selling signal is generated? → A: Minimum 2 villages with submitted supply data. Single-village supply does not constitute meaningful coordination.

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
