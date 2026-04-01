# Agent Gap Analysis: Autonomous Orchestration Flow

> **Date:** 2026-03-31  
> **Related spec:** [autonomous-agent-orchestration.md](autonomous-agent-orchestration.md)  
> **Related demo:** [demo-mvp-scenario-vietnam.md](../demo/demo-mvp-scenario-vietnam.md)  
> **Method:** Step-by-step decomposition of ALERT and INTERACTIVE flows, mapped to responsible agents

---

## 1. Flow Decomposition

### ALERT Mode Flow (Proactive Pipeline)

| # | Step | Owner | Calls | Gap? |
|---|---|---|---|---|
| 1 | Load fixture → write to Cosmos DB `environmental-data` | Fixture Loader Script | Cosmos DB | — |
| 2 | Read new environmental data records | Orchestrator (ALERT) | Cosmos DB | — |
| 3 | Spatial match: which farmers are in affected region? | Orchestrator | Cosmos DB `farmer-profiles` | Gap A |
| 4 | Load farmer profile (crop, variety, growth stage, GPS) | Orchestrator | Cosmos DB | — |
| 5 | Evaluate compound risk (weather × salinity × crop stage) | Orchestrator → **Climate Risk Agent** | LLM + RAG | — |
| 6 | Assess agronomic impact (growth stage → yield loss %, days to harvest, grain filling status) | Orchestrator → **???** | LLM + RAG | **Gap B** |
| 7 | Calculate financial impact (yield × price × loss% = ₫40–50M) | Orchestrator → **???** | Needs crop yield + market price | **Gap C** |
| 8 | Classify severity: INFO / WARNING / CRITICAL | Climate Risk Agent | LLM | — |
| 9 | RAG retrieval for remediation (sluice gate protocol, 1M5R) | Climate Risk Agent | Azure AI Search | — |
| 10 | Compose SMS ≤160 chars Vietnamese with action upfront | Orchestrator | LLM | — |
| 11 | Write alert-records to Cosmos DB | Orchestrator | Cosmos DB | — |
| 12 | Output simulated SMS to console | Orchestrator / CLI | Console | — |
| 13 | Generate cooperative-level summary (23 farms, ₫680M aggregate) | **???** | Cross-farmer aggregation | **Gap D** |

### INTERACTIVE Mode Flow (Farmer Call-Back)

| # | Step | Owner | Calls | Gap? |
|---|---|---|---|---|
| 14 | Farmer calls → STT transcription | Voice Service | Azure AI Speech | — |
| 15 | Voice biometric authentication | Voice Service | Speaker Verification | — |
| 16 | Check for pending alerts | Orchestrator | Cosmos DB `alert-records` | — |
| 17 | Deliver climate alert with 3 remediation steps | Orchestrator (reads `alert-records.detail`) | — | — |
| 18 | Farmer asks "which sluice gate?" → spatial reasoning about farm infrastructure vs salt direction | Orchestrator → Climate Risk Agent | Farm GPS + salinity gradient | — |
| 19 | Farmer asks "can I harvest early?" → crop growth stage, grain filling %, yield trade-off | Orchestrator → **???** | LLM + RAG (agronomic KB) | **Gap B** |
| 20 | Farmer asks about market prices → price comparison, revenue calculation | Orchestrator → **Market Intelligence Agent** | Cosmos DB market data | — |
| 21 | Buyer-seller matching → cooperative aggregation (3.6t < 5t min → need neighbours) | Market Intelligence Agent | Cosmos DB `farmer-profiles` | Gap A |
| 22 | Privacy-gated consent → record consent event | Market Intelligence Agent | Cosmos DB `matching-records` | — |
| 23 | Compose spoken Vietnamese response | Orchestrator | LLM (GPT-4o) | — |

---

## 2. Gap Analysis

### Gap A: Farmer Profile Spatial Queries

**Severity:** Low (not blocking MVP)

**Steps affected:** 3 (ALERT spatial match), 21 (cooperative aggregation for buyer minimum)

**What it needs:**
- "Which farmers are within 5km of this environmental event?"
- "Which cooperative neighbours can aggregate to meet 5-tonne minimum?"

**Current state:** Orchestrator queries Cosmos DB directly. With 10 pre-onboarded farmers in one commune, a simple scan is sufficient. No geospatial logic required.

**When it becomes a real gap:** At scale (hundreds/thousands of farmers across multiple communes), you need proper geospatial queries. Cosmos DB supports `ST_DISTANCE` with GeoJSON natively — this is a query capability upgrade, not a new agent.

**Phase 1 mitigation:** Simple Cosmos DB query filtering by `regionId`. Works for 10 farmers.

**Phase 2 resolution:** Add `ST_DISTANCE` geospatial queries on farmer-profile `location` field. Index the GeoJSON field in Cosmos DB.

**Verdict:** Not an agent gap. Infrastructure/query capability.

---

### Gap B: Agronomic Advisory

**Severity:** Medium — this is the primary agent gap

**Steps affected:** 6 (ALERT: agronomic impact assessment), 19 (INTERACTIVE: early harvest trade-off)

**What it needs:**

In the demo scenario, the system delivers advice that is neither climate risk analysis nor market intelligence:

| Demo Moment | Knowledge Required | Domain |
|---|---|---|
| "IR 50404 is at the dough stage, 10–12 days from optimal harvest" | Crop phenology, growth stage identification from planting date + variety | **Agronomy** |
| "Early harvest = ~15% yield loss due to incomplete grain filling" | Grain filling physiology, yield prediction by growth stage | **Agronomy** |
| "Better than losing 40% if salinity continues" | Salinity-yield loss curves by variety and growth stage | **Agronomy × Climate** |
| "Close sluice gate, flush freshwater, delay fertilizer" | Water management protocol, fertilizer timing | **Agronomy** |
| "Wait 24h — if salinity hasn't dropped below 2‰, harvest early" | Decision framework: time-bounded conditional action | **Agronomy** |

**Who should own this:**

The Architecture document explicitly states: *"The agronomic advisory agent is architecturally supported but not required for demo — the orchestrator provides basic remediation guidance from the RAG knowledge base."*

This means the domain was intentionally scoped out of MVP, but the demo scenario heavily depends on it.

**What climate Risk Agent actually does:**
- Analyses environmental conditions (weather + salinity + NDVI)
- Detects that conditions exceed thresholds
- Outputs: "Salinity at 2.8‰, rising. Heavy rain 80–120mm in 48h. Crop stress detected."

**What the Agronomic Advisory Agent would do:**
- Receives the risk assessment from Climate Risk Agent
- Combines with crop-specific knowledge:
  - IR 50404 at dough stage (from planting date + variety growth model)
  - Grain filling duration remaining
  - Salinity tolerance curve for this variety at this growth stage
  - Yield loss prediction under multiple scenarios
- Outputs actionable remediation steps with quantified trade-offs

**Phase 1 mitigation:**

The Orchestrator + RAG covers this adequately for MVP because:
1. The RAG knowledge base contains CGIAR/IRRI documents with variety-specific thresholds, growth stage protocols, and salinity management
2. GPT-4o can compose contextual advice from RAG results + farmer profile (planting dates → inferred growth stage)
3. With 10 farmers and one crop (rice), the domain reasoning is narrow enough for a generalist Orchestrator to handle

The risk: Climate Risk Agent's prompt will need to include agronomic reasoning that isn't strictly "climate risk." This muddies the agent's single responsibility.

**Phase 2 resolution:**

Dedicated **Agronomic Advisory Agent** that owns:

