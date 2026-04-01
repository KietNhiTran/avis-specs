

 

Read [](file:///c%3A/Code/ama/V2/avis-prototype/.prototype/state/discovery.yaml#1-1), lines 1 to 200

Read [](file:///c%3A/Code/ama/V2/avis-prototype/.prototype/state/discovery.yaml#201-201), lines 201 to 500

Read [](file:///c%3A/Code/ama/V2/avis-prototype/.prototype/state/discovery.yaml#501-501), lines 501 to 800

Read [](file:///c%3A/Code/ama/V2/avis-prototype/.prototype/state/discovery.yaml#801-801), lines 801 to 1100

Read [](file:///c%3A/Code/ama/V2/avis-prototype/.prototype/state/discovery.yaml#1101-1101), lines 1101 to 1300

Read [](file:///c%3A/Code/ama/V2/avis-prototype/.prototype/state/discovery.yaml#1301-1301), lines 1301 to 1377

Based on the discovery file, here's everything that needs research and curation before the build phase:

---

## Research Required

### 1. Azure Service Availability Verification
- **Azure OpenAI GPT-4o availability** in Southeast Asia (Singapore) — if unavailable, deploy in Australia East or Japan East
- **Azure AI Speech Vietnamese quality** for both speech-to-text and text-to-speech
- **Azure Speaker Verification** availability and quality for Vietnamese voice enrollment
- **Azure AD B2C free tier** — validate it's sufficient for MVP buyer auth scenarios

### 2. Buyer-Seller Matching Algorithm
- Research multi-criteria decision analysis algorithms — e.g., **TOPSIS**, **weighted scoring**, or **Pareto-optimal matching**
- Define the exact set of matching criteria and trade-off dimensions (price vs. speed vs. distance vs. relationship vs. cost)

### 3. Open Data Standards for Data Entities
- **AGROVOC** (FAO) — agricultural vocabulary/taxonomy mapping for crop and commodity classification
- **GeoJSON** — schema for farm locations and field boundaries
- **ISO 19156 / OGC SensorThings** — weather and environmental observation data schema
- **UN/CEFACT** — trade and market data standards for agricultural commodity data
- Design a **standardized data structure** for each entity type based on these standards

### 4. Model Router in AI Foundry
- Research how AI Foundry model router works for routing different tasks to different models (e.g., GPT-4o for complex reasoning, lighter model for simple lookups)

---

## Curation Required

### 5. RAG Knowledge Base Documents
- Identify and curate specific **FAO rice crop guides** (publicly available)
- Curate **IRRI** (International Rice Research Institute) open resources on rice farming best practices
- Curate **climate adaptation playbooks** for rice farming in Asia
- These will be indexed into **Azure AI Search** with vector embeddings for grounded recommendations

### 6. Simulated Seed Data (via Data Generator)
- **10 farmer profiles** — with fields, locations, crop stages, preferred language, personal info for fallback auth
- **Multiple buyer profiles** — varied enough to demonstrate different matching conditions (price-sensitive, distance-sensitive, relationship-based, etc.)
- **Weather/climate data** — simulated events including at least one high-impact alert scenario for rice
- **Market price data** — commodity prices (regional and local) for rice
- **Crop field data** — rice crop stages and conditions
- **Voice samples** — pre-recorded voice samples for the 10 farmers to create voiceprints during mock onboarding

### 7. Demo Scenario Scripting
- Script the end-to-end demo flow: alert triggers → farmer calls in Vietnamese → voice auth → orchestrator routes through agents → remediation recommendation → buyer-seller matching walkthrough → buyer consent simulation → callback continuation
- Prepare a **backup demo recording** in case of live demo failure (identified as a risk)

---

## Summary Checklist

| # | Item | Type | Priority |
|---|------|------|----------|
| 1 | Verify GPT-4o in Singapore region | Research | **P0 — do first** |
| 2 | Test Azure Speech Vietnamese quality | Research | **P0 — do first** |
| 3 | Test Speaker Verification for Vietnamese | Research | **P0 — do first** |
| 4 | Curate FAO/IRRI rice docs for RAG | Curation | **P0 — manual work, start early** |
| 5 | Research matching algorithm (TOPSIS etc.) | Research | P1 |
| 6 | Define data standards per entity type | Research | P1 |
| 7 | Build/generate simulated seed data | Curation | P1 |
| 8 | Pre-record farmer voice samples | Curation | P1 |
| 9 | Validate Azure AD B2C free tier | Research | P2 |
| 10 | Research AI Foundry model router | Research | P2 |
| 11 | Script demo scenario | Curation | P2 (but needed before May 1) |

Items 1–4 are flagged as **P0** because they could force architectural changes if the results are unfavorable — better to unblock these before committing to the build.