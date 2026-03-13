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

### Edge Cases

- ~~What happens when a data source fundamentally changes its schema without warning (e.g., a weather API changes its response format)?~~ → Resolved: System attempts best-effort auto-adapt field mapping; successfully mapped records are published with a "schema-adapted" flag; ops team is alerted to update connector.
- ~~How does the system handle data sources that return data in local time zones with no timezone indicator?~~ → Resolved: Configurable default timezone per source connector; converted to UTC during normalization.
- ~~What happens when two different sources provide conflicting data for the same geographic area and time window?~~ → Resolved: All source records are kept and published with source tags; conflict resolution is deferred to S04 and downstream agents.
- How does the system behave during extended outages of a critical data source (days, not minutes)?
- What happens when the ingestion schedule overlaps with a still-running previous ingestion for the same source?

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

### Key Entities

- **Data Source**: A configured external provider of raw data. Has a type (weather, price, satellite, soil, advisory), endpoint, credentials, ingestion schedule, field mapping, and status.
- **Ingestion Run**: A single execution of data retrieval from a source. Has a source reference, start/end timestamps, record counts (retrieved, normalized, errored), and status (success, partial, failed).
- **Raw Record**: The original data as retrieved from a source, stored before normalization. Includes source, retrieval timestamp, and raw payload.
- **Normalized Dataset**: Processed data conforming to the standard schema for its type. Includes standard fields, metadata (source attribution, ingestion timestamp, normalization version), and a unique record ID.
- **Source Connector Configuration**: The settings defining how to connect to and ingest from a data source: type, endpoint, credentials, schedule, field mapping, retry policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Scheduled ingestion runs complete within their configured frequency window for 99% of executions (e.g., a 15-minute schedule completes within 15 minutes).
- **SC-002**: Normalized datasets conform to their declared schema for 100% of published records (no schema violations reach downstream agents).
- **SC-003**: Source connector failures are isolated — a failure in one source does not delay or corrupt ingestion from other sources.
- **SC-004**: A new data source can be added and producing normalized output within 1 hour through configuration only.
- **SC-005**: Raw data is retained and re-processable for at least 90 days.
- **SC-006**: The system supports at least 20 concurrent source connectors without ingestion schedule delays.
- **SC-007**: Operations team is alerted within 15 minutes of a persistent source failure.

## Assumptions

- Source endpoint formats (REST APIs, file drops, etc.) and authentication methods vary by provider; the system supports common patterns (API key, OAuth, basic auth) but custom authentication adapters may be needed for some sources.
- The standard commodity taxonomy for market prices will be defined during the planning phase based on the target deployment region's major crops.
- Satellite data sources provide pre-processed indicators (e.g., NDVI), not raw imagery. Raw image processing is out of scope for Phase 1.
- Government advisories may be semi-structured (PDF, HTML, bulletin text); a basic text extraction and structuring pipeline is in scope, but advanced NLP is not required in Phase 1.
- Geographic coordinate systems are standardized to WGS84 (latitude/longitude); coordinate system conversion from source-specific formats is in scope.

## Clarifications

### Session 2026-03-13

- Q: How should the system handle conflicting data from multiple sources for the same area/time? → A: Keep all sources with source provenance tags; let S04 quality layer and downstream agents handle conflict resolution.
- Q: How should the system handle unexpected source schema changes? → A: Auto-adapt — attempt best-effort field mapping to the new schema; publish with "schema-adapted" flag; alert ops team for connector update.
- Q: How should the system handle source data with no timezone information? → A: Configurable default timezone per source connector; convert to UTC during normalization.
