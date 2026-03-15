# Feature Specification: Platform Infrastructure & Agent Runtime

**Feature Branch**: `001-platform-infra-runtime`  
**Created**: 2026-03-13  
**Status**: Draft  
**Spec ID**: S01  
**Input**: User description: "Shared compute environment, inter-agent messaging, storage, configuration management, security baseline, and observability for all AVIS agents"

## Dependencies

- **Depends on**: None (root dependency — all other specs depend on this)
- **Depended on by**: S02, S03, S04, S05, S06, S07, S08, S09, S10, S11, S12

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Agent Developer Deploys a New Agent (Priority: P1)

An agent developer builds a new AVIS agent (e.g., Climate Risk Agent) and needs to deploy it into the shared platform. The developer registers the agent with the runtime, declares its input/output data contracts, and the platform allocates resources, connects the agent to the messaging layer, and makes it discoverable by other agents and the orchestration layer.

**Why this priority**: Without agent deployment capability, no other spec can deliver a running agent. This is the foundational enabler.

**Independent Test**: Deploy a minimal "echo" agent that receives a test message and responds. Verify it appears in the agent registry, receives messages, and publishes output.

**Acceptance Scenarios**:

1. **Given** a packaged agent with a declared data contract, **When** the developer registers it with the platform, **Then** the agent is assigned compute resources and appears in the agent registry as "active."
2. **Given** a registered agent, **When** another agent or the orchestration layer sends a message to it, **Then** the agent receives the message within the platform's defined latency threshold.
3. **Given** a registered agent, **When** the agent publishes output, **Then** the output is available on the messaging layer for any subscribed consumer.
4. **Given** an agent whose data contract is incompatible with the current schema version, **When** the developer attempts to register it, **Then** the platform rejects registration with a clear validation error describing the mismatch.

---

### User Story 2 — Agents Exchange Messages Through the Platform (Priority: P1)

Two or more agents need to communicate during a workflow (e.g., Data Aggregation Agent publishes a normalized dataset, Climate Risk Agent consumes it). The platform provides a shared messaging layer that routes messages according to declared subscriptions without agents needing to know each other's location or implementation.

**Why this priority**: Inter-agent communication is the core reason this platform exists. Without it, agents are isolated processes with no collaboration.

**Independent Test**: Deploy two test agents — a publisher and a subscriber. Publisher emits a message; verify the subscriber receives it with correct payload and metadata.

**Acceptance Scenarios**:

1. **Given** Agent A publishes a message to a declared topic, **When** Agent B is subscribed to that topic, **Then** Agent B receives the message with the original payload intact.
2. **Given** Agent A publishes a message, **When** no agents are subscribed to that topic, **Then** the message is persisted for a configurable retention period and delivered when a subscriber connects.
3. **Given** a message is in transit, **When** the consuming agent is temporarily unavailable, **Then** the platform retries delivery according to a configurable retry policy and the message is not lost.
4. **Given** a high volume of concurrent messages, **When** multiple agents publish and consume simultaneously, **Then** message ordering within a single topic partition is preserved and no messages are dropped.

---

### User Story 3 — Operations Team Monitors Platform Health (Priority: P2)

The operations team needs visibility into the health and performance of the platform, its agents, and the messaging layer. They access a health dashboard that shows agent status, message throughput, error rates, resource utilization, and alerting for anomalies.

**Why this priority**: Without observability, issues in production are invisible until they cause downstream failures for farmers.

**Independent Test**: Deploy two agents that exchange messages. Verify that the health dashboard shows both agents as active, displays message throughput, and triggers an alert when one agent is stopped.

**Acceptance Scenarios**:

1. **Given** agents are running on the platform, **When** the operations team views the health dashboard, **Then** they see each agent's status (active/inactive/error), uptime, and resource utilization.
2. **Given** agents are exchanging messages, **When** the operations team views messaging metrics, **Then** they see throughput (messages/second), queue depth, and consumer lag per topic.
3. **Given** an agent enters an error state or becomes unresponsive, **When** the anomaly exceeds a configurable threshold, **Then** the platform raises an alert visible to the operations team within 5 minutes.
4. **Given** an error occurs in any platform component, **When** the operations team investigates, **Then** structured logs with correlation IDs allow them to trace the error across agents and messaging.

