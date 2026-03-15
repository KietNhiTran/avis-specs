# Feature Specification: Last-Mile Delivery Channels

**Feature Branch**: `006-last-mile-delivery`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S06  
**Input**: User description: "Voice script generation, SMS formatting, dashboard cards, noticeboard rendering, and multilingual output adaptation for last-mile farmer delivery"

## Dependencies

- **Depends on**: S05 (Agent Orchestration & HITL)
- **Depended on by**: S08 (Climate Risk), S09 (Agronomic Advisory), S10 (Market Intelligence)

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Advisory Is Delivered as a Voice Message in Local Language (Priority: P1)

A farmer receives a climate alert or agronomic advisory as a voice message in their local language. The orchestration layer sends an approved advisory to the delivery system, which generates a voice script in the farmer's preferred language, converts it to audio, and delivers it through the configured voice channel (IVR call, voice message to shared phone, or community loudspeaker system).

**Why this priority**: Voice-first delivery is the primary channel for last-mile farmers without smartphones or digital literacy (Constitution Principle I). It is the most critical delivery mechanism.

**Independent Test**: Send a test advisory in English. Configure a village with a local language preference. Verify the system generates a voice script in the local language, produces audio output, and logs the delivery attempt.

**Acceptance Scenarios**:

1. **Given** an approved advisory from the orchestration layer, **When** it is routed for voice delivery, **Then** the system generates a voice script in the target farmer's or village's preferred language.
2. **Given** a voice script, **When** audio generation runs, **Then** an audio file is produced that is clear, natural-sounding, and under 2 minutes in length.
3. **Given** an audio advisory, **When** delivery is attempted to the configured voice channel, **Then** a delivery record is created with status (delivered, failed, pending) and timestamp.
4. **Given** a delivery failure (e.g., phone unreachable), **When** the failure is detected, **Then** the system retries according to the configured retry policy and logs each attempt.

---

### User Story 2 — Advisory Is Delivered as an SMS Alert (Priority: P1)

A farmer or facilitator receives a short advisory as an SMS message. The delivery system formats the advisory into a concise text message respecting SMS length limits, translates it to the recipient's language, and sends it to the configured phone number(s).

**Why this priority**: SMS is the secondary channel for farmers with basic phones — no smartphone or internet required. Together with voice, it provides the core last-mile reach.

**Independent Test**: Send a test advisory. Verify the system formats it to SMS length, translates to the target language, and logs the delivery.

**Acceptance Scenarios**:

1. **Given** an approved advisory, **When** it is routed for SMS delivery, **Then** the system formats the content to fit within SMS character limits (160 characters for single SMS, with multi-part support if needed).
2. **Given** an advisory in English, **When** the target recipient's language differs, **Then** the system translates the message to the target language before sending.
3. **Given** a formatted SMS, **When** delivery is attempted, **Then** a delivery record is created with status, recipient identifier, and timestamp.
4. **Given** a delivery failure, **When** detected, **Then** the system retries and logs the failure reason.

---

### User Story 3 — Advisory Appears on the Village Dashboard (Priority: P2)

A village facilitator or cooperative administrator views advisories on a shared dashboard. The delivery system formats the advisory as a structured dashboard card with a title, summary, severity indicator, source attribution, and timestamp. Cards are organized by recency and severity.

**Why this priority**: The dashboard serves facilitators and cooperative leads who mediate between the platform and farmers. It is the primary interface for literate intermediaries.

**Independent Test**: Send a test advisory. Verify a dashboard card is created with the correct structure and appears in the village's dashboard feed sorted by recency.

**Acceptance Scenarios**:

1. **Given** an approved advisory, **When** it is routed for dashboard delivery, **Then** a structured dashboard card is created with: title, summary, severity, source agent, quality confidence, and timestamp.
2. **Given** multiple advisories for a village, **When** the facilitator views the dashboard, **Then** cards are sorted by severity (critical first) then recency.
3. **Given** a dashboard card, **When** a facilitator selects it, **Then** they see the full advisory details including any data quality notes and recommended actions.
4. **Given** an advisory in a language different from the facilitator's preference, **When** displayed, **Then** the dashboard shows it in the facilitator's configured language.

---

### User Story 4 — Advisory Is Formatted for Village Noticeboard (Priority: P3)

In villages where shared physical or digital noticeboards are used, the delivery system formats advisories as printable or display-ready notices. These include large text, simple icons for weather/severity, and minimal jargon for low-literacy audiences.

**Why this priority**: Noticeboards reach the most excluded farmers — those without any phone. Important for inclusion but lower frequency than voice/SMS.

**Independent Test**: Send a test advisory. Verify a noticeboard-format output is generated with large text, icons, and no technical jargon.

**Acceptance Scenarios**:

1. **Given** an approved advisory, **When** it is routed for noticeboard delivery, **Then** a formatted notice is generated with large text, simple weather/severity icons, and easy-to-understand language.
2. **Given** a noticeboard notice, **When** it includes numeric data (prices, temperatures), **Then** values are presented with local units and simple contextual descriptions (e.g., "much hotter than normal").
3. **Given** a noticeboard output, **When** a facilitator accesses it, **Then** it is available in a format suitable for printing or display on a shared screen.

---

### User Story 5 — Delivery Channel Preference Is Configurable per Village (Priority: P2)

Different villages use different delivery channels. One village may rely primarily on voice calls, another on SMS, another on dashboards. A platform administrator configures which channels are active for each village and the priority order for delivery. The delivery system respects these preferences when routing advisories.

**Why this priority**: Villages have diverse infrastructure — forcing a single channel breaks inclusion. Configurability is essential for multi-village deployment.

