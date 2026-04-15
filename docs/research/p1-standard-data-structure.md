
---

## Azure Data Manager for Agriculture — Concept Summary & AVIS Relevance

> **Service status:** Retired September 1, 2025 (was Preview only). No code to reuse, but the **domain model and architectural patterns** are highly valuable for AVIS.

---

### 1. Hierarchy Model (Data Model)

| Entity | Description |
|---|---|
| **Party** | Owner/custodian of farm data (person or org) |
| **Farm** | Logical collection of fields — no geometry, just a grouping |
| **Field** | Stable multipolygon geometry, season-agnostic (the land itself) |
| **Seasonal Field** | **Core construct** — combines Field + Season + Crop. Monocrop entity with its own geometry |
| **Season** | Temporal aspect (e.g., "2025 Wet Season") |
| **Crop** | Phenotypic details (rice, maize, etc.) |
| **Crop Product** | Commercial variety/brand (e.g., "IR64", "Jasmine 85") |

**AVIS Relevance: HIGH**
This hierarchy maps almost 1:1 to AVIS's domain. AVIS targets smallholder farmers in Vietnam/SE Asia — the Party→Farm→Field→Seasonal Field chain models exactly how a farmer manages land across seasons. **Recommendation:** Adopt this hierarchy as the Cosmos DB document model for farmer data. The Seasonal Field concept is critical for tracking what's planted where and when, enabling crop rotation advice and yield history.

---

### 2. Sensor Data Ingestion

| Aspect | Detail |
|---|---|
| **Sensor types** | Location (GPS), electrochemical (pH, nutrients), soil moisture, airflow, weather |
| **Topology** | Sensor → Node → Gateway → IoT Hub → Cloud processing |
| **Tagging** | Sensors tagged with GPS coordinates for geospatial time series |
| **Push models** | Partner-push or direct-to-IoT-Hub |

**AVIS Relevance: MEDIUM (future)**
Smallholder farmers in the Mekong Delta are unlikely to have IoT sensors initially — AVIS v1 relies on manual input and advisory data. However, as NGOs or cooperatives deploy low-cost sensors (soil moisture, weather stations), this topology pattern is the right reference. **Recommendation:** Design the AVIS data model with sensor data placeholders (location-tagged time series) so the ingestion path can be added later without schema migration.

---

### 3. Satellite Imagery

| Aspect | Detail |
|---|---|
| **Source** | Sentinel-2 (ESA) via Sentinel Hub (BYOL model) |
| **Capabilities** | STAC search, geometry-clipped imagery, 13 spectral bands |
| **Key indices** | NDVI (vegetation health), NDWI (water stress), EVI (enhanced vegetation), LAI (leaf area) |
| **Coordinate system** | WGS84 (EPSG:4326) |
| **Caching** | Single-tile source control, cached responses |

**AVIS Relevance: HIGH**
Satellite imagery is the most scalable data source for AVIS — it requires zero farmer hardware. Sentinel-2 is free and covers the Mekong Delta with 5-day revisit. NDVI can detect crop stress/disease, NDWI maps flooding/irrigation status. **Recommendation:** Build a satellite data microservice (stage candidate) that queries Sentinel Hub API, clips to field geometries from the hierarchy model, and computes NDVI/NDWI indices. Store results in Cosmos DB linked to Seasonal Fields. This is the highest-value data integration for smallholder advisory.

---

### 4. Weather Forecast Data

| Aspect | Detail |
|---|---|
| **Architecture** | Provider-agnostic extension model |
| **Supported provider** | IBM The Weather Company (TWC) |
| **API design** | Up to 50 locations per call, forecast data cached with TTL |
| **Extensibility** | Same API interface regardless of weather provider |

