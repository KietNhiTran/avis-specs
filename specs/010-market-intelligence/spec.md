# Feature Specification: Market Intelligence

**Feature Branch**: `010-market-intelligence`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S10  
**Input**: User description: "Price trend summaries, favorable selling window signals, and demand highlights for farmers and cooperatives with a read-only trader portal, delivered through SMS, dashboards, and noticeboards"

## Dependencies

- **Depends on**: S03 (Data Ingestion), S04 (Data Quality), S05 (Agent Orchestration & HITL), S06 (Last-Mile Delivery)
- **Depended on by**: S11 (Cooperative Coordination)

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Farmer Receives Price Trend Summary for Their Crop (Priority: P1)

A farmer receives a weekly summary of price movements for their primary crop at the nearest market, district market, and regional market. The summary includes current price, price change over the past week, and a simple trend indicator (rising, stable, falling). The information helps the farmer decide whether to sell now or hold.

**Why this priority**: Price information asymmetry is the primary driver of forced early selling and below-market transactions. Giving farmers price visibility directly improves income.

**Independent Test**: Publish price feed data for a crop over 7 days. Verify the agent generates a price trend summary with current price, weekly change, and trend direction.

**Acceptance Scenarios**:

1. **Given** 7+ days of price data for a crop at local and regional markets, **When** the agent generates a trend summary, **Then** it includes: current price, price change (amount and percentage), and trend direction (rising/stable/falling) for each market level.
2. **Given** a price trend summary, **When** delivered to a farmer, **Then** prices are shown in local currency per locally understood unit (e.g., baht per kilogram, rupees per quintal).
3. **Given** price data is missing for a particular market, **When** the summary is generated, **Then** it shows data for available markets and notes which market data is unavailable.
4. **Given** a price trend summary, **When** it is delivered, **Then** it arrives through the farmer's configured channel (SMS, voice, dashboard) in their local language.

---

### User Story 2 — Farmer Receives a Favorable Selling Window Signal (Priority: P1)

When price trends indicate a favorable selling opportunity (e.g., prices rising above the seasonal average, or a demand spike detected), the farmer receives a proactive "selling window" alert with the recommended timeframe and the supporting price context. The signal is informational — no transactional commitment is made.

**Why this priority**: Identifying the right time to sell is the highest-value action for farmers — even a 5–10% better price per transaction multiplied across a season has major income impact.

**Independent Test**: Publish price data showing an upward trend exceeding the seasonal average. Verify the agent generates a selling window signal with timeframe and rationale.

**Acceptance Scenarios**:

1. **Given** price data showing prices rising above the seasonal average for a crop, **When** the agent detects the pattern, **Then** it generates a selling window signal with: recommended timeframe, current vs. average price, and confidence level.
2. **Given** a selling window signal, **When** delivered to a farmer, **Then** it clearly states the signal is informational and does not constitute a commitment or guarantee.
3. **Given** a selling window signal was issued, **When** prices subsequently drop, **Then** the agent generates an updated signal noting the changed conditions.
4. **Given** stable prices within normal seasonal range, **When** the agent analyzes the data, **Then** no selling window signal is generated (avoid noise).

---

### User Story 3 — Farmer Receives Demand Signal Highlights (Priority: P2)

When market data indicates increased demand for specific crops or commodities (e.g., export demand spikes, festival-driven demand), farmers growing those crops receive a demand highlight informing them of the opportunity. The highlight includes the demand source (if known), expected duration, and any implications for timing.

**Why this priority**: Demand signals help farmers make better post-harvest decisions and can influence next-season crop planning, but are less immediately actionable than price trends and selling windows.

**Independent Test**: Publish market data showing a demand increase for a specific commodity. Verify the agent generates a demand highlight for villages growing that crop.

**Acceptance Scenarios**:

1. **Given** market data indicating a demand increase for a crop, **When** the agent processes the data, **Then** it generates a demand highlight with: crop, demand indicator, expected duration, and source if available.
2. **Given** a demand highlight, **When** it is targeted to villages, **Then** only villages where the crop is a registered primary crop receive the highlight.
3. **Given** multiple demand signals for different crops, **When** the agent generates highlights, **Then** each crop receives a separate highlight (no confusion between commodities).

---

### User Story 4 — Cooperative Views Aggregated Market Intelligence (Priority: P2)

A cooperative leader accesses a dashboard showing aggregated price trends and demand signals across all villages in their cooperative network. The view supports collective decision-making about timing bulk sales or coordinated market engagement.

**Why this priority**: Cooperatives need an aggregated view to make collective decisions, but this depends on individual farmer-level intelligence working first.

**Independent Test**: Generate price trends and demand signals for 3 villages in a cooperative. Verify the cooperative dashboard shows aggregated data across all villages.

**Acceptance Scenarios**:

1. **Given** market intelligence data for multiple villages in a cooperative, **When** a cooperative leader accesses the dashboard, **Then** they see aggregated price trends, selling signals, and demand highlights across their villages.
2. **Given** aggregated market data, **When** the cooperative view is displayed, **Then** individual farmer data is NOT shown — only village-level and cooperative-level aggregations.
3. **Given** villages with different primary crops, **When** the cooperative view is displayed, **Then** data is organized by crop for easy comparison.

---

### User Story 5 — Trader/Exporter Accesses Read-Only Market Portal (Priority: P3)

An exporter or trader accesses a read-only portal showing aggregate supply indicators and price trends at the regional level. No individual farmer or village data is exposed. The portal improves market transparency without compromising farmer data ownership.

