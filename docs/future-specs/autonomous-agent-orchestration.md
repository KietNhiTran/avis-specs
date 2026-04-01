# Future Spec: Autonomous Agent Orchestration

> **Status:** Phase 1 (Simulated Pipeline) — MVP scope | Phase 2 (Production) — post-MVP  
> **Depends on:** MVP agent runtime, Cosmos DB alert schema, A2A Agent Registry  
> **Phase 1 target:** MVP demo — simulated data sources, real agent pipeline  
> **Phase 2 target:** Post-MVP — real data sources, Event Grid, Azure Communication Services

---

## 1. Problem Statement

The MVP uses a **request-driven** model: intelligence is only delivered when the farmer calls in. But climate events don't wait for phone calls. The demo scenario reveals the gap — the "autonomous overnight processing" that generates the SMS alert is **simulated by pre-seeded data**, not by an actual agent pipeline.

To move from prototype to production, AVIS needs a **true autonomous orchestration loop** where agents proactively detect risks, generate alerts, and deliver notifications without any human initiating the interaction.

---

## 2. Current State (MVP)

```
┌────────────┐     ┌───────────────┐     ┌──────────────────┐
│  Farmer    │────▶│  Orchestrator │────▶│  Climate Risk /  │
│  calls in  │◀────│  Agent        │◀────│  Market Intel    │
└────────────┘     └───────────────┘     └──────────────────┘
                          │
                   ┌──────▼──────┐
                   │  Cosmos DB  │ ◀── Data Generator (seeded alerts)
                   └─────────────┘
```

**Limitations:**
- No scheduled agent execution
- No event-driven trigger when new data arrives
- Alerts are pre-seeded, not dynamically generated
- No notification delivery pipeline
- Orchestrator only activates on inbound farmer request

---

## 3. Phase 1 — Simulated Autonomous Pipeline (MVP Scope)

Phase 1 builds the **real agent pipeline** with **simulated data sources**. The agents, LLM scoring, RAG retrieval, and Cosmos DB schema are identical to production. Only the data inputs and notification outputs are simulated.

This closes the gap between the MVP (pre-seeded static alerts) and the demo narrative ("Climate Risk Agent processed overnight data from 4 sources") — the pipeline genuinely runs, just with fixture data instead of live APIs.

### 3.1 Why Simulate

- **Demo impact:** Assessors see data flow through agents in real-time — not pre-scripted
- **Architecture validation:** Proves the 3-agent autonomous pipeline works end-to-end before committing to external API contracts
- **Effort is bounded:** No API keys, no SMS provider, no Event Grid configuration
- **Migration is clean:** Swap fixture readers for HTTP clients; everything else stays identical

### 3.2 Simulated Architecture

The key insight: instead of building 3 new agents, **reuse the existing Orchestrator and Climate Risk Agent** in a second operating mode. The Orchestrator is already the hub — give it a "proactive alert" context and it orchestrates the same agents it uses for interactive conversations.

```
┌──────────────────────────────────────────────────────────────────────┐
│              SIMULATED AUTONOMOUS PIPELINE (Phase 1)                 │
│                                                                      │
│  Step 1: Fixture Loader (simple script)                              │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │  Read JSON fixtures → Write to Cosmos DB environmental-data     │   │
│  └────────────────────────────────────────────────────────────────┘   │
│                              │                                       │
│  Step 2: Trigger Orchestrator in ALERT MODE                         │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │  Orchestrator Agent (existing — ALERT mode)                     │   │
│  │  • Reads environmental-data from Cosmos DB                      │   │
│  │  • Loads farmer profiles (spatial match)                        │   │
│  │  • Calls Climate Risk Agent (existing) for risk evaluation      │   │
│  │  • RAG retrieval for remediation advice                        │   │
│  │  • LLM composes alert + severity classification                │   │
│  │  • Writes alert-records to Cosmos DB                           │   │
│  │  • Outputs simulated SMS to console / ops dashboard             │   │
│  └────────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  Step 3: Farmer calls back (existing interactive flow)               │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │  Orchestrator Agent (existing — INTERACTIVE mode)                │   │
│  │  • Authenticates farmer (voice biometric)                      │   │
│  │  • Detects pending alert-records in Cosmos DB                  │   │
│  │  • Sets alert as conversation context                         │   │
│  │  • Calls Climate Risk Agent for enriched detail                │   │
│  │  • Delivers spoken advisory via voice                          │   │
│  └────────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────┘
```