---

### User Story 4 — Platform Administrator Manages Village Configuration (Priority: P2)

A platform administrator needs to configure per-village and per-region settings (e.g., which agents are active for a given village, regional data source endpoints, language preferences). The platform provides a configuration layer that agents can query at runtime, with changes taking effect without requiring agent redeployment.

**Why this priority**: AVIS is deployed across diverse villages with different needs. Without runtime configuration, every change requires redeployment.

**Independent Test**: Set a configuration value for a test village. Deploy a test agent that reads the configuration. Change the value and verify the agent picks up the new value without restart.

**Acceptance Scenarios**:

1. **Given** a village configuration entry exists, **When** an agent queries the configuration for that village, **Then** the agent receives the correct value.
2. **Given** a platform administrator updates a configuration value, **When** a running agent next queries the configuration, **Then** it receives the updated value without requiring restart or redeployment.
3. **Given** a configuration key is not set for a specific village, **When** an agent queries it, **Then** the platform returns a region-level or system-level default.
4. **Given** configuration changes, **When** they are applied, **Then** an audit log records who changed what, when, and the previous value.

---

### User Story 5 — Platform Enforces Security Baseline (Priority: P3)

The platform enforces baseline security for all communication and data at rest. Agent-to-agent messages are encrypted in transit. Stored data is encrypted at rest. Agents authenticate to the platform before being allowed to publish or consume messages. Access is scoped so agents can only interact with topics they are authorized for.

**Why this priority**: Security is essential but becomes testable only after messaging and deployment infrastructure exist.

**Independent Test**: Deploy an agent with valid credentials — verify it can publish/consume. Deploy an agent with invalid credentials — verify it is rejected. Inspect a message in transit and verify it is encrypted.

**Acceptance Scenarios**:

1. **Given** an agent with valid credentials, **When** it connects to the platform, **Then** it is authenticated and authorized to access its declared topics only.
2. **Given** an agent without valid credentials, **When** it attempts to connect, **Then** the platform rejects the connection with a clear authentication error.
3. **Given** two agents communicating, **When** a message is transmitted between them, **Then** the message payload is encrypted in transit.
4. **Given** data stored by the platform (messages, configuration, logs), **When** it is persisted to storage, **Then** it is encrypted at rest.
5. **Given** an agent attempts to publish or subscribe to a topic it is not authorized for, **When** the request is made, **Then** the platform denies the request and logs the unauthorized attempt.

---

### Edge Cases

- What happens when the platform runs out of compute resources for new agent registrations?
- ~~How does the system behave when the messaging layer is unavailable but agents are still running?~~ → Resolved: Agents fail fast (error state + alert). *Future enhancement: local message queuing with retry on recovery.*
- What happens when two agents register with conflicting data contract versions for the same topic?
- How does the platform handle a sudden spike in message volume that exceeds normal throughput?
- What happens when configuration storage becomes temporarily unreachable?
- How does the system recover after a full platform restart — are agent registrations and subscriptions restored?

## Requirements *(mandatory)*

### Functional Requirements

**Agent Lifecycle**
- **FR-001**: The platform MUST provide an agent registry based on the A2A (Agent-to-Agent) protocol where each agent publishes an Agent Card declaring its unique identifier, version, capabilities, supported input/output schemas, and endpoint.
- **FR-002**: The platform MUST support runtime contract discovery via A2A — consuming agents query the registry to discover available Agent Cards and negotiate schema compatibility before establishing communication.
- **FR-003**: The platform MUST allocate compute resources to registered agents and track their lifecycle state (starting, active, inactive, error, stopped).
- **FR-003a**: Each agent MUST run in its own container with enforced resource limits (CPU, memory), providing fault isolation, security boundaries, and independent lifecycle management.
- **FR-004**: The platform MUST support deploying, updating, and removing agents without requiring a full platform restart.

