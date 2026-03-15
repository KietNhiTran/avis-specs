# Feature Specification: Agronomic Advisory

**Feature Branch**: `009-agronomic-advisory`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S09  
**Input**: User description: "Crop- and season-specific agronomic guidance on planting timing, input use, and harvest timing tailored to local conditions and delivered through farmer-accessible channels"

## Dependencies

- **Depends on**: S03 (Data Ingestion), S04 (Data Quality), S05 (Agent Orchestration & HITL), S06 (Last-Mile Delivery)
- **Depended on by**: None (leaf spec)

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Farmer Receives Planting Timing Guidance (Priority: P1)

A farmer preparing for the upcoming season receives guidance on the optimal planting window for their primary crop, based on current weather forecasts, soil moisture indicators, and historical patterns for their village's agro-ecological zone. The guidance specifies the recommended date range for planting, reasons for the recommendation, and any conditions to watch before proceeding.

**Why this priority**: Planting timing is the single most impactful agronomic decision for smallholder farmers — planting too early or too late can reduce yields by 20–40%.

**Independent Test**: Publish weather, soil, and season data for a test village growing rice. Verify the Agronomic Advisory Agent generates planting timing guidance with a specific date range and supporting rationale.

**Acceptance Scenarios**:

1. **Given** weather and soil data for a village at the start of the planting season, **When** the agent processes the data alongside the village's crop calendar, **Then** it generates planting guidance with: recommended date range, primary crop, and rationale.
2. **Given** planting guidance, **When** conditions change (e.g., unexpected rainfall delay), **Then** the agent generates updated guidance that references the original recommendation and explains the change.
3. **Given** a village with multiple primary crops, **When** planting guidance is generated, **Then** separate recommendations are provided for each primary crop.
4. **Given** planting guidance, **When** it passes HITL review and is approved, **Then** it is delivered through the village's configured channels in the local language.

---

### User Story 2 — Farmer Receives Input Use Recommendations (Priority: P1)

A farmer receives guidance on fertilizer application, seed selection, and water management practices tailored to their crop, soil conditions, and season stage. The recommendations include timing, quantities (in locally understood units), and sequencing of inputs to maximize yield while minimizing waste.

**Why this priority**: Improper input use is a leading cause of both yield loss and unnecessary cost for smallholder farmers — too much fertilizer wastes money, too little reduces yield.

**Independent Test**: Publish soil nutrient data and crop stage information for a test village. Verify the agent generates input use recommendations with specific quantities and timing.

**Acceptance Scenarios**:

1. **Given** soil data and crop stage information for a village, **When** the agent processes the data, **Then** it generates input recommendations covering fertilizer type, quantity, and application timing.
2. **Given** input recommendations, **When** expressed in quantities, **Then** units are in locally understood measurements (e.g., kilograms per hectare or local land unit equivalents).
3. **Given** soil data indicating nutrient deficiency, **When** the agent generates guidance, **Then** it prioritizes the most critical deficiency with specific corrective action.
4. **Given** no soil data available for a village, **When** the agent generates guidance, **Then** it provides general best-practice recommendations for the crop and region, clearly noting that soil-specific data is unavailable.

---

### User Story 3 — Farmer Receives Harvest Timing Guidance (Priority: P2)

As crops approach maturity, a farmer receives guidance on the optimal harvest window based on crop maturity indicators, upcoming weather conditions (e.g., avoiding harvest during expected rain), and market timing signals (if integrated with S10). The guidance includes the recommended harvest date range and post-harvest handling tips.

**Why this priority**: Harvesting at the wrong time causes quality degradation and storage losses, but is less time-critical than planting and input decisions during the growing season.

**Independent Test**: Publish crop maturity and weather data for a near-harvest village. Verify the agent generates harvest timing guidance.

**Acceptance Scenarios**:

1. **Given** crop maturity indicators and weather forecasts for a village, **When** the agent processes the data, **Then** it generates harvest guidance with: recommended date range, weather considerations, and post-harvest handling tips.
2. **Given** weather data indicating rain during the expected harvest window, **When** the agent generates guidance, **Then** it recommends either early harvest or delay, with rationale and risk trade-offs.
3. **Given** harvest guidance, **When** post-harvest tips are included, **Then** they cover drying, storage, and quality preservation appropriate to the crop.

---

### User Story 4 — Facilitator Reviews Agronomic Guidance for the Village (Priority: P2)

A village facilitator receives a consolidated view of all agronomic guidance issued for their village, allowing them to review, discuss with farmers during village meetings, and provide feedback on the guidance's relevance and accuracy. The facilitator can flag guidance that does not align with local knowledge.

**Why this priority**: Facilitators are the trusted human bridge between the system and farmers — their review improves guidance quality and builds trust.

**Independent Test**: Generate multiple pieces of agronomic guidance for a village. Verify the facilitator view shows a consolidated list with review and feedback capabilities.

**Acceptance Scenarios**:

1. **Given** agronomic guidance has been generated for a village, **When** a facilitator accesses the village view, **Then** all recent guidance is listed with crop, type (planting/input/harvest), date, and status.
2. **Given** a facilitator reviews guidance, **When** they flag it as inaccurate or not locally relevant, **Then** the feedback is recorded and routed to the operations team for review.
3. **Given** facilitator feedback indicates a pattern of inaccuracy for a specific crop or region, **When** the operations team reviews it, **Then** the system supports adjustment of the underlying advisory rules.

---

### Edge Cases

- ~~What happens when soil data and weather data suggest conflicting advice (e.g., soil says "plant now" but weather says "delay")?~~ → Resolved: Prioritize weather for time-sensitive decisions (planting/harvest); note soil context transparently; HITL reviewer validates.
- How does the system handle crops or varieties not in the advisory knowledge base?
- What happens when a government advisory contradicts the agent's recommendation?
- How does the system handle mid-season crop switching (e.g., farmer planted a different crop than registered)?
- What happens when the same village has diverse agro-ecological micro-zones (e.g., lowland rice and upland vegetables)?

## Requirements *(mandatory)*

### Functional Requirements

**Advisory Generation**
- **FR-001**: The agent MUST generate crop-specific agronomic guidance for planting timing, input use, and harvest timing based on weather, soil, season, and crop data.
- **FR-001a**: When weather data and soil data suggest conflicting advice for time-sensitive decisions (planting, harvest), the agent MUST prioritize weather-driven recommendations (as weather is more immediate and variable). The soil context MUST be noted transparently in the guidance rationale so the HITL reviewer can validate the recommendation.
- **FR-002**: Guidance MUST be localized to the village's agro-ecological zone and primary crops.
- **FR-003**: Each piece of guidance MUST include a rationale explaining why the recommendation is made, in plain language.
- **FR-004**: The agent MUST support generating guidance for multiple crops per village when the village has more than one primary crop.
- **FR-005**: When data is missing for a specific input (e.g., no soil data), the agent MUST still generate guidance using available data and clearly disclose what information was unavailable.

**Seasonal & Crop Calendar**
- **FR-006**: The agent MUST be aware of the village's crop calendar and generate guidance appropriate to the current season stage (pre-planting, growing, pre-harvest, post-harvest).
- **FR-007**: Guidance timing MUST align with the crop calendar — planting guidance before planting season, input guidance during the growing season, harvest guidance as crops approach maturity.
- **FR-008**: The crop calendar MUST be configurable per village and crop type.

**Content & Delivery**
- **FR-009**: Guidance MUST be expressed in plain, non-technical language suitable for farmers with low literacy.
- **FR-010**: Quantities and measurements MUST be presented in locally understood units.
- **FR-011**: Guidance MUST be delivered through the village's configured last-mile channels (S06) after HITL review (S05).
- **FR-012**: Updated guidance MUST reference previous recommendations when conditions change.

**Government Advisory Integration**
- **FR-013**: The agent MUST incorporate government agricultural advisories (ingested via S03) as a supplementary input.
- **FR-014**: When a government advisory is available and relevant, it MUST be referenced alongside the agent's recommendations.

**Feedback Loop**
- **FR-015**: Facilitators MUST be able to flag guidance as inaccurate or not locally relevant.
- **FR-016**: Facilitator feedback MUST be recorded and accessible to the operations team for advisory rule refinement.

### Key Entities

- **Agronomic Advisory**: A guidance record with type (planting, input, harvest), target crop, village, season stage, recommendations, rationale, and status.
- **Crop Calendar**: A configurable schedule for each crop-village combination defining season stages and expected timing windows.
- **Advisory Rule**: A configurable knowledge entry that maps conditions (weather, soil, crop stage) to specific recommendations for a crop and region.
- **Facilitator Feedback**: A structured record of facilitator input on advisory accuracy, relevance, and local applicability.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Agronomic guidance is generated for at least 3 primary crops across pilot villages at launch.
- **SC-002**: 90% of planting guidance is delivered to farmers at least 7 days before the recommended planting window opens.
- **SC-003**: 80% of guidance includes crop-specific input recommendations (not just generic advice).
- **SC-004**: Facilitators rate at least 75% of guidance as locally relevant and accurate (via feedback mechanism).
- **SC-005**: Farmers who follow planting timing guidance experience at least 10% higher yields compared to those who do not (measured over pilot period).
- **SC-006**: Guidance content is understood by at least 85% of farmers receiving it (measured through post-delivery comprehension checks where conducted).
- **SC-007**: Updated guidance is generated within 24 hours when conditions change significantly during a season.

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Agronomic advisory rules in Phase 1 are based on established best practices and expert knowledge for the region's primary crops; machine-learning-based adaptive recommendations are Phase 2.
- The crop calendar is initially populated by the operations team during village onboarding (S07) based on local knowledge and historical patterns.
- Soil data may not be available for all villages at launch; the agent degrades gracefully by using regional averages and disclosing the gap.
- Government agricultural advisories are available in a structured or semi-structured format that can be ingested via S03.
- "Locally understood units" are defined per region during deployment configuration (e.g., bigha, rai, hectare) and are not dynamically detected.

## Clarifications

### Session 2026-03-13

- Q: How should the agent handle conflicting data signals (soil vs weather) for agronomic advice? → A: Prioritize weather for time-sensitive decisions (planting/harvest); note soil context transparently in rationale; HITL reviewer validates.

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