**Zero new agents.** The same Orchestrator and Climate Risk Agent that handle farmer conversations also handle proactive alert generation — just triggered with a different context.

### 3.3 Fixture Files

Located in `data/fixtures/demo-scenario/`. Each file contains one data snapshot matching the demo scenario timeline.

#### Weather Forecast

```
File: data/fixtures/demo-scenario/weather-cantho-20260401.json
```

```json
{
  "sourceType": "weather-forecast",
  "sourceProvider": "vietnam-met-service-simulated",
  "regionId": "vn-cantho-codo",
  "timestamp": "2026-04-01T00:00:00Z",
  "validUntil": "2026-04-03T00:00:00Z",
  "location": { "type": "Point", "coordinates": [105.74, 10.01] },
  "payload": {
    "rainfall_mm_48h": 120,
    "temperature_max_c": 34,
    "humidity_pct": 92,
    "wind_speed_kmh": 25,
    "forecast_confidence": 0.82
  }
}
```

#### Salinity Monitoring

```
File: data/fixtures/demo-scenario/salinity-codo-20260401.json
```

```json
{
  "sourceType": "salinity-monitoring",
  "sourceProvider": "salinity-network-simulated",
  "regionId": "vn-cantho-codo",
  "timestamp": "2026-04-01T01:00:00Z",
  "location": { "type": "Point", "coordinates": [105.73, 10.02] },
  "payload": {
    "salinity_ppt": 2.8,
    "salinity_trend": "rising",
    "measurement_depth_m": 0.5,
    "upstream_salinity_ppt": 3.6,
    "rice_tolerance_threshold_ppt": 2.0
  }
}
```

#### Satellite NDVI

```
File: data/fixtures/demo-scenario/ndvi-codo-20260401.json
```

```json
{
  "sourceType": "satellite-ndvi",
  "sourceProvider": "sentinel2-simulated",
  "regionId": "vn-cantho-codo",
  "timestamp": "2026-03-30T10:30:00Z",
  "location": { "type": "Point", "coordinates": [105.74, 10.01] },
  "payload": {
    "ndvi_value": 0.72,
    "ndvi_30day_avg": 0.78,
    "stress_indicator": "early-stress",
    "cloud_cover_pct": 15,
    "resolution_m": 10
  }
}
```

#### Market Prices

```
File: data/fixtures/demo-scenario/market-cantho-20260401.json
```

```json
{
  "sourceType": "market-price",
  "sourceProvider": "market-feed-simulated",
  "regionId": "vn-cantho",
  "timestamp": "2026-04-01T06:00:00Z",
  "payload": {
    "crop": "rice",
    "variety": "IR 50404",
    "prices": [
      { "channel": "middleman", "price_vnd_per_kg": 6800, "min_quantity_kg": 0 },
      { "channel": "cooperative", "price_vnd_per_kg": 7200, "min_quantity_kg": 0 },
      { "channel": "rice-mill-direct", "price_vnd_per_kg": 7600, "min_quantity_kg": 5000 },
      { "channel": "export-srp-certified", "price_vnd_per_kg": 8100, "min_quantity_kg": 10000 }
    ]
  }
}
```

### 3.4 Demo Scenario Alignment

Each fixture maps directly to the demo scenario's "Behind-the-Scenes" table:

| Demo Scenario Reference | Fixture File | Key Value | Demo Outcome |
|---|---|---|---|
| Vietnam Meteorological Service forecast | `weather-cantho-20260401.json` | `rainfall_mm_48h: 120` | "Heavy rainfall 80–120mm in 48 hours" |
| Salinity monitoring network | `salinity-codo-20260401.json` | `salinity_ppt: 2.8` | "Salinity at 2.8‰ and rising" |
| Satellite NDVI | `ndvi-codo-20260401.json` | `ndvi_value: 0.72` | "Crop health index 0.72 — early stress" |
| Market price feeds | `market-cantho-20260401.json` | 4 price channels | Buyer-seller matching options |

### 3.5 Orchestrator Dual-Mode Design

The Orchestrator operates in two modes, selected by how it is triggered:

| Mode | Trigger | Context | Behaviour |
|---|---|---|---|
| **INTERACTIVE** (existing) | Farmer calls in via Voice Service | Farmer identity + conversation history | Responds to farmer questions, routes to specialist agents |
| **ALERT** (new) | CLI script with `--mode alert` | Environmental data records + farmer profiles | Evaluates risk per farmer, generates alerts, outputs simulated SMS |

Both modes use the **same Orchestrator codebase** and the **same Climate Risk Agent**. The difference is the system prompt context:

**ALERT mode system context:**

```
You are operating in ALERT mode. New environmental data has been ingested.

Your task:
1. Read the new environmental data records from Cosmos DB (environmental-data container)
2. For each enrolled farmer within the affected region:
   a. Load their profile (crop, variety, growth stage, plot GPS)
   b. Call Climate Risk Agent to evaluate compound risk
   c. Use RAG to retrieve remediation guidance
   d. Classify severity: INFO / WARNING / CRITICAL
   e. Compose a short SMS alert text (≤160 chars Vietnamese) with action upfront
   f. Store the full recommendation in alert-records.detail
3. Write alert records to Cosmos DB (alert-records container)
4. Output each simulated SMS to console

Do not interact with any farmer. This is a batch evaluation run.
```

**INTERACTIVE mode** (unchanged) picks up the generated alerts:

```
On farmer call-back:
1. Authenticate farmer
2. Check alert-records for pending alerts (farmerId + status = delivered)
3. IF alerts exist: load alert context, call Climate Risk Agent for enriched detail,
   compose spoken advisory
4. ELSE: normal conversational flow
```

### 3.6 Agent Reuse: What Exists vs What’s New

| Component | Status | Phase 1 Role | Phase 2 Change |
|---|---|---|---|
| **Orchestrator Agent** | Existing — add ALERT mode | Hub for both interactive + alert evaluation | Add Event Grid trigger instead of CLI |
| **Climate Risk Agent** | Existing — unchanged | Called by Orchestrator in both modes | Unchanged |
| **Market Intelligence Agent** | Existing — unchanged | Used in INTERACTIVE mode only | Unchanged |
| **Fixture Loader Script** | **New** — simple Python script | Reads JSONs → writes to Cosmos DB | Replace with HTTP API clients |
| **CLI Trigger Script** | **New** — simple Python script | Loads fixtures + invokes Orchestrator in ALERT mode | Replace with Container Apps Job |

**New agents: 0.** New scripts: 2 (fixture loader + CLI trigger). Modified agents: 1 (Orchestrator — add ALERT mode).

### 3.7 Trigger Mechanism

Phase 1 uses a **CLI trigger script** instead of Container Apps Jobs or Event Grid:

```bash
python -m agents.pipeline.run_autonomous --scenario demo-scenario --mode alert
```

The script:
1. Loads fixture files from `data/fixtures/demo-scenario/`
2. Writes normalised records to Cosmos DB `environmental-data` container
3. Invokes the Orchestrator Agent in ALERT mode with the list of new environmental data IDs
4. Orchestrator evaluates per farmer → calls Climate Risk Agent → RAG retrieval → writes alert-records
5. Simulated SMS text output to console + alert status updated in Cosmos DB