**Independent Test**: Configure a test village with SMS as primary and voice as fallback. Send an advisory. Verify SMS is attempted first, and voice is attempted only if SMS fails.

**Acceptance Scenarios**:

1. **Given** a village with configured delivery channels and priority order, **When** an advisory is routed for delivery, **Then** the system delivers through the primary channel first.
2. **Given** a primary channel delivery failure, **When** fallback channels are configured, **Then** the system attempts the next channel in priority order.
3. **Given** a channel that is not configured for a village, **When** delivery is attempted, **Then** that channel is skipped.
4. **Given** a village's channel configuration is updated, **When** the next advisory is delivered, **Then** the updated preferences are used.

---

### Edge Cases

- What happens when translation is unavailable for a specific language — is the advisory delivered in the fallback language or held?
- How does the system handle voice delivery to villages with no phone coverage at all?
- What happens when the SMS gateway is down for an extended period?
- ~~How does the system manage delivery to a village that has no channels configured?~~ → Resolved: Log failure, alert ops, retain advisory for delivery once channels are configured. No silent drops.
- What happens when an advisory is too complex to fit any single delivery format well?

## Requirements *(mandatory)*

### Functional Requirements

**Voice Delivery**
- **FR-001**: The system MUST generate voice scripts from advisory content in the target language.
- **FR-002**: Voice scripts MUST be converted to audio suitable for phone delivery (IVR, voice message, or community speaker).
- **FR-003**: Voice messages MUST be under 2 minutes in duration per advisory.
- **FR-004**: Voice delivery failures MUST trigger retries according to a configurable retry policy.

**SMS Delivery**
- **FR-005**: The system MUST format advisory content to fit within SMS character limits with multi-part support.
- **FR-006**: SMS content MUST be translated to the recipient's configured language before sending.
- **FR-007**: SMS delivery MUST log status (delivered, failed, pending), recipient identifier, and timestamp.

**Dashboard Delivery**
- **FR-008**: Advisories MUST be formatted as structured dashboard cards with: title, summary, severity, source agent, quality confidence, and timestamp.
- **FR-009**: Dashboard cards MUST be sortable by severity and recency.
- **FR-010**: Dashboard content MUST be displayed in the viewer's configured language.

**Noticeboard Delivery**
- **FR-011**: Advisories MUST be formatted as printable/displayable notices with large text, simple icons, and low-jargon language.
- **FR-012**: Numeric data in noticeboard outputs MUST include local units and simple contextual descriptions.

**Multilingual Support**
- **FR-013**: The system MUST support translation of advisory content into languages configured for each village.
- **FR-014**: When translation for a specific language is unavailable, the system MUST deliver in a configurable fallback language and flag the output as "fallback language."
- **FR-015**: The system MUST support South and Southeast Asian languages relevant to the deployment region.

**Channel Configuration**
- **FR-016**: Delivery channels MUST be configurable per village with a defined priority order.
- **FR-017**: When the primary channel fails, the system MUST attempt fallback channels in priority order.
- **FR-018**: Channel configuration changes MUST take effect for the next delivery without system restart.

**Delivery Tracking**
- **FR-019**: Every delivery attempt MUST be logged with: advisory reference, channel, recipient, status, timestamp, and retry count.
- **FR-020**: Persistent delivery failures (all channels exhausted) MUST raise an alert for the operations team.
- **FR-020a**: When an advisory targets a village with no delivery channels configured, the system MUST log the delivery failure, alert the operations team, and retain the advisory for delivery once channels are configured. Advisories MUST NOT be silently dropped.

### Key Entities

- **Delivery Channel**: A configured communication method for a village (voice, SMS, dashboard, noticeboard). Has a type, priority, configuration details, and status.
- **Delivery Record**: A log entry for each delivery attempt. Includes advisory reference, channel type, recipient, status, timestamp, and retry count.
- **Voice Script**: Advisory content formatted as spoken text in the target language, with audio output.
- **Dashboard Card**: A structured advisory display unit with title, summary, severity, source, confidence, and timestamp.
- **Noticeboard Notice**: A print/display-ready formatted advisory with large text, icons, and simplified language.
- **Language Configuration**: Per-village language preferences with primary and fallback language settings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of advisory deliveries reach farmers through at least one channel within 30 minutes of human review approval.
- **SC-002**: Voice messages are under 2 minutes in duration for 100% of standard advisories.
- **SC-003**: SMS messages are correctly formatted (within character limits) for 100% of deliveries.
- **SC-004**: Multilingual translation is available for at least 3 South/Southeast Asian languages at launch.
- **SC-005**: Channel fallback executes automatically — zero advisories are lost due to single-channel failure when fallbacks are configured.
- **SC-006**: Every delivery attempt is logged with full traceability (advisory, channel, recipient, status, timestamp).
- **SC-007**: Dashboard cards are accessible within 5 seconds of advisory approval for facilitators viewing the village dashboard.

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- Voice audio generation uses text-to-speech services; the specific provider will be selected during planning. Pre-recorded voice is not required for Phase 1.
- SMS delivery relies on an external SMS gateway; gateway selection and integration are planning-phase decisions.
- The dashboard is a web-based interface accessible on shared devices (tablets, computers at cooperative offices); native mobile app is Phase 2.
- Noticeboard output format in Phase 1 is a printable document (PDF or similar); integration with digital noticeboard hardware is Phase 2.
- Translation quality for local languages depends on available language models; human review of translations is encouraged but not enforced by the system in Phase 1.

## Clarifications

### Session 2026-03-13

- Q: What should happen when an advisory targets a village with no delivery channels configured? → A: Log failure, alert ops, retain advisory for delivery once channels are configured. No silent drops.

### Session 2026-03-15

- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass + observable in Application Insights. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Defined in S01 spec and constitution v1.2.0.
