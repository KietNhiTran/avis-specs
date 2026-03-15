# Feature Specification: Data Ingestion & Normalization

**Feature Branch**: `003-data-ingestion-normalization`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S03  
**Input**: User description: "Source connectors for weather, satellite, market prices, soil, and government feeds; format harmonization; scheduling; structured output datasets for downstream agents"

## Dependencies

- **Depends on**: S01 (Platform Infrastructure & Agent Runtime)
- **Depended on by**: S04 (Data Quality & Observability), S05 (Agent Orchestration & HITL), S08 (Climate Risk), S09 (Agronomic Advisory), S10 (Market Intelligence)

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Weather Data Is Ingested and Normalized for Downstream Agents (Priority: P1)

The Data Aggregation Agent connects to external weather data sources (forecast APIs, observation stations), retrieves weather data on a configurable schedule, normalizes it into a standard format (consistent units, timestamps, geographic scope), and publishes the normalized dataset to the platform messaging layer for downstream agents to consume.

**Why this priority**: Weather data drives the Climate Risk Agent (S08) and the Agronomic Advisory Agent (S09). Without it, neither can produce any output. It is the highest-volume, highest-frequency data source.

**Independent Test**: Configure a weather source connector with a test endpoint. Trigger a scheduled ingestion. Verify a normalized dataset is published to the platform with correct units, timestamps, and geographic tagging.

**Acceptance Scenarios**:

1. **Given** a configured weather data source, **When** the scheduled ingestion runs, **Then** raw weather data is retrieved and stored in its original format as a raw record.
2. **Given** raw weather data in the source's native format, **When** normalization runs, **Then** a normalized dataset is produced with standard units (e.g., Celsius, mm rainfall, km/h wind), consistent timestamps (UTC), and geographic coordinates.
3. **Given** a normalized weather dataset, **When** it is published to the platform, **Then** downstream agents subscribed to the weather topic receive the dataset with correct schema and metadata.
4. **Given** a weather source that returns an error or times out, **When** the ingestion runs, **Then** the system logs the failure, retries according to the configured policy, and does not publish corrupt or partial data.

---

### User Story 2 — Market Price Data Is Ingested and Normalized (Priority: P1)

The agent connects to market price feeds (local commodity exchanges, government price bulletins, cross-border price sources), retrieves price data, normalizes it into a standard format (consistent currency representation, commodity naming, market location), and publishes it for the Market Intelligence Agent to consume.

**Why this priority**: Market price data directly enables the Market Intelligence Agent (S10), which addresses farmer bargaining power and distress-selling — a core AVIS value proposition.

**Independent Test**: Configure a market price source. Run ingestion. Verify normalized output contains commodity name, price, currency, market location, and timestamp in the standard schema.

**Acceptance Scenarios**:

1. **Given** a configured market price feed, **When** ingestion runs, **Then** raw price records are retrieved and stored.
2. **Given** raw price data from different sources using different commodity names or currency formats, **When** normalization runs, **Then** commodity names are mapped to a standard taxonomy and currencies are represented in a standard format.
3. **Given** a market price source with intermittent availability, **When** the source is temporarily unreachable, **Then** the system uses the last successfully ingested data and flags it with a staleness indicator.
4. **Given** normalized market price data, **When** it is published, **Then** it includes source attribution, market location, and ingestion timestamp.

---

### User Story 3 — Satellite and Soil Data Are Ingested for Agronomic Use (Priority: P2)

The agent ingests satellite imagery-derived signals (vegetation indices, moisture levels) and soil data feeds (nutrient levels, salinity). These are normalized into geographically tagged datasets that the Agronomic Advisory Agent can consume for crop-specific guidance.

**Why this priority**: Satellite and soil data enrich agronomic advice quality but are supplementary to weather and price data. They are lower frequency and less time-critical.

**Independent Test**: Configure a satellite index source and a soil data source. Run ingestion. Verify normalized outputs are geographically tagged and published with the correct schema.

**Acceptance Scenarios**:

1. **Given** a configured satellite data source, **When** ingestion runs, **Then** satellite-derived indicators (e.g., NDVI, soil moisture index) are retrieved and stored as raw records.
2. **Given** raw satellite data, **When** normalization runs, **Then** indicators are tagged with geographic coordinates, date of observation, and spatial resolution.
3. **Given** a configured soil data feed, **When** ingestion runs, **Then** soil indicators (nutrients, salinity, pH) are retrieved, normalized, and tagged with location and sampling date.
4. **Given** satellite or soil data with missing geographic coordinates, **When** normalization runs, **Then** the record is flagged as incomplete and not published to downstream agents.

---

### User Story 4 — Government Advisories Are Ingested (Priority: P2)

The agent ingests government-issued agricultural advisories (pest warnings, subsidy announcements, seasonal guidance). These are captured in a standard advisory format with region applicability, advisory type, and effective dates, then published for downstream agents to incorporate.

**Why this priority**: Government advisories are important context for climate and agronomic agents but are low-frequency, text-based inputs that are less complex to ingest than structured data feeds.

**Independent Test**: Configure a government advisory source. Ingest a test advisory. Verify the normalized output includes advisory type, applicable region, effective dates, and source.

**Acceptance Scenarios**:

1. **Given** a configured government advisory source, **When** a new advisory is published, **Then** the system retrieves and stores the advisory.
2. **Given** a raw advisory, **When** normalization runs, **Then** the advisory is formatted with standard fields: advisory type, applicable region(s), effective dates, severity, and source attribution.
3. **Given** a duplicate advisory (same content from the same source within the same time window), **When** it is ingested, **Then** the system deduplicates it and does not publish a redundant notification.

---

### User Story 5 — New Data Sources Can Be Added Without System Changes (Priority: P3)

A platform administrator needs to add a new data source (e.g., a new weather provider, a new local market exchange) without modifying existing agents or redeploying the platform. They configure the source type, endpoint, credentials, ingestion schedule, and field mapping. The ingestion agent picks up the new source at the next scheduled run.

**Why this priority**: Extensibility is a constitutional principle (Principle II — Modular Agent Architecture). However, it is lower priority because the system can launch with pre-configured sources.

**Independent Test**: With the system running and agents active, add a new data source configuration. Verify the next scheduled ingestion includes the new source and produces normalized output.

**Acceptance Scenarios**:

1. **Given** a platform administrator configures a new data source (type, endpoint, schedule, field mapping), **When** the configuration is saved, **Then** the ingestion agent includes the new source in its next scheduled run.
2. **Given** a new data source is added, **When** ingestion runs, **Then** existing data sources continue to function without interruption.
3. **Given** a data source configuration with an invalid endpoint or credentials, **When** the first ingestion is attempted, **Then** the system reports the connection failure clearly and does not affect other sources.

---

### User Story 6 — Real-Time Data Streams Are Ingested for Time-Sensitive Sources (Priority: P2)

Certain data sources — such as market price tickers, weather station sensor networks, and emergency alert feeds — produce data continuously or at sub-minute frequencies. For these sources, waiting for the next scheduled poll introduces unacceptable latency. The system supports event-driven, streaming ingestion that processes data as it arrives, normalizes it through the same pipeline, and forwards it immediately to downstream agents and the quality layer (S04) for real-time assessment.

**Why this priority**: Time-sensitive data like market prices and severe weather alerts lose value rapidly. Streaming ingestion ensures downstream agents (S08 Climate Risk, S10 Market Intelligence) can act on the freshest data available. However, Phase 1 can launch with scheduled ingestion alone; streaming enhances responsiveness.

**Independent Test**: Configure a streaming market price source that pushes price updates every 5 seconds. Verify that each update is normalized and published to the platform within 10 seconds of receipt with correct schema and metadata.

**Acceptance Scenarios**:

1. **Given** a configured streaming data source, **When** the source pushes a new data record, **Then** the system receives, normalizes, and publishes the record without waiting for the next scheduled poll.
2. **Given** a streaming source producing data at high frequency (e.g., every 5 seconds), **When** the system processes the stream, **Then** normalized datasets are published within 10 seconds of receipt for 99% of records.
3. **Given** a streaming source that disconnects unexpectedly, **When** the disconnection is detected, **Then** the system attempts automatic reconnection according to the configured reconnection policy and logs the disconnection event.
4. **Given** a burst of data from a streaming source that exceeds the processing rate, **When** the backpressure limit is approached, **Then** incoming data is buffered without loss up to the configured buffer limit, and an alert is raised if the buffer exceeds 80% capacity.
5. **Given** streaming data, **When** it is published to the platform, **Then** it is also forwarded in real time to the quality layer (S04), enabling continuous adaptive observation rather than batch-only assessment.