For live demos, run the script before the demo starts. The pipeline executes in ~30–45 seconds (mostly LLM call latency). Alerts appear in Cosmos DB and on the ops dashboard.

### 3.8 Cosmos DB Containers (New — Shared Across Both Phases)

| Container | Partition Key | Purpose |
|---|---|---|
| `environmental-data` | `/regionId` | Normalised sensor/forecast data (fixture-sourced in Phase 1, API-sourced in Phase 2) |
| `alert-records` | `/farmerId` | LLM-generated risk alerts (identical schema in both phases) |

Both containers should be added to the Cosmos DB Bicep template in the MVP infrastructure.

### 3.9 What the Simulated Pipeline Proves

1. **Hub-and-spoke architecture works for both reactive and proactive** — same Orchestrator, same Climate Risk Agent, two modes
2. **Real LLM reasoning** — GPT-4o evaluates compound risk (weather × salinity × crop stage × farmer profile)
3. **Real RAG grounding** — recommendations sourced from the knowledge base, not hardcoded
4. **Dynamic output** — change the fixture data and different alerts are generated with different recommendations
5. **End-to-end traceability** — Application Insights shows the full pipeline trace: CLI → Orchestrator → Climate Risk Agent → RAG → Cosmos DB
6. **Production-identical schema** — Cosmos DB documents use the same structure as production
7. **Zero new agents** — validates that the existing agent architecture scales to autonomous use cases without proliferating agents
8. **Seamless alert → callback flow** — same Orchestrator that generated the alert in ALERT mode loads it as context in INTERACTIVE mode when the farmer calls back

---

## 4. Phase 2 — Production Autonomous Orchestration

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AUTONOMOUS LOOP (runs continuously)              │
│                                                                     │
│  ┌──────────────┐    ┌───────────────────┐    ┌─────────────────┐  │
│  │ Data Ingestion│──▶│ Alert Evaluation   │──▶│ Notification    │  │
│  │ Agent         │   │ Agent              │   │ Agent           │  │
│  │               │   │                    │   │                 │  │
│  │ • Weather API │   │ • Per-farmer eval  │   │ • SMS gateway   │  │
│  │ • Salinity    │   │ • Threshold rules  │   │ • Voice call    │  │
│  │ • Satellite   │   │ • LLM risk scoring │   │ • Cooperative   │  │
│  │ • Market feed │   │ • RAG grounding    │   │   dashboard     │  │
│  └──────────────┘   │ • Severity triage  │   └────────┬────────┘  │
│                      └──────────┬────────┘            │            │
│                                 │                      │            │
│                      ┌──────────▼────────┐            │            │
│                      │ Human-in-the-Loop │            │            │
│                      │ Review Gate       │────────────┘            │
│                      │ (CRITICAL alerts) │                         │
│                      └───────────────────┘                         │
└─────────────────────────────────────────────────────────────────────┘
         │                                           │
         ▼                                           ▼
┌─────────────────┐                        ┌──────────────────┐
│   Cosmos DB     │                        │  Farmer receives │
│   Alert Store   │                        │  SMS / Call       │
└─────────────────┘                        └──────────────────┘

                    ┌──────────────────────────────────┐
                    │  INTERACTIVE LOOP (unchanged)     │
                    │  Farmer calls back                │
                    │  → Voice Service                  │
                    │  → Orchestrator (loads pending    │
                    │    alerts as context)             │
                    │  → Climate Risk / Market Agent    │
                    └──────────────────────────────────┘
```

---

## 5. Production Components

### 5.1 Data Ingestion Agent

**Purpose:** Continuously pull external data sources and normalise into the AVIS data schema.

| Aspect | Detail |
|---|---|
| **Runtime** | Azure Container Apps Job (scheduled trigger, every 30 min) |
| **Data Sources** | Vietnam Meteorological Service API, salinity monitoring network, Sentinel-2 NDVI (via Planetary Computer), rice market price feeds |
| **Output** | Normalised records in Cosmos DB `environmental-data` container |
| **Schema** | Follows existing standards: AGROVOC taxonomy, GeoJSON coordinates, ISO 19156 observations |
| **Idempotent** | Deduplicates by source + timestamp + location composite key |

```
Container: environmental-data
Partition key: /regionId

