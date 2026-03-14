
# 🏗️ AVIS Specs — Architecture Review Feedback

*Review Date: 2026-03-14*
*Reviewed Against: A2A Protocol v1.0 (SDK v0.3.0), Microsoft Agent Framework, Azure Well-Architected Framework (2025), Azure AI App Best Practices*

## Executive Summary

This review evaluates the AVIS Asia project specifications and architectural decisions. The project has a **solid foundation** with correct standards (OpenAPI 3.1, JSON Schema Draft 2020-12), strong Azure-First adherence, and forward-looking A2A protocol adoption. **8 actionable findings** were identified — 2 critical (security), 6 warnings.

## 1. A2A Protocol Alignment

### 1.1 AgentCard Schema — ⚠️ WARN

The `agent-card.schema.json` needs updates to match the latest A2A spec:

| Field | Latest Spec | Action Needed |
|-------|-------------|---------------|
| `securityRequirements` → `security` | `list[dict[str, list[str]]]` | **Rename field** |
| `signatures` | `list[AgentCardSignature]` | **Add** — card integrity verification |
| `supportsAuthenticatedExtendedCard` | `bool` | **Add** — private skill discovery |
| `preferredTransport` | `string` (default: `JSONRPC`) | **Add** |
| `protocolVersion` | `string` (current: `0.3.0`) | **Verify** — pin to `0.3.0` |
| `capabilities` | `AgentCapabilities` (required) | **Verify** — must include `pushNotifications`, `streaming` |

### 1.2 Task Lifecycle States — ⚠️ WARN

A2A v1.0 defines **9 task states**. Verify the message envelope includes these new states:

- `TASK_STATE_REJECTED` (terminal) — agent can refuse work
- `TASK_STATE_AUTH_REQUIRED` (interrupted) — OAuth/OIDC flows

### 1.3 Message Format & Transport — ✅ PASS

REST/OpenAPI for registry (control plane) is correct. Document explicitly: REST for control plane, JSON-RPC for A2A data plane.

### 1.4 Push Notifications — ⚠️ WARN

Add `pushNotificationConfig` support to the message envelope schema. AgentCard `capabilities` should declare `pushNotifications: true`. Complements (not replaces) Azure Service Bus.

## 2. Microsoft Agent Framework Alignment

### 2.1 Agent Hosting — ✅ PASS

Azure Container Apps + FastAPI-based Agent Framework hosting is correct.

### 2.2 Agent Orchestration — ⚠️ WARN

Specify `HandoffBuilder` from Microsoft Agent Framework as the canonical orchestration pattern. It provides agent handoff workflows, termination conditions, streaming, and human-in-the-loop via `HandoffAgentUserRequest`.

## 3. Contract Quality

### 3.1 Schema Standards — ✅ PASS

OpenAPI 3.1 + JSON Schema Draft 2020-12 — correct.

### 3.2 Registry API — ⚠️ WARN

Consider adding:
- `/agents/{id}/card` — agent card retrieval
- `/agents/{id}/health` — health check endpoint
- Pagination on list endpoints
- `ETag`/`If-Match` headers for optimistic concurrency

### 3.3 Message Envelope — ⚠️ WARN

Verify inclusion of: multi-part messages (`parts[]`), role enumeration (`ROLE_USER`, `ROLE_AGENT`), `contextId` for threading, push notification config.

## 4. WAF Assessment

### 4.1 Reliability — ⚠️ WARN

- Specify Container Apps zone redundancy
- Define health probe endpoints per agent
- Add retry policy: exponential backoff with jitter, max 3 retries, circuit breaker after 5 failures
- Define dead-letter queue strategy for Service Bus
- Set RPO/RTO targets (suggest RPO < 1h, RTO < 15min)

### 4.2 Security — ⚠️ WARN (Critical)

1. **Managed Identity**: System-assigned for all Container Apps. No API keys in code.
2. **Network Isolation**: VNet integration + Private Endpoints for Service Bus, Key Vault, AI services.
3. **Agent-to-Agent Auth**: Entra ID OAuth 2.0 client credentials flow.
4. **Key Vault**: All secrets in Key Vault with RBAC.
5. **TLS**: All inter-agent communication TLS 1.2+. Container Apps internal mTLS.
6. **Content Safety**: Azure AI Content Safety for AI agent I/O filtering.

### 4.3 Cost Optimization — ✅ PASS

Container Apps Consumption plan with scale-to-zero, per-agent scaling, Service Bus Standard tier.

### 4.4 Operational Excellence — ⚠️ WARN

- Add Bicep module specs for all infrastructure
- Define GitHub Actions for contract validation
- Specify Application Insights instrumentation
- Define structured logging with correlation ID propagation
- Define alerting rules

### 4.5 Performance Efficiency — ✅ PASS

KEDA-based scaling, Service Bus load leveling, per-agent containers.

## 5. Priority Actions

| # | Priority | Finding | Category | Status |
|---|----------|---------|----------|--------|
| 1 | 🔴 | Add Managed Identity specification | Security | ✅ Done — FR-017 updated, FR-017a and FR-021a added to S01 spec |
| 2 | 🔴 | Add network isolation spec (VNet + Private Endpoints) | Security | ✅ Done — FR-021b and FR-021c added to S01 spec |
| 3 | 🟡 | Update AgentCard schema (`security`, `signatures`, `preferredTransport`) | A2A | ✅ Done — `securityRequirements` renamed to `security`, `signatures`, `preferredTransport`, `supportsAuthenticatedExtendedCard`, `capabilities` added to agent-card.schema.json and registry-api.yaml |
| 4 | 🟡 | Add `REJECTED` and `AUTH_REQUIRED` task states | A2A | ✅ Done — All 9 A2A v1.0 task states added to message-envelope.schema.json |
| 5 | 🟡 | Add push notification config to message envelope | A2A | ✅ Done — `pushNotificationConfig`, `parts[]`, `role`, `contextId` added to message-envelope.schema.json |
| 6 | 🟡 | Add Bicep IaC module specifications | Operations | ✅ Done — FR-030 through FR-034 added to S01 spec |
| 7 | 🟡 | Define health probe, retry, circuit breaker specs | Reliability | ✅ Done — FR-024 through FR-029 added to S01 spec; `/agents/{id}/health` endpoint added to registry-api.yaml |
| 8 | 🟡 | Specify Agent Framework + HandoffBuilder pattern | Architecture | ✅ Done — FR-001a added to S05 spec; HandoffBuilder assumption documented |

## What's Working Well ✅

- Azure-First strategy consistently applied
- OpenAPI 3.1 + JSON Schema Draft 2020-12
- Container Apps + Service Bus architecture
- A2A protocol adoption with `/.well-known/agent-card.json`
- Per-agent Container Apps with KEDA scaling