| Capability | Description |
|---|---|
| Crop growth stage assessment | Planting date + variety → current growth stage + days to harvest |
| Yield prediction | Growth stage + environmental stress → estimated yield and loss % |
| Remediation protocols | Condition-specific action steps (water management, fertilizer, pest control) |
| Harvest timing | Optimal harvest window considering grain moisture, weather forecast, and market timing |
| Trade-off analysis | Compare scenarios (early harvest loss vs salinity/flood loss vs waiting) |

**Agent card:**

```json
{
  "agentId": "agronomic-advisory-agent",
  "name": "Agronomic Advisory Agent",
  "version": "1.0.0",
  "capabilities": [
    "crop-growth-stage",
    "yield-prediction",
    "remediation-protocols",
    "harvest-timing",
    "trade-off-analysis"
  ],
  "status": "planned",
  "dependencies": ["cosmos-db", "azure-openai", "azure-ai-search"]
}
```

**Updated call chain (Phase 2):**

```
ALERT mode:
  Orchestrator
    → Climate Risk Agent        (what's happening: weather + salinity + satellite)
    → Agronomic Advisory Agent  (what it means: yield impact, remediation, timing)
    → Market Intelligence Agent (financial context: current price × predicted loss)
    → Compose alert

INTERACTIVE mode:
  Farmer: "Can I harvest early?"
  Orchestrator
    → Agronomic Advisory Agent  (growth stage, grain filling %, early harvest trade-off)
    → Climate Risk Agent        (salinity forecast for next 24-48h)
    → Compose spoken response
```

**Verdict:** Real agent gap. Architecturally planned but the demo scenario makes it load-bearing. MVP handles it via Orchestrator + RAG. Phase 2 should extract it into a dedicated agent.

---

### Gap C: Financial Impact Estimation

**Severity:** Low

**Steps affected:** 7 (ALERT: "₫40–50M estimated loss" in SMS)

**What it needs:**

To calculate the financial impact stated in the demo alert ("₫40–50 triệu"), you must compose data from three domains:

| Input | Source | Agent |
|---|---|---|
| Yield potential (3.6 tonnes from 0.6 ha) | Farmer profile + agronomic model | Agronomic Advisory (Gap B) |
| Loss percentage (30–45%) | Climate risk assessment | Climate Risk Agent |
| Market price (₫6,800–7,600/kg) | Market data | Market Intelligence Agent |

**The cross-domain problem:** In the current ALERT mode design, the Orchestrator calls Climate Risk Agent but does **not** call Market Intelligence Agent. This means price data comes from the farmer profile or fixture data, not from the live market agent.

**Phase 1 mitigation:** Acceptable. The Orchestrator can compose this from:
- `farmer-profiles` → expected yield (pre-seeded data)
- Climate Risk Agent output → loss percentage
- `environmental-data` fixture → includes market price snapshot

The financial estimate is approximate in the alert SMS anyway ("₫40–50M" is a range, not precise).

**Phase 2 resolution:** ALERT mode should invoke Market Intelligence Agent for current prices, making the financial impact estimate accurate. The call chain becomes:

```
Orchestrator (ALERT mode):
  1. Climate Risk Agent → environmental risk assessment + loss %
  2. Agronomic Advisory Agent → yield prediction + remediation
  3. Market Intelligence Agent → current price for this variety/region
  4. Compose: yield × loss% × price = financial impact
```

**Verdict:** Minor gap. Not blocking — the Orchestrator can approximate. Phase 2 fixes it naturally when ALERT mode invokes all three specialist agents.

---

### Gap D: Cooperative / Village-Level Aggregation

**Severity:** Medium (for demo narrative), Low (for architecture)

**Steps affected:** 13 (post-alert cooperative summary)

**What the demo claims:**
- *"Climate Risk Agent identified 23 additional farms in Cờ Đỏ district with similar exposure"*
- *"Aggregate potential impact: ₫680M crop loss prevented across the cooperative"*
- *"Cooperative chairman received a summary alert on the ops dashboard"*

**Nobody currently owns this.** The Orchestrator in ALERT mode processes farmers one-by-one. There is no component that:
1. Aggregates individual alert-records into a cooperative-level summary
2. Calculates total crop value at risk across all affected farmers
3. Generates and delivers the chairman's summary notification

