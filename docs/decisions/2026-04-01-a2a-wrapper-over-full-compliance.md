# A2A Wrapper Over Full Protocol Compliance

**Date:** 2026-04-01
**Status:** Accepted

**Context:**
The AVIS agent registry (stage-10) uses a proprietary `AgentCard` schema optimised for internal operations (heartbeats, status tracking, capability discovery). The A2A Protocol v1.0 defines a different agent card format with `supportedInterfaces`, `skills`, `capabilities` (object), `provider`, and `securitySchemes`. Making the registry externally interoperable requires exposing A2A-shaped cards.

**Options Considered:**

| Option | Description |
|--------|-------------|
| A — Full rewrite | Replace internal models with A2A-compliant ones everywhere |
| B — Wrapper/adapter | Keep internal models; add a translation layer for A2A-facing endpoints |
| C — Dual models | Store both formats natively in Cosmos DB |

**Decision:**
**Option B — Wrapper/adapter.** A thin `a2a_adapter.py` module converts `AgentCard` → `A2AAgentCard` at serialisation time. New endpoints (`/.well-known/agent-card.json`, `/agents/{id}/a2a-card`) serve the A2A format. All internal CRUD routes and Cosmos DB storage remain unchanged.

**Trade-offs:**

| Gain | Loss |
|------|------|
| Zero breaking changes to existing internal consumers (dashboard, Cosmos DB, Bicep) | Two representations of the same data; must keep adapter in sync |
| A2A protocol still evolving — easy to update a single adapter file | External agents cannot write A2A-shaped cards directly into the registry |
| Preserves internal fields (heartbeats, status lifecycle) that A2A doesn't define | Slight runtime cost of per-request translation (negligible for expected scale) |

**Impact:**
- **New files:** `src/app/a2a_adapter.py`, `src/app/routes/a2a.py`
- **Modified:** `src/app/main.py` (registers new router)
- **Unchanged:** `models.py`, `repository.py`, `routes/agents.py`, Cosmos DB schema, dashboard client, Bicep infra
- **Tests:** `tests/test_a2a_adapter.py`, `tests/integration/test_integration_a2a.py`
