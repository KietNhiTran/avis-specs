# Feature Specification: Village Identity & Data Governance

**Feature Branch**: `002-village-identity-governance`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S02  
**Input**: User description: "Entity model for villages, farmers, and cooperatives; role-based access control; data ownership enforcement; and data sovereignty compliance"

## Dependencies

- **Depends on**: S01 (Platform Infrastructure & Agent Runtime)
- **Depended on by**: S07 (Village Deployment & Operations), S05 (Agent Orchestration & HITL — village-scoped workflows), S06 (Last-Mile Delivery — village-scoped channels)

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Village Is Registered and Configured on the Platform (Priority: P1)

A platform administrator registers a new village (or council/cooperative) in the system. They provide the village name, geographic location, region, associated crops, active language(s), and the local governance structure. Once registered, the village becomes a first-class entity that other agents and platform features reference for scoping data, configuration, and delivery.

**Why this priority**: The village is the fundamental deployment and governance unit for AVIS. Without village identity, no agent output can be scoped or delivered correctly.

**Independent Test**: Register a test village with name, region, and languages. Verify it appears in the village registry, is queryable by ID, and can be referenced in configuration lookups.

**Acceptance Scenarios**:

1. **Given** a platform administrator provides required village details (name, location, region, language), **When** they submit the registration, **Then** the village is created in the registry with a unique identifier and "active" status.
2. **Given** a registered village, **When** any agent or platform component queries the registry by village ID, **Then** it receives the village profile including name, region, languages, and associated crops.
3. **Given** a village registration with missing mandatory fields, **When** the administrator submits it, **Then** the system rejects the registration with a clear error indicating which fields are missing.
4. **Given** a registered village, **When** the administrator updates village details (e.g., adds a language or changes associated crops), **Then** the changes are reflected immediately and recorded in an audit log.

---

### User Story 2 — Farmers and Cooperatives Are Associated with a Village (Priority: P1)

Farmers and cooperatives are registered under a village. A farmer record includes a name, role (individual farmer, lead farmer, facilitator), crops grown, and language preference. A cooperative record includes name, member count, and the villages it serves. These associations allow agents to scope advisory outputs and aggregation to the right groups.

**Why this priority**: Farmers and cooperatives are the end users of all AVIS intelligence. Without their identity linked to a village, outputs cannot be targeted or access controlled.

**Independent Test**: Register a test village, then register two farmers and one cooperative under it. Query farmers by village — verify both are returned. Query the cooperative — verify its village association.

**Acceptance Scenarios**:

1. **Given** a registered village, **When** an administrator registers a farmer with name, role, crops, and language, **Then** the farmer is created and associated with that village.
2. **Given** a registered village, **When** an administrator registers a cooperative with name and member count, **Then** the cooperative is created and linked to the village.
3. **Given** multiple farmers registered under a village, **When** an agent queries for all farmers in that village, **Then** it receives the complete list with their profiles.
4. **Given** a cooperative that serves multiple villages, **When** the cooperative is queried, **Then** all associated villages are returned.
5. **Given** a farmer registration with a duplicate name in the same village, **When** it is submitted, **Then** the system still creates the record (names are not unique identifiers) and assigns a distinct unique ID.

---

### User Story 3 — Role-Based Access Controls Who Sees What (Priority: P1)

Different users and systems have different levels of access to AVIS data. Farmers see their own data and village-level aggregates. Cooperative administrators see aggregated data for their cooperative's villages. Government stakeholders see regional aggregates. Exporters and traders see market-level aggregates only. No external stakeholder can access individual farmer-level data.

**Why this priority**: Data ownership and access control are constitutional principles (Principle IV). Without RBAC, the system cannot enforce privacy guarantees.

**Independent Test**: Create a village with farmers. Assign roles to a farmer user, a cooperative admin, and a government stakeholder. Query the same dataset from each role — verify each sees only their authorized scope.

**Acceptance Scenarios**:

1. **Given** a farmer user, **When** they access data through the platform, **Then** they see their own records and village-level aggregated insights only.
2. **Given** a cooperative administrator, **When** they access data, **Then** they see aggregated data for all villages their cooperative serves, but not individual farmer-level records from other villages.
3. **Given** a government stakeholder, **When** they access data, **Then** they see region-level aggregated summaries only, with no access to individual farmer or village-level details.
4. **Given** an exporter or trader with read-only access, **When** they access market data, **Then** they see only market-level aggregated price and supply signals, with no farmer, village, or cooperative identifiers exposed.
5. **Given** any external stakeholder, **When** they attempt to access individual farmer data, **Then** the system denies the request and logs the unauthorized access attempt.