**Phase 1 mitigation:** Two options:

**Option A — CLI script post-loop aggregation (simplest):**
```
After Orchestrator ALERT mode completes all per-farmer evaluations:
  1. Query Cosmos DB alert-records for this pipeline run (by batch ID)
  2. Count: affected farmers, by severity
  3. Sum: total financial impact
  4. Write summary record to Cosmos DB
  5. Output cooperative summary to console / ops dashboard
```

This is 15 lines of code in the CLI trigger script. Not an agent — just a post-processing step.

**Option B — Orchestrator ALERT mode post-batch step:**
Add a final step to the ALERT mode system prompt:
```
After all per-farmer evaluations are complete:
  5. Aggregate results by cooperative:
     - Total farmers affected
     - Total crop value at risk
     - Summary by severity tier
  6. Write cooperative summary record to alert-records
  7. Flag for cooperative chairman notification
```

**Phase 2 resolution:** This likely stays as a pipeline step (not a new agent). The Ops Dashboard already reads all alert-records from Cosmos DB — it can render a cooperative summary view directly from the data without needing a dedicated aggregation agent.

**Verdict:** Not an agent gap. It's a pipeline step missing from the ALERT mode flow definition. Option A (script post-processing) is the right MVP approach.

---

## 3. Summary

| Gap | Severity | Agent Gap? | Phase 1 | Phase 2 |
|---|---|---|---|---|
| **A: Spatial Queries** | Low | No — query capability | Cosmos DB scan (10 farmers) | `ST_DISTANCE` geospatial queries |
| **B: Agronomic Advisory** | **Medium** | **Yes** — the one real agent gap | Orchestrator + RAG covers it | Dedicated Agronomic Advisory Agent |
| **C: Financial Impact** | Low | No — composition gap | Orchestrator approximates from profile data | ALERT mode invokes Market Intelligence Agent |
| **D: Cooperative Summary** | Medium | No — pipeline step | CLI script post-loop aggregation | Ops Dashboard or Orchestrator post-batch step |

### Agent Inventory After Gap Resolution

| Agent | MVP (Phase 1) | Phase 2 | Status |
|---|---|---|---|
| Orchestrator Agent | ALERT + INTERACTIVE modes | Same + Event Grid trigger | Existing — modified |
| Climate Risk Agent | Risk detection + threshold analysis | Same | Existing — unchanged |
| Market Intelligence Agent | INTERACTIVE mode only | ALERT + INTERACTIVE modes | Existing — expanded scope |
| **Agronomic Advisory Agent** | **Not present** — Orchestrator + RAG covers | **New agent** — crop stage, yield, remediation | **Planned** |
| Voice Service | STT/TTS orchestration | Same | Existing — unchanged |
| A2A Agent Registry | Agent discovery | Same | Existing — unchanged |
| Data Generator | Seed data | Replaced by fixture loader + real APIs | Existing — evolves |
| Ops Dashboard | Monitoring + traces | + alert review queue + cooperative summary | Existing — expanded |

### Recommended ALERT Mode Call Chain Evolution

**Phase 1 (MVP):**
```
CLI script → Fixture Loader → Cosmos DB
CLI script → Orchestrator (ALERT mode)
               → Climate Risk Agent (risk + remediation via RAG)
               → Cosmos DB alert-records
               → Console SMS output
CLI script → Post-loop aggregation → cooperative summary
```

**Phase 2 (Production):**
```
Data Ingestion Agent → Cosmos DB environmental-data
Event Grid → Orchestrator (ALERT mode)
               → Climate Risk Agent (environmental risk)
               → Agronomic Advisory Agent (crop impact + remediation)
               → Market Intelligence Agent (financial impact)
               → Cosmos DB alert-records
               → Post-batch cooperative summary
Notification Agent → SMS / voice delivery
```