**Inter-Agent Messaging**
- **FR-005**: The platform MUST provide a topic-based publish/subscribe messaging layer for inter-agent communication.
- **FR-006**: Messages MUST include a standard envelope containing: source agent ID, timestamp, correlation ID, schema version, and payload.
- **FR-007**: The messaging layer MUST guarantee at-least-once delivery with configurable retry policy for transient consumer failures.
- **FR-008**: The messaging layer MUST preserve message ordering within a single topic partition.
- **FR-009**: Undelivered messages MUST be retained for a configurable retention period (default: 72 hours).
- **FR-009a**: Each topic queue MUST have a configurable maximum size limit. The platform MUST alert the operations team when queue utilization reaches 80% and MUST NOT drop messages until the hard limit is reached.
- **FR-009b**: When the messaging layer becomes unavailable, agents MUST immediately transition to error state, raise an alert to the operations team, and cease processing until messaging is restored.

**Configuration Management**
- **FR-010**: The platform MUST provide a hierarchical configuration system with three levels: system-wide defaults, region-level overrides, and village-level overrides.
- **FR-011**: Configuration changes MUST take effect at runtime without requiring agent redeployment or restart.
- **FR-012**: All configuration changes MUST be recorded in an audit log with timestamp, actor identity, old value, and new value.

**Observability**
- **FR-013**: The platform MUST expose health status for each registered agent (active, inactive, error) and the messaging layer.
- **FR-014**: The platform MUST collect and expose metrics: message throughput, queue depth, consumer lag, agent resource utilization, and error rates.
- **FR-015**: The platform MUST produce structured logs with correlation IDs that enable tracing a request across multiple agents.
- **FR-016**: The platform MUST support configurable alerting rules that notify the operations team when metrics exceed defined thresholds.

**Security**
- **FR-017**: Agents MUST authenticate to the platform using Azure Entra ID Managed Identity. System-assigned Managed Identity MUST be used for all Container Apps. No API keys, connection strings, or shared secrets are permitted in agent code or configuration files — all credentials MUST be obtained via Managed Identity at runtime.
- **FR-017a**: Agent-to-agent authentication MUST use Entra ID OAuth 2.0 client credentials flow. Each agent's Managed Identity obtains tokens scoped to the target agent's audience.
- **FR-018**: The platform MUST enforce topic-level authorization — agents can only access topics declared in their registration. Authorization MUST be enforced via Azure RBAC role assignments tied to each agent's Managed Identity.
- **FR-019**: All inter-agent messages MUST be encrypted in transit using TLS 1.2 or higher. Container Apps internal communication MUST use mutual TLS (mTLS).
- **FR-020**: All persisted data (messages, configuration, logs) MUST be encrypted at rest.
- **FR-021**: Failed authentication and unauthorized access attempts MUST be logged as security events.
- **FR-021a**: All secrets (third-party API keys, certificates, connection strings for external systems) MUST be stored in Azure Key Vault. Agents access Key Vault secrets via their Managed Identity with RBAC — no access policies based on shared keys.
- **FR-021b**: The platform MUST enforce network isolation: all platform services (Service Bus, Key Vault, AI services, App Configuration, Fabric OneLake) MUST be deployed within a Virtual Network (VNet) and accessible only via Private Endpoints. Public network access to platform services MUST be disabled in production.
- **FR-021c**: Azure AI Content Safety MUST be applied to filter AI agent input and output. The platform MUST filter for hate speech, violence, sexual content, and self-harm categories. When harmful content is detected, the message MUST be blocked from delivery, logged as a security event with the detected category, and an alert raised to the operations team.

**Data Storage**
- **FR-022**: The platform MUST provide a shared storage layer for normalized datasets produced and consumed by agents.
- **FR-023**: Stored datasets MUST be versioned and associated with the producing agent and timestamp.