{
  "id": "env-20260401-cantho-weather-001",
  "regionId": "vn-cantho-codo",
  "sourceType": "weather-forecast",
  "sourceProvider": "vietnam-met-service",
  "timestamp": "2026-04-01T00:00:00Z",
  "validUntil": "2026-04-03T00:00:00Z",
  "payload": {
    "rainfall_mm_48h": 120,
    "temperature_max_c": 34,
    "humidity_pct": 92
  },
  "location": { "type": "Point", "coordinates": [105.74, 10.01] },
  "ingested_at": "2026-04-01T00:30:00Z"
}
```

### 5.2 Alert Evaluation Agent

**Purpose:** Evaluate incoming environmental data against enrolled farmer profiles and generate risk alerts.

| Aspect | Detail |
|---|---|
| **Runtime** | Azure Container Apps Job — triggered by Cosmos DB change feed via Event Grid |
| **Trigger** | New record in `environmental-data` container |
| **Logic** | For each affected farmer profile: evaluate thresholds → LLM risk scoring → RAG-grounded recommendation → severity classification |
| **Output** | Alert records in Cosmos DB `alert-records` container (existing schema) |
| **Severity Tiers** | `INFO` → log only, `WARNING` → SMS, `CRITICAL` → SMS + human-in-the-loop gate |

**Evaluation flow per farmer:**

```
1. Spatial match: environmental data location ↔ farmer plot GPS (radius: 5km)
2. Crop match: data relevance to farmer's active crop + growth stage
3. Threshold check: rule-based (e.g., salinity > 2‰ for rice = WARNING)
4. LLM risk scoring: GPT-4o assesses compound risk (weather × salinity × crop stage)
5. RAG retrieval: pull relevant remediation from knowledge base
6. Compose alert: short SMS text + detailed recommendation (stored separately)
7. Severity classification: determines notification path
```

### 5.3 Notification Agent

**Purpose:** Deliver alerts to farmers through appropriate channels based on severity and farmer preferences.

| Aspect | Detail |
|---|---|
| **Runtime** | Azure Container Apps (always-on, consumption plan) |
| **Trigger** | Cosmos DB change feed on `alert-records` (new alerts with `status: pending-delivery`) |
| **Channels** | SMS (Azure Communication Services), voice call (Azure AI Speech TTS auto-dial), ops dashboard push |
| **Deduplication** | Max 1 alert per farmer per risk event per 6-hour window |
| **Escalation** | If farmer doesn't call back within 4 hours for CRITICAL alert → re-send + notify cooperative chairman |

**Notification template structure:**

```
SMS (≤160 chars Vietnamese):
"AVIS Cảnh báo {severity}: {crop} {plot} — {risk_summary}. {action_1}. Gọi 1900-AVIS để nghe chi tiết."