**AVIS Relevance: HIGH**
Weather is fundamental for rice farming advice (planting windows, typhoon warnings, pest outbreak correlation). The provider-agnostic pattern is especially relevant — AVIS should abstract weather behind an interface so it can swap between Vietnam Meteorological Administration data, Open-Meteo (free), or commercial providers. **Recommendation:** Build a weather service with a provider-agnostic interface, cache forecasts with TTL (weather doesn't change minute-to-minute), and link forecasts to field locations from the hierarchy model.

---

### 5. Farm Operations Data

| Aspect | Detail |
|---|---|
| **Activity types** | Tillage, planting, application (fertilizer/pesticide), harvesting |
| **Data modes** | Summary data (key-value properties) + Precision data (attachments: .shp, .dat, .isoxml) |
| **Integrations** | OEM connectors (e.g., Climate FieldView) for automatic sync |
| **Value** | Ground-truth record of what happened, when, and where |

**AVIS Relevance: MEDIUM**
Smallholders don't use precision agriculture equipment, so OEM connector integration is irrelevant. But the **activity tracking concept** is valuable — AVIS should capture manual farm activity logs (planting date, fertilizer applied, harvest date/yield) as summary data. This enables yield correlation analysis and personalized advice. **Recommendation:** Model farm activities as simple documents in Cosmos DB (activity type, date, field reference, key-value properties). Skip precision data attachments for MVP.

---

### 6. ISV Solutions Framework

| Aspect | Detail |
|---|---|
| **Purpose** | Extensibility platform for domain-specific analytics |
| **Use cases** | Yield prediction, carbon emission estimation, crop identification |
| **Example** | Bayer AgPowered: Growing Degree Days, Crop Water Usage, Biomass Variability |
| **Integration** | Async APIs, data privacy compliance, Azure Marketplace monetization |

**AVIS Relevance: LOW (architectural pattern only)**
AVIS won't use the ISV framework itself (retired), but the **extensibility pattern** is relevant for AVIS's multi-agent architecture. Each AVIS agent (crop advisor, market price, weather) is essentially an ISV-style solution that reads shared data and produces insights. **Recommendation:** The Bayer Growing Degree Days concept is directly useful — accumulating heat units to predict crop growth stages. Consider building a GDD calculator as an AVIS agent that uses weather data + planting date.

---

### 7. Generative AI / LLM APIs

| Aspect | Detail |
|---|---|
| **Architecture** | Copilot templates in Docker container → Azure App Service |
| **Backend** | Azure OpenAI + Key Vault + Container Registry |
| **Mechanism** | Plugins map natural language to farm operation REST APIs |
| **Safety** | Content/safety filters on Azure OpenAI recommended |
| **Sample queries** | "Show active fields", "What crop was planted in [field]?", "Average yield for [field] with [crop]?" |

**AVIS Relevance: HIGH**
This is exactly what AVIS's advisory agents should do — let farmers ask natural language questions and get answers grounded in their farm data. The plugin architecture (mapping queries → API calls → data retrieval → LLM response) aligns with AVIS's agent-based design. **Recommendation:** AVIS should implement this pattern using Azure OpenAI + RAG (already planned with AI Search) but extend it with Vietnamese language support. The sample queries above are excellent test scenarios for AVIS's farmer-facing chatbot.

---

### Summary: What AVIS Should Adopt

| Concept | Priority | Action |
|---|---|---|
| **Hierarchy Model** | P0 | Adopt Party→Farm→Field→Seasonal Field→Crop as Cosmos DB schema |
| **Satellite Imagery** | P0 | Build Sentinel-2 NDVI/NDWI service — highest value, zero farmer hardware |
| **Weather Forecasts** | P0 | Provider-agnostic weather service with TTL caching |
| **LLM/Copilot Pattern** | P1 | Natural language → API plugin → farm data → response pattern |
| **Farm Operations** | P1 | Simple activity logging (planting, harvest, inputs) |
| **Sensor Data** | P2 | Schema-ready placeholders; actual ingestion deferred |
| **ISV Framework** | P3 | GDD calculator concept only; skip framework itself |

--- 

Completed: *Compile full summary with AVIS mapping* (3/3)

All seven concept areas from Azure Data Manager for Agriculture have been read and mapped to AVIS. The three highest-priority takeaways:

1. **Adopt the hierarchy model** (Party→Farm→Field→Seasonal Field→Crop) as AVIS's core Cosmos DB schema — it's industry-validated and maps directly to Vietnamese smallholder farming patterns.

2. **Build satellite imagery integration first** — Sentinel-2 is free, requires no farmer hardware, and NDVI/NDWI indices provide immediate crop health and water stress insights for the Mekong Delta.

3. **Mirror the LLM plugin pattern** — mapping natural language farmer queries to structured API calls over their own farm data is exactly what AVIS's advisory agents should deliver.

---

## MVP Implementation Status (April 2026)

The ADMfA hierarchy model has been adopted in the AVIS prototype. Below is the mapping between the research recommendations and the implemented Cosmos DB schema.

### Implemented: `src/shared/avis_shared/models/farmer_profile.py`

| ADMfA Entity | AVIS Implementation | Alignment |
|---|---|---|
| **Party** | `FarmerProfile` (root document, partition key `/farmerId`) | ✅ Adopted |
| **Farm** | `Farm` (logical grouping, no geometry, `locationDescription` + `totalAreaHectares`) | ✅ Adopted |
| **Field** | `FarmField` (`fieldId`, `GeoPoint` geometry, holds current seasonal planting) | ✅ Adopted (Point geometry — sufficient for MVP) |
| **Seasonal Field** | `SeasonalField` (`season`, `year`, `crop`, `variety`, `plantingDate`, `expectedHarvestDate`, `areaHectares`, `statusPhase`) | ✅ Adopted — core construct |
| **Season** | Inline `season` (string) + `year` (int) on `SeasonalField` | ✅ Simplified inline |
| **Crop** | Inline `crop` field on `SeasonalField` | ✅ Simplified inline |
| **Crop Product** | `variety` field (e.g., "IR 50404", "Jasmine 85", "OM 18") | ✅ Adopted |

### Seed Data: `src/shared/avis_shared/seed_farmer_profiles.py`

Three demo farmers exercise the model:

| Farmer | Fields | Seasons | Varieties | Notes |
|---|---|---|---|---|
| Nguyễn Văn Minh | 3 | winter-spring, summer-autumn, autumn-winter | IR 50404, OM 18 | Full data, multiple growth phases |
| Trần Thị Lan | 2 | winter-spring, summer-autumn | Jasmine 85, OM 18 | One field not yet planted |
| Lê Văn Hùng | 1 | winter-spring | IR 50404 | No national ID on file |

### Deferred to Post-MVP

| Gap | ADMfA Concept | Priority | Rationale |
|---|---|---|---|
| Polygon/MultiPolygon field geometry | Field geometry for satellite NDVI clipping | P0 (next) | MVP uses `GeoPoint` (Point). Upgrade when Sentinel-2 integration is built. |
| Seasonal field history | Crop rotation tracking across seasons | P1 | Only `currentSeasonalField` stored. Add `seasonalFieldHistory` list when yield correlation analysis is needed. |
| Farm activity logging | Tillage, planting, fertilizer, harvest records | P1 | Separate `farm-activities` Cosmos DB container. Not embedded in profile. |
| Sensor data placeholders | IoT sensor time series schema | P2 | Schema-ready when cooperative sensor deployments begin. |
| GDD calculator | Growing Degree Days from weather + planting date | P3 | Bayer AgPowered pattern. Useful agent concept for crop stage prediction. |