**Reliability**
- **FR-024**: Each agent MUST expose a health probe endpoint that returns the agent's readiness and liveness status. The platform MUST poll health probes at a configurable interval (default: 30 seconds) and transition unresponsive agents to error state.
- **FR-025**: Inter-agent message delivery MUST use an exponential backoff retry policy with jitter: initial delay 1 second, maximum 3 retries, maximum delay 30 seconds. After all retries are exhausted, the message MUST be routed to a dead-letter queue.
- **FR-026**: The platform MUST implement a circuit breaker for agent-to-agent synchronous calls: after 5 consecutive failures to a target agent, the circuit opens for a configurable cool-down period (default: 60 seconds). During cool-down, calls fail fast without attempting delivery. After cool-down, a single probe request tests recovery before closing the circuit.
- **FR-027**: Azure Container Apps MUST be deployed with zone redundancy enabled to survive single availability zone failures.
- **FR-028**: Azure Service Bus MUST be configured with a dead-letter queue for each topic subscription. Dead-lettered messages MUST be retained for a configurable period (default: 14 days) and monitored via alerting rules.
- **FR-029**: The platform MUST define Recovery Point Objective (RPO) of less than 1 hour and Recovery Time Objective (RTO) of less than 15 minutes for single-region disaster recovery.

**Operational Excellence**
- **FR-030**: All platform infrastructure MUST be defined as Infrastructure as Code using Bicep modules. Each Azure resource type (Container Apps Environment, Service Bus, App Configuration, Fabric workspace, Monitor, ACR) MUST have a dedicated Bicep module.
- **FR-031**: The platform MUST use GitHub Actions workflows for automated contract validation — all OpenAPI and JSON Schema definitions MUST be validated on every pull request.
- **FR-032**: All agents and platform services MUST be instrumented with Application Insights for distributed tracing, using OpenTelemetry SDK and W3C traceparent propagation.
- **FR-033**: All platform components MUST produce structured logs (JSON format) with correlation ID propagation across agent hops.
- **FR-034**: The platform MUST define alerting rules for: agent health state changes, message queue depth exceeding thresholds, delivery failure rates, dead-letter queue growth, and resource utilization exceeding limits.

**CI/CD Deployment Pipeline**
- **FR-035**: The platform MUST provide a GitHub Actions CI/CD pipeline that builds container images from agent Dockerfiles, pushes them to Azure Container Registry (ACR), and deploys them to Azure Container Apps (ACA). The pipeline MUST authenticate to Azure using the CI/CD Managed Identity (ci-identity) defined in the platform infrastructure.
- **FR-036**: The CI/CD pipeline MUST run automated tests (unit, contract, integration) as a quality gate before deployment — a failing test suite MUST block the deployment.
- **FR-037**: The CI/CD pipeline MUST execute post-deployment smoke tests that verify the deployed agent is healthy (health probe responds), registered in the agent registry, and reachable via the messaging layer. A failed smoke test MUST trigger an automatic rollback to the previous container image revision.
- **FR-038**: The CI/CD pipeline MUST support environment promotion with at least two stages: a non-production environment (dev/staging) for validation and a production environment for live traffic. Promotion from non-production to production MUST require explicit approval.
- **FR-039**: Every pipeline run MUST be logged with: trigger (commit SHA, branch, actor), build result, test results, deployed image tag, target environment, and deployment outcome (success/rollback). Pipeline logs MUST be retained for at least 90 days.

### Key Entities

- **Agent**: A deployable unit of intelligence with a unique ID, version, A2A Agent Card (capabilities, input/output schemas, endpoint), lifecycle state, and resource allocation. Each agent performs a single defined role.
- **Agent Card**: An A2A protocol artifact published by each agent describing its capabilities, supported input/output schemas, version, and endpoint. Used by other agents for discovery and compatibility negotiation at runtime.
- **Data Contract**: A versioned schema defining the structure of messages an agent produces or consumes. Declared within the agent's A2A Agent Card and validated through runtime discovery.
- **Topic**: A named channel on the messaging layer. Agents publish to and subscribe from topics. Topics have configurable retention and partitioning.
- **Message**: A unit of inter-agent communication containing a standard envelope (source, timestamp, correlation ID, schema version) and a payload conforming to a data contract.
- **Configuration Entry**: A key-value setting scoped to system, region, or village level. Supports hierarchical override (village > region > system).
- **Agent Registry**: The A2A-compliant catalog of all registered agents and their Agent Cards, enabling runtime discovery of capabilities, contracts, and topic authorizations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new agent can be registered, deployed, and exchanging messages within 30 minutes of packaging.
- **SC-002**: Inter-agent message delivery succeeds with 99.9% reliability under normal operating conditions.
- **SC-003**: Message delivery latency (publish to consumer receipt) stays below 5 seconds for 95% of messages.
- **SC-004**: The operations team can identify the root cause of an agent failure within 15 minutes using platform observability tools.
- **SC-005**: Configuration changes take effect for running agents within 60 seconds without restart.
- **SC-006**: The platform supports at least 10 concurrently running agents without performance degradation.
- **SC-007**: Zero successful unauthorized topic access attempts (100% enforcement of topic-level authorization).
- **SC-008**: Platform recovers from a full restart with all agent registrations and subscriptions restored within 10 minutes.
- **SC-009**: The platform MUST maintain 99.9% uptime (~8.7 hours maximum downtime per year), achieved via single-region deployment with redundancy.
- **SC-010**: The CI/CD pipeline completes a full cycle (build → test → deploy → smoke test) within 15 minutes for a single agent.