---

### User Story 7 — Adaptive Observation Is Enabled for Streaming Data (Priority: P3)

As data volume and source diversity grow, static condition-based monitoring (fixed thresholds for anomalies, fixed schedules for staleness) becomes insufficient. The ingestion layer supports continuous real-time forwarding of streaming data to the quality and observability layer (S04), enabling S04 to apply adaptive, pattern-aware observation — such as detecting trends, seasonality deviations, and correlation-based anomalies — rather than relying solely on pre-defined static rules.

**Why this priority**: Adaptive observation improves data reliability over time by learning from patterns rather than relying on manually configured thresholds. However, it requires streaming ingestion (User Story 6) as a prerequisite and can be adopted incrementally.

**Independent Test**: Configure a streaming weather source. Feed 1 week of simulated historical data followed by an anomalous pattern (e.g., sudden temperature swing outside seasonal norms but within configured static thresholds). Verify the system forwards data to S04 in real time and that S04 can flag the pattern-based anomaly (when adaptive detection is enabled in S04).

**Acceptance Scenarios**:

1. **Given** streaming data being ingested in real time, **When** the data is normalized, **Then** it is forwarded to S04 as a continuous stream (not only on scheduled batch boundaries).
2. **Given** real-time data forwarding to S04, **When** the quality layer applies adaptive observation rules (e.g., trend detection, seasonality deviation), **Then** alerts can be raised within seconds of the anomalous data arriving, without waiting for the next batch assessment cycle.
3. **Given** both streaming and scheduled data sources, **When** the quality layer receives data, **Then** it can apply the same adaptive observation logic regardless of the ingestion mode (streaming or scheduled).

---

### Edge Cases

- ~~What happens when a data source fundamentally changes its schema without warning (e.g., a weather API changes its response format)?~~ → Resolved: System attempts best-effort auto-adapt field mapping; successfully mapped records are published with a "schema-adapted" flag; ops team is alerted to update connector.
- ~~How does the system handle data sources that return data in local time zones with no timezone indicator?~~ → Resolved: Configurable default timezone per source connector; converted to UTC during normalization.
- ~~What happens when two different sources provide conflicting data for the same geographic area and time window?~~ → Resolved: All source records are kept and published with source tags; conflict resolution is deferred to S04 and downstream agents.
- How does the system behave during extended outages of a critical data source (days, not minutes)?
- What happens when the ingestion schedule overlaps with a still-running previous ingestion for the same source?
- What happens when a streaming source produces a data burst that exceeds the configured buffer capacity?
- How does the system handle streaming sources that disconnect and reconnect frequently (flapping connections)?
- How does the system transition a source from scheduled to streaming mode (or vice versa) without data loss or duplication?

## Requirements *(mandatory)*

### Functional Requirements

**Source Connectivity**
- **FR-001**: The system MUST support configurable source connectors for the following data types: weather forecasts/observations, satellite-derived indicators, market price feeds, soil data, and government advisories.
- **FR-002**: Each source connector MUST be configurable with: endpoint, credentials, ingestion schedule (cron-style), and field mapping to the standard schema.
- **FR-003**: Source connectors MUST operate independently — a failure in one connector MUST NOT affect others.
- **FR-004**: New source connectors MUST be addable through configuration without requiring code changes or platform redeployment.

**Ingestion Scheduling**
- **FR-005**: The system MUST support scheduled ingestion with configurable frequency per source (ranging from every 5 minutes to daily).
- **FR-006**: Overlapping ingestion runs for the same source MUST be prevented — a running ingestion blocks the next scheduled run until complete.
- **FR-007**: Each ingestion run MUST be logged with: source, start time, end time, records retrieved, records successfully normalized, and errors encountered.