---

### User Story 4 — Data Ownership Is Enforced at Village Level (Priority: P2)

All data generated locally (sensor readings, farmer-reported inputs, cooperative decisions) is owned by the village or council entity. Data can be aggregated for external use, but raw local data cannot leave the village's governance scope without explicit consent. The platform tracks data provenance — who produced it, when, and under what governance scope.

**Why this priority**: Village-centric data ownership is a constitutional principle. This story ensures the technical enforcement matches the governance intent.

**Independent Test**: A village generates local data. An external stakeholder requests access to the raw data — verify denial. Request the aggregated view — verify it is provided without individual identifiers.

**Acceptance Scenarios**:

1. **Given** locally generated data (e.g., sensor readings, farmer reports), **When** the data is stored, **Then** it is tagged with the originating village ID, data producer, and timestamp.
2. **Given** raw village-level data, **When** an external stakeholder requests access, **Then** the platform denies access and returns only the aggregated view appropriate for their role.
3. **Given** data aggregated across multiple villages, **When** it is presented to regional or external stakeholders, **Then** individual village and farmer identifiers are removed.
4. **Given** a data access request, **When** it is processed, **Then** an audit entry records who requested what data, when, and whether access was granted or denied.

---

### User Story 5 — Data Sovereignty Rules Are Configured per Country (Priority: P3)

AVIS operates across multiple Asian countries, each with different data sovereignty requirements. The platform allows administrators to configure per-country rules governing where data is stored, whether data can cross borders, and what consent mechanisms are required. Agents and storage layers respect these rules at runtime.

**Why this priority**: Critical for multi-country deployment but requires foundational identity and access infrastructure first.

**Independent Test**: Configure two villages in different countries with different sovereignty rules. Store data for each. Verify that data for each village is stored in the configured location and cross-border queries are handled according to the rules.

**Acceptance Scenarios**:

1. **Given** a country with a data residency requirement, **When** data for villages in that country is stored, **Then** it is persisted in a storage location compliant with that country's rules.
2. **Given** a cross-border data query (e.g., a regional report spanning two countries), **When** one country prohibits data export, **Then** that country's data is excluded from the cross-border result and the requestor is notified of the restriction.
3. **Given** a new country is added to the deployment, **When** the administrator configures its sovereignty rules, **Then** all subsequent data operations for that country's villages comply automatically.
4. **Given** sovereignty rules change for an existing country, **When** the administrator updates the configuration, **Then** the change is recorded in the audit log and takes effect for new data operations.

---

### Edge Cases

- ~~What happens when a farmer moves from one village to another — is their historical data migrated or retained at the original village?~~ → Resolved: Data stays at original village; farmer re-registers in the new village with a fresh record.
- ~~How does the system handle a cooperative that spans villages in different countries with conflicting sovereignty rules?~~ → Resolved: Not applicable — cooperatives operate within a single country boundary.
- ~~What happens when a village is deactivated — is its data archived, deleted, or frozen?~~ → Resolved: Data is frozen (read-only), retained indefinitely for audit and lineage queries. No new writes.
- How does the system behave when sovereignty rules conflict with a regional aggregation request?
- What happens when an administrator attempts to assign a role that does not exist in the system?

## Requirements *(mandatory)*

### Functional Requirements

**Village Identity**
- **FR-001**: The platform MUST maintain a village registry where each village has a unique identifier, name, geographic location, region, associated crops, active languages, and governance structure.
- **FR-002**: Villages MUST support lifecycle states: active (fully operational), suspended (temporarily inactive, no new data/advisories but data is retained and editable), and archived (read-only, all data frozen, no new writes, retained indefinitely for audit and lineage).
- **FR-003**: Village profile updates MUST be recorded in an audit log with actor identity, timestamp, old value, and new value.
- **FR-004**: The platform MUST support querying villages by region, country, or status.

**Farmer & Cooperative Identity**
- **FR-005**: Farmers MUST be registered under a village with a unique platform-assigned ID, name, role (individual farmer, lead farmer, facilitator), crops grown, and language preference.
- **FR-005a**: The platform MUST use phone number (when available) as a deduplication key to detect potential duplicate farmer registrations. Potential duplicates MUST be flagged for facilitator review but MUST NOT block registration.
- **FR-006**: Cooperatives MUST be registered with a unique ID, name, member count, and associations to one or more villages.
- **FR-007**: The platform MUST support querying all farmers or cooperatives associated with a given village.
- **FR-007a**: When a farmer moves to a different village, a new farmer record MUST be created in the destination village. Historical data MUST remain with the originating village and is not migrated or copied, respecting village-level data ownership.