## Definition of Done

A feature or user story is **DONE** when ALL of the following are satisfied:

1. **Code merged**: All implementation code is reviewed, approved, and merged to the target branch.
2. **Tests pass**: Unit, contract, and integration tests all pass in the CI pipeline with no regressions.
3. **Deployed**: The artifact is deployed to the target environment (dev/staging or production) via the CI/CD pipeline — manual deployment does not satisfy this criterion.
4. **Smoke tested**: Post-deployment smoke tests confirm the deployed component is healthy, registered, and operational.
5. **Observable**: The deployed component emits structured logs, metrics, and traces visible in Application Insights.

This Definition of Done applies to all specs (S01–S12). A user story that is coded and tested locally but not deployed and verified in a running environment is NOT done.

## Assumptions

- The platform targets Azure cloud for hosting per Constitution Principle VIII (Azure-First Platform Strategy). Azure PaaS and SaaS services MUST be preferred; specific Azure services will be selected during the planning phase.
- Agent packaging format and container runtime will be determined during planning, preferring Azure-managed container services (e.g., Azure Container Apps, AKS) over self-managed alternatives per Principle VIII.
- The 10-agent concurrency target (SC-006) reflects the known agent count from the AVIS roadmap (7 domain agents + orchestration + potential test/staging agents).
- Village-level configuration assumes the Village Identity model from S02 is available; until S02 is built, system-level and region-level configuration are sufficient.
- Data sovereignty requirements (per-country storage) are addressed in detail by S02 (Village Identity & Data Governance); this spec provides the storage layer hooks but defers policy enforcement to S02.

## Clarifications

### Session 2026-03-13

- Q: What is the target platform availability SLA? → A: 99.9% uptime (single-region with redundancy)
- Q: What isolation model should agents use? → A: Container-per-agent with enforced resource limits
- Q: What should happen when a consumer agent cannot keep up with message volume? → A: Buffer with configurable queue size limit + alert ops at 80% capacity. *Future enhancement: adopt auto-scaling of consumer instances to match incoming volume.*
- Q: What contract versioning/discovery strategy should agents use? → A: A2A (Agent-to-Agent) protocol — agents publish Agent Cards for runtime discovery and capability negotiation; schema compatibility is resolved through the A2A discovery mechanism rather than static registration-time validation.
- Q: What should agents do when the messaging layer becomes unavailable? → A: Fail fast — immediately enter error state and alert ops team. *Future enhancement: local queuing with automatic retry on messaging recovery.*

### Session 2026-03-15

- Q: Where should the CI/CD deployment pipeline be specified? → A: In S01 (Platform Infrastructure & Agent Runtime). S01 owns the foundational infrastructure (ACR, ACA, Bicep IaC, contract validation CI) and all agents depend on it. S07 (Village Deployment & Operations) consumes the pipeline for village-level operational deployment (canary, rollback) but does not define the build-deploy-test pipeline itself. Added FR-035–FR-039 to S01.
- Q: What is the Definition of Done for user stories? → A: DONE = code merged + deployed to target environment via CI/CD pipeline + post-deployment smoke tests pass. Manual deployment does not satisfy DoD. This applies to all specs (S01–S12). Added Definition of Done section to S01 spec.