**Why this priority**: Trader transparency is a Phase 1 stretch goal — it supports the ecosystem but is not essential for farmer-facing value delivery.

**Independent Test**: Verify the trader portal shows regional aggregate data only. Verify no village-level or farmer-level data is accessible.

**Acceptance Scenarios**:

1. **Given** a trader accesses the read-only portal, **When** data is displayed, **Then** only regional aggregate price trends and supply indicators are shown.
2. **Given** a trader portal session, **When** any attempt is made to access village or farmer data, **Then** the system denies access and shows only aggregate data.
3. **Given** the trader portal, **When** data is refreshed, **Then** it reflects the latest regional data within 24 hours of data ingestion.

---

### Edge Cases

- What happens when price feeds from a market are stale (e.g., no update for 3+ days)?
- ~~How does the system handle conflicting price signals from different market levels (local price rising, regional price falling)?~~ → Resolved: Base selling signals on local market price; present all levels transparently with regional divergence noted as context.
- What happens when a crop is traded at a market not in the configured price feeds?
- How does the system handle cross-border price differences for the same commodity?
- What happens when a selling window signal was issued but the farmer cannot physically access the market in time?

## Requirements *(mandatory)*

### Functional Requirements

**Price Analysis**
- **FR-001**: The agent MUST analyze price data from local, district, and regional markets to generate trend summaries for each crop.
- **FR-002**: Price trends MUST include current price, price change (absolute and percentage), and trend direction (rising, stable, falling).
- **FR-003**: Prices MUST be presented in local currency per locally understood unit.
- **FR-004**: Price trend summaries MUST be generated at least weekly, or more frequently when significant price changes occur.
- **FR-005**: When price data for a market is stale (no update for a configurable threshold), the summary MUST disclose the data age and exclude the stale market from trend calculations.

**Selling Window Signals**
- **FR-006**: The agent MUST detect favorable selling opportunities by comparing current prices against seasonal averages and configurable thresholds.
- **FR-006a**: Selling window signals MUST be based primarily on the local market price (the market the farmer can physically access). When price trends diverge across market levels (local rising, regional falling or vice versa), all market levels MUST be presented transparently with the regional divergence noted as context. Selling signals MUST NOT be suppressed due to cross-level divergence.
- **FR-007**: Selling window signals MUST include the recommended timeframe, supporting price context, and a confidence level.
- **FR-008**: All selling window signals MUST be clearly labeled as informational with no implied commitment or guarantee.
- **FR-009**: When conditions change after a selling signal was issued, the agent MUST generate an update.

**Demand Signals**
- **FR-010**: The agent MUST detect demand increases from market data indicators and generate demand highlights targeted to relevant villages.
- **FR-011**: Demand highlights MUST be targeted only to villages where the affected crop is a registered primary crop.

**Aggregated Views**
- **FR-012**: Cooperative leaders MUST have access to aggregated market intelligence across their villages, organized by crop.
- **FR-013**: The cooperative view MUST NOT expose individual farmer data — only village-level and cooperative-level aggregations.
- **FR-014**: A read-only trader portal MUST provide regional aggregate price trends and supply indicators without exposing village or farmer data.

**Delivery & Review**
- **FR-015**: Market intelligence outputs MUST be routed through the orchestration layer (S05) with HITL review before delivery.
- **FR-016**: Approved market intelligence MUST be delivered through the village's configured last-mile channels (S06).

### Key Entities

- **Price Trend Summary**: A periodic report for a crop-market combination including current price, change, trend direction, and data freshness.
- **Selling Window Signal**: An informational alert indicating a favorable selling opportunity with timeframe, rationale, and confidence.
- **Demand Highlight**: A notification of increased demand for a specific crop, targeted to relevant villages.
- **Market Source**: A configured price feed from a specific market (local, district, regional, cross-border) with update frequency and data quality metadata.
- **Trader Portal View**: A read-only regional aggregate view for exporters/traders with no village or farmer-level data.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Price trend summaries are generated weekly for at least 3 primary crops across pilot villages.
- **SC-002**: Selling window signals are delivered to farmers at least 48 hours before the recommended window closes.
- **SC-003**: 80% of farmers receiving price intelligence report that it influenced their selling timing decisions (via periodic surveys).
- **SC-004**: Average selling price achieved by farmers receiving market intelligence is at least 5% higher than those not receiving it (measured over pilot period).
- **SC-005**: Zero instances of individual farmer or village data exposed through the trader portal (verified through access audits).
- **SC-006**: Cooperative leaders access the aggregated dashboard at least weekly during active selling seasons.
- **SC-007**: Price data is refreshed within 24 hours of source update for at least 90% of configured markets.

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Price feed data for local and regional markets is available through at least one source configured via S03; comprehensive cross-border price feeds are Phase 2.
- Selling window detection in Phase 1 uses rule-based comparison against seasonal averages and configurable thresholds; ML-based predictive pricing is Phase 2.
- The trader portal is a minimal read-only view in Phase 1; enhanced trader features (e.g., intent-to-buy signals) are Phase 2.
- "Informational only" means the system never executes transactions, commits quantities, or makes price guarantees on behalf of farmers.
- Local currency and units are configured per region during deployment (S07); the system does not perform real-time currency conversion.

## Clarifications

### Session 2026-03-13

- Q: How should the agent handle conflicting price signals across market levels? → A: Base selling signals on local market price (the market the farmer can access); present all levels transparently with regional divergence noted as context.

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