**Normalization**
- **FR-008**: Weather data MUST be normalized to standard units (Celsius for temperature, millimeters for rainfall, km/h for wind speed, percentage for humidity) with UTC timestamps and geographic coordinates.
- **FR-008a**: When source data lacks timezone information, the system MUST apply a configurable default timezone per source connector and convert all timestamps to UTC during normalization.
- **FR-009**: Market price data MUST be normalized with a standard commodity taxonomy, consistent currency representation, market location identifier, and timestamp.
- **FR-010**: Satellite data MUST be normalized with geographic coordinates, observation date, indicator type, and spatial resolution.
- **FR-011**: Soil data MUST be normalized with geographic coordinates, sampling date, and standard nutrient/salinity indicators.
- **FR-012**: Government advisories MUST be normalized with advisory type, applicable region(s), effective dates, severity, and source attribution.
- **FR-013**: All normalized datasets MUST include metadata: source attribution, ingestion timestamp, normalization version, and a unique record identifier.
- **FR-013a**: When multiple sources provide data for the same geographic area and time window, all source records MUST be published with source provenance tags. The ingestion layer MUST NOT discard, merge, or select between conflicting sources — conflict resolution is deferred to the quality layer (S04) and downstream agents.

**Raw Data Retention**
- **FR-014**: Raw source data MUST be stored before normalization, enabling re-processing if normalization rules are updated.
- **FR-015**: Raw data MUST be retained for a configurable period (default: 90 days).

**Error Handling**
- **FR-016**: When a source returns an error or times out, the system MUST retry according to a configurable retry policy (default: 3 retries with exponential backoff).
- **FR-016a**: When a source's response schema does not match the expected format, the system MUST attempt best-effort field mapping to the new schema. Successfully mapped records are published with a "schema-adapted" flag. Unmappable fields are logged, and the operations team is alerted to update the connector configuration.
- **FR-017**: Failed ingestions MUST NOT publish partial or corrupt data to downstream agents.
- **FR-018**: Persistent source failures (exceeding the retry limit) MUST raise an alert visible to the operations team.

**Output Publishing**
- **FR-019**: Normalized datasets MUST be published to the platform messaging layer (S01) using the standard message envelope with schema version and source metadata.
- **FR-020**: Each data type (weather, prices, satellite, soil, advisories) MUST be published to a dedicated topic so downstream agents can subscribe selectively.

**Streaming / Real-Time Ingestion**
- **FR-021**: The system MUST support event-driven, streaming ingestion for data sources that push data continuously or at sub-minute frequencies, in addition to scheduled polling.
- **FR-022**: Streaming source connectors MUST be configurable with: endpoint, connection protocol, reconnection policy (including maximum retries and backoff intervals), and field mapping to the standard schema.
- **FR-023**: Data received via streaming MUST pass through the same normalization pipeline as scheduled data, producing normalized datasets with identical schema and metadata.
- **FR-024**: Streaming ingestion MUST support backpressure — when downstream processing cannot keep up, the system MUST buffer incoming data without data loss up to a configurable buffer limit. An alert MUST be raised when buffer utilization exceeds 80%.
- **FR-025**: Streaming ingestion MUST log per-source metrics compatible with pipeline monitoring (S04): records received, processing rate, buffer utilization, and connection status.
- **FR-026**: The system MUST support real-time forwarding of streaming data to the quality and observability layer (S04) as a continuous data flow, enabling adaptive observation and time-sensitive alerting without waiting for batch cycles.
- **FR-027**: Streaming source disconnections MUST be detected within 30 seconds, and automatic reconnection MUST be attempted according to the configured reconnection policy.
- **FR-028**: The system MUST support configuring a source as either scheduled, streaming, or both (dual-mode), allowing a source to be polled on a schedule while also receiving real-time push updates. Deduplication MUST prevent the same record from being published twice when using dual-mode.

### Key Entities