Detailed recommendation (read on call-back):
Stored in alert-records.detail field, retrieved by Orchestrator when farmer calls
```

### 5.4 Human-in-the-Loop Review Gate

**Purpose:** Ensure CRITICAL alerts are reviewed by an ops team member before delivery.

| Aspect | Detail |
|---|---|
| **Trigger** | Alert Evaluation Agent sets `status: pending-review` for CRITICAL severity |
| **Interface** | Ops Dashboard — alert review queue with approve/edit/reject actions |
| **SLA** | 30-minute review window; if no action, auto-escalate to secondary reviewer |
| **Fallback** | If no reviewer available within 60 min, auto-approve with `review: auto-approved` flag |
| **Audit** | All review decisions logged with reviewer ID, timestamp, modifications |

---

## 6. Agent Registration

All new agents register in the **A2A Agent Registry** with standard agent cards:

```json
{
  "agentId": "data-ingestion-agent",
  "name": "Data Ingestion Agent",
  "version": "1.0.0",
  "capabilities": ["weather-ingestion", "salinity-ingestion", "satellite-ingestion", "market-ingestion"],
  "triggerType": "scheduled",
  "schedule": "*/30 * * * *",
  "status": "active",
  "healthEndpoint": "/health",
  "dependencies": ["cosmos-db"]
}
```

```json
{
  "agentId": "alert-evaluation-agent",
  "name": "Alert Evaluation Agent",
  "version": "1.0.0",
  "capabilities": ["risk-evaluation", "alert-generation", "severity-classification"],
  "triggerType": "event-driven",
  "eventSource": "cosmos-change-feed:environmental-data",
  "status": "active",
  "dependencies": ["cosmos-db", "azure-openai", "azure-ai-search"]
}
```

```json
{
  "agentId": "notification-agent",
  "name": "Notification Agent",
  "version": "1.0.0",
  "capabilities": ["sms-delivery", "voice-call-delivery", "dashboard-push"],
  "triggerType": "event-driven",
  "eventSource": "cosmos-change-feed:alert-records",
  "status": "active",
  "dependencies": ["cosmos-db", "azure-communication-services", "azure-ai-speech"]
}
```

---

## 7. Additional Azure Services (Phase 2)

| Service | Purpose | SKU |
|---|---|---|
| **Azure Container Apps Jobs** | Scheduled + event-triggered agent execution | Consumption (pay-per-execution) |
| **Azure Event Grid** | Cosmos DB change feed → agent trigger routing | System topic |
| **Azure Communication Services** | SMS delivery to Vietnamese phone numbers | Pay-per-message |
| **Azure AI Speech** (outbound TTS) | Automated voice call alert delivery | Existing service, new usage pattern |
| **Cosmos DB change feed** | Real-time event source for alert pipeline | Already available on existing Cosmos DB |

> **Note:** Phase 1 requires none of these. It uses CLI triggers, console output, and existing Cosmos DB.

---

## 8. Data Flow: End-to-End Autonomous Alert (Phase 2)

```
Time    Event
─────   ─────────────────────────────────────────────────────────
T+0     Data Ingestion Agent pulls weather forecast (scheduled, every 30 min)
T+0     Normalised record written to Cosmos DB environmental-data

T+1s    Event Grid fires Cosmos DB change feed event
T+1s    Alert Evaluation Agent triggered

T+5s    Agent loads all farmer profiles within 5km radius
T+8s    Per-farmer evaluation: threshold check + LLM risk scoring
T+12s   RAG retrieval: matching remediation guidance
T+15s   Alert record written to Cosmos DB alert-records
        → WARNING alerts: status = pending-delivery
        → CRITICAL alerts: status = pending-review

T+15s   [CRITICAL path] Ops dashboard shows alert in review queue
T+20m   Ops team approves → status updated to pending-delivery

T+20m   Notification Agent picks up pending-delivery alerts
T+22m   SMS composed and sent via Azure Communication Services
T+22m   Alert status updated to delivered

T+45m   Farmer calls back (or not — action was already in the SMS)
T+45m   Voice Service → Orchestrator loads pending alert as context
T+46m   Orchestrator enriches with Climate Risk Agent + Market Agent
T+47m   Full advisory delivered via voice
```

---

## 9. Orchestrator Integration

The existing **Orchestrator Agent** requires minimal changes:

```
On farmer call-back:
1. Authenticate farmer (voice biometric — unchanged)
2. Query Cosmos DB alert-records WHERE farmerId = {id} AND status IN (delivered, pending-delivery)
3. IF pending alerts exist:
   a. Set alert as conversation context
   b. Route to Climate Risk Agent for enrichment
   c. Compose spoken advisory with RAG grounding
   d. Update alert status to acknowledged