**Role-Based Access Control**
- **FR-008**: The platform MUST define and enforce the following access roles: farmer, cooperative administrator, village facilitator, government stakeholder, exporter/trader, platform administrator.
- **FR-009**: Each role MUST have a defined data access scope specifying what entity levels (own data, village aggregate, cooperative aggregate, regional aggregate, market aggregate) they can access.
- **FR-010**: Individual farmer-level data MUST NOT be accessible to government stakeholders, exporters, or traders under any role configuration.
- **FR-011**: Data access requests outside a user's authorized scope MUST be denied and logged as a security event.

**Data Ownership & Provenance**
- **FR-012**: All locally generated data MUST be tagged with the originating village ID, data producer identity, and timestamp at the point of creation.
- **FR-013**: Raw village-level data MUST NOT be exposed to stakeholders outside the village's governance scope without explicit aggregation.
- **FR-013a**: External-facing aggregated views (regional, market) MUST NOT be generated unless the aggregation includes data from a minimum of 5 villages, to ensure meaningful anonymity.
- **FR-014**: The platform MUST maintain a data access audit log recording: requestor, requested data scope, timestamp, and access decision (granted/denied).

**Data Sovereignty**
- **FR-015**: The platform MUST support per-country data sovereignty configuration specifying: storage location requirements, cross-border data transfer rules, and consent mechanisms.
- **FR-016**: Data storage operations MUST comply with the sovereignty rules configured for the data's originating country.
- **FR-017**: Cross-border data queries MUST respect per-country transfer restrictions and exclude restricted data with a notification to the requestor.
- **FR-018**: Sovereignty rule changes MUST be audited and take effect for all new data operations without retroactively moving existing data.

### Key Entities

- **Village**: The core deployment and governance unit. Has a unique ID, name, location, region, country, associated crops, active languages, governance structure, and lifecycle state.
- **Farmer**: An individual registered under a village. Has a unique platform ID, name, role, crops grown, language preference, and village association.
- **Cooperative**: An organization serving one or more villages. Has a unique ID, name, member count, and village associations.
- **Access Role**: A named permission set defining what data scope a user or system can access (own data, village, cooperative, regional, market levels).
- **Data Provenance Record**: Metadata attached to every locally generated data point: originating village, data producer, timestamp, and governance scope.
- **Sovereignty Rule**: A per-country configuration defining storage location, cross-border transfer permissions, and consent requirements.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new village can be registered and ready for agent deployment within 15 minutes.
- **SC-002**: 100% of data access requests are evaluated against RBAC rules — no unauthenticated or unscoped access is permitted.
- **SC-003**: Individual farmer data is never exposed to external stakeholders (government, exporters, traders) in any query result.
- **SC-004**: Data provenance metadata (village, producer, timestamp) is present on 100% of locally generated data records.
- **SC-005**: Sovereignty rule compliance is verifiable through audit logs — every cross-border data decision is recorded.
- **SC-006**: An auditor can trace any data access event (who, what, when, decision) within 10 minutes using the audit log.
- **SC-007**: The village registry supports at least 500 villages across multiple regions without query performance degradation.

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Farmer identity in Phase 1 is a platform-managed record; integration with national identity systems (Aadhaar, etc.) is deferred to Phase 2.
- Consent mechanisms for data sharing are tracked as configuration flags in Phase 1; a full consent management UI is deferred.
- Data sovereignty rules are configured manually by platform administrators; automated compliance detection based on storage provider metadata is a Phase 2 enhancement.
- The "individual farmer data" protection (FR-010) applies to queryable data; anonymized and aggregated statistical outputs are not considered individual data.
- Village geographic location is captured as coordinates and administrative region name; GIS polygon boundaries are not required in Phase 1.
- Cooperatives operate within a single country boundary; cross-country cooperatives are not a supported scenario.

## Clarifications

### Session 2026-03-13

- Q: What happens to a farmer's data when they move to a different village? → A: Data stays at the original village (respects village data ownership); farmer re-registers in the new village with a new record.
- Q: What happens to a village's data when it is archived? → A: Data is frozen (read-only), retained indefinitely for audit and lineage queries. No new writes or advisories.
- Q: Do cooperatives span multiple countries? → A: No — cooperatives operate within a single country boundary. Cross-country sovereignty conflicts are not applicable.
- Q: How should the platform prevent duplicate farmer registrations? → A: Use phone number (when available) as a deduplication key; flag potential duplicates for facilitator review but don't block registration.
- Q: What is the minimum aggregation threshold for external data views? → A: Minimum 5 villages before data can be aggregated for external stakeholders (government, traders), ensuring meaningful anonymity.

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