- **Data Source**: A configured external provider of raw data. Has a type (weather, price, satellite, soil, advisory), endpoint, credentials, ingestion mode (scheduled, streaming, or dual-mode), ingestion schedule (for scheduled mode), reconnection policy (for streaming mode), field mapping, and status.
- **Ingestion Run**: A single execution of data retrieval from a source (for scheduled ingestion). Has a source reference, start/end timestamps, record counts (retrieved, normalized, errored), and status (success, partial, failed).
- **Streaming Session**: A continuous connection to a streaming data source. Has a source reference, connection start time, records received, processing rate, buffer utilization, connection status (connected, reconnecting, disconnected), and last record timestamp.
- **Raw Record**: The original data as retrieved from a source, stored before normalization. Includes source, retrieval timestamp, ingestion mode (scheduled or streaming), and raw payload.
- **Normalized Dataset**: Processed data conforming to the standard schema for its type. Includes standard fields, metadata (source attribution, ingestion timestamp, ingestion mode, normalization version), and a unique record ID.
- **Source Connector Configuration**: The settings defining how to connect to and ingest from a data source: type, endpoint, credentials, ingestion mode, schedule (for scheduled), reconnection policy (for streaming), field mapping, retry policy, and buffer limit (for streaming).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Scheduled ingestion runs complete within their configured frequency window for 99% of executions (e.g., a 15-minute schedule completes within 15 minutes).
- **SC-002**: Normalized datasets conform to their declared schema for 100% of published records (no schema violations reach downstream agents).
- **SC-003**: Source connector failures are isolated — a failure in one source does not delay or corrupt ingestion from other sources.
- **SC-004**: A new data source can be added and producing normalized output within 1 hour through configuration only.
- **SC-005**: Raw data is retained and re-processable for at least 90 days.
- **SC-006**: The system supports at least 20 concurrent source connectors without ingestion schedule delays.
- **SC-007**: Operations team is alerted within 15 minutes of a persistent source failure.
- **SC-008**: Streaming data is normalized and published to downstream agents within 10 seconds of receipt for 99% of records.
- **SC-009**: Streaming source disconnections are detected and reconnection is attempted within 30 seconds.
- **SC-010**: Streaming data is forwarded to the quality layer (S04) in real time, enabling adaptive observation alerts within 60 seconds of the anomalous data arriving.

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Source endpoint formats (REST APIs, file drops, etc.) and authentication methods vary by provider; the system supports common patterns (API key, OAuth, basic auth) but custom authentication adapters may be needed for some sources.
- The standard commodity taxonomy for market prices will be defined during the planning phase based on the target deployment region's major crops.
- Satellite data sources provide pre-processed indicators (e.g., NDVI), not raw imagery. Raw image processing is out of scope for Phase 1.
- Government advisories may be semi-structured (PDF, HTML, bulletin text); a basic text extraction and structuring pipeline is in scope, but advanced NLP is not required in Phase 1.
- Geographic coordinate systems are standardized to WGS84 (latitude/longitude); coordinate system conversion from source-specific formats is in scope.
- Phase 1 streaming ingestion targets market price tickers and weather station push feeds as the primary real-time sources. Additional streaming sources (e.g., IoT sensor networks, satellite downlink feeds) may be added in Phase 2.
- Streaming connectors use common push protocols (e.g., WebSocket, server-sent events, message broker subscriptions); custom streaming adapters may be needed for some providers.
- Real-time intelligent/adaptive observation (pattern-based anomaly detection, seasonality deviation, trend analysis) is the responsibility of the quality layer (S04); the ingestion layer (S03) is responsible for providing S04 with continuous real-time data flow to enable adaptive observation.

## Clarifications

### Session 2026-03-14

- Q (Issue #6 review): Should streaming real-time data observation be considered for data sources with frequently arriving data? → A: Yes. Added support for event-driven/streaming ingestion (FR-021 through FR-028) alongside scheduled polling. Sources can be configured as scheduled, streaming, or dual-mode.
- Q (Issue #6 review): Should real-time intelligent observation be considered instead of static condition definitions? → A: Yes. The ingestion layer (S03) now supports real-time forwarding of streaming data to the quality layer (S04) as a continuous flow (FR-026), enabling S04 to apply adaptive, pattern-aware observation (trend detection, seasonality deviations, correlation-based anomalies) in addition to static threshold-based rules. The adaptive observation logic itself is S04's responsibility; S03 provides the real-time data pipeline to enable it.

### Session 2026-03-13

- Q: How should the system handle conflicting data from multiple sources for the same area/time? → A: Keep all sources with source provenance tags; let S04 quality layer and downstream agents handle conflict resolution.
- Q: How should the system handle unexpected source schema changes? → A: Auto-adapt — attempt best-effort field mapping to the new schema; publish with "schema-adapted" flag; alert ops team for connector update.
- Q: How should the system handle source data with no timezone information? → A: Configurable default timezone per source connector; convert to UTC during normalization.

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