4. ELSE:
   a. Normal conversational flow (unchanged)
```

This means the interactive Orchestrator flow remains **exactly as designed in MVP**. The only addition is a "check for pending alerts" step at conversation start.

---

## 10. Observability Extensions

| Metric | Source | Dashboard |
|---|---|---|
| Data freshness | Time since last successful ingestion per source | Ops dashboard — data health panel |
| Alert generation rate | Alerts created per hour, by severity | Ops dashboard — alert metrics |
| Delivery latency | Time from alert creation to SMS delivery | Application Insights custom metric |
| Review SLA compliance | % of CRITICAL alerts reviewed within 30 min | Ops dashboard — review queue |
| Farmer response rate | % of alerted farmers who call back within 4 hours | Cosmos DB query — alert acknowledged vs delivered |
| False positive rate | Alerts where predicted risk didn't materialise | Post-event analysis (manual initially) |

---

## 11. Phased Migration Path

### Phase 1: Simulated Pipeline (MVP Scope)

| Step | Effort | Description |
|---|---|---|
| 1 | Small | Create fixture files in `data/fixtures/demo-scenario/` (4 JSON files matching demo) |
| 2 | Small | Add `environmental-data` and `alert-records` containers to Cosmos DB Bicep template |
| 3 | Small | Build fixture loader script — reads JSONs, writes normalised records to Cosmos DB |
| 4 | Medium | Add ALERT mode to Orchestrator Agent — system prompt context for batch risk evaluation |
| 5 | Small | Build CLI trigger script (`python -m agents.pipeline.run_autonomous --mode alert`) |
| 6 | Small | Add "pending alert check" to Orchestrator INTERACTIVE mode at conversation start |

**Phase 1 totals:**  
- New agents: **0**  
- Modified agents: 1 (Orchestrator — add ALERT mode + pending alert check)  
- New Azure services: 0 (uses existing Cosmos DB + Azure OpenAI + Azure AI Search)  
- New files: 4 fixture JSONs + 2 scripts (fixture loader + CLI trigger)

### Phase 2: Production Autonomous Orchestration (Post-MVP)

| Step | Effort | Description |
|---|---|---|
| 1 | Medium | Replace fixture loader with HTTP API clients (weather, salinity, satellite, market) — build as Data Ingestion Agent |
| 2 | Small | Add Event Grid system topic for Cosmos DB change feed |
| 3 | Medium | Configure Container Apps Jobs — scheduled trigger for data ingestion, event trigger for Orchestrator ALERT mode |
| 4 | Medium | Build Notification Agent — split notification delivery out of Orchestrator into dedicated agent with SMS via Azure Communication Services |
| 5 | Small | Add human-in-the-loop review queue to Ops Dashboard |
| 6 | Medium | Add outbound TTS auto-dial for voice call alerts (Azure AI Speech) |
| 7 | Small | Add escalation logic — re-send if no callback within 4 hours |

**Phase 2 totals:**  
- New agents: 2 (Data Ingestion Agent, Notification Agent — extracted from Orchestrator)  
- New Azure services: 2 (Event Grid system topic, Azure Communication Services)  
- Code changes: Orchestrator delegates notification to Notification Agent, data ingestion to Data Ingestion Agent

---

## 12. Architecture Principle Alignment

| Principle | How This Spec Aligns |
|---|---|
| **Modular** | Orchestrator gains ALERT mode without new agents; Phase 2 extracts dedicated agents when scale demands it |
| **Agentic** | Hub-and-spoke pattern validated for both reactive and proactive flows through a single Orchestrator |
| **Human-in-the-loop** | CRITICAL alerts gated through ops review before delivery (Phase 2 adds formal review queue) |
| **Village-centric** | Cooperative chairman receives summary alerts; escalation follows village governance |
| **Scalable** | Event-driven triggers scale with data volume; Container Apps Jobs scale to zero when idle |
