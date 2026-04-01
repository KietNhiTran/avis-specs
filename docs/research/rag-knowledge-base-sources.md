# RAG Knowledge Base — FAO/IRRI Rice Document Sources

Curated list of freely available FAO and IRRI documents for the AVIS Asia RAG vector store (Azure AI Search). Organized by priority and agent use case.

---

## Priority 1 — Core Agronomic Knowledge (Load First)

These documents provide the foundational rice production knowledge that the **Orchestrator Agent** and **Climate Risk Agent** need for grounding recommendations.

| # | Document | Source | Year | Pages | License | Download URL |
|---|----------|--------|------|-------|---------|-------------|
| 1 | **12 Steps Required for Successful Rice Production** | IRRI | — | ~20 | CC BY-NC-SA 3.0 | `https://knowledgebank.irri.org/images/docs/12-Steps-Required-for-Successful-Rice-Production.pdf` |
| 2 | **A Farmer's Primer on Growing Rice** | IRRI | — | ~220 | CC BY-NC-SA 3.0 | `https://books.irri.org/9712200299_content.pdf` |
| 3 | **Save and Grow in practice: Maize, rice, wheat** | FAO | 2015 | ~120 | CC BY 4.0 | `https://openknowledge.fao.org/bitstreams/f662ded3-9be0-4718-9fb1-4874d63c93ce/download` (item page: `https://openknowledge.fao.org/items/f662ded3-9be0-4718-9fb1-4874d63c93ce`) |
| 4 | **Save and Grow** (original) | FAO | 2011 | ~116 | CC BY 4.0 | Item page: `https://openknowledge.fao.org/items/fc71473c-23fa-48fd-9918-bec02e3bd826` |
| 5 | **Growing lowland rice: a production handbook** | FAO/IRRI | — | ~80 | CC BY 4.0 | `https://www.fao.org/fileadmin/user_upload/ivc/docs/Growing%20lowland%20rice_production%20handbook.pdf` |

## Priority 2 — Southeast Asia & Climate Adaptation

Documents directly relevant to the **Climate Risk & Early Advisory Agent** for Vietnam/SE Asia context.

| # | Document | Source | Year | Pages | License | Download URL |
|---|----------|--------|------|-------|---------|-------------|
| 6 | **Best Management Practices for rainfed lowland rice in Cambodia** | IRRI | — | ~30 | CC BY-NC-SA 3.0 | `https://knowledgebank.irri.org/images/docs/Best-Management-Practices-for-rainfed-lowland-rice-in-Cambodia-Kampong-Cham-and-Siem-Reap-province.pdf` |
| 7 | **Best Management Practices for rainfed lowland rice in Lao PDR** | IRRI | — | ~30 | CC BY-NC-SA 3.0 | `https://knowledgebank.irri.org/images/docs/Best-Management-Practices-for-rainfed-lowland-rice-in-Lao-PDR.pdf` |
| 8 | **Climate Change and Rice Economy in Asia: Implications for trade policy** | FAO | 2018 | 62 | CC BY 4.0 | `https://openknowledge.fao.org/bitstreams/228de799-d90c-43e1-8b38-a9c9dbf000d9/download` |
| 9 | **Rice landscapes and climate change: Options for mitigation in rice-based agroecosystems and the scaling-up of climate-smart rice cultivation technologies in Asia** (Workshop report) | FAO | 2019 | 56 | CC BY 4.0 | `https://openknowledge.fao.org/bitstreams/61b18be0-b95b-49ee-acc0-8c474ff61f79/download` |
| 10 | **Agroforestry in rice production landscapes in Southeast Asia: a practical manual** | FAO | 2017 | 106 | CC BY 4.0 | `https://openknowledge.fao.org/bitstreams/4e26c3d6-39fc-4c67-afdf-43b106f213c7/download` |

## Priority 3 — Specialized Topics

Documents for specific agent capabilities (pest/disease, market, postharvest).

| # | Document | Source | Year | Pages | License | Download URL |
|---|----------|--------|------|-------|---------|-------------|
| 11 | **A Primer on Organic-based Rice Farming** | IRRI | — | ~60 | CC BY-NC-SA 3.0 | `https://books.irri.org/9711041898_content.pdf` |
| 12 | **Guidelines for Dry Seeded Rice in Bangladesh** | IRRI | — | ~20 | CC BY-NC-SA 3.0 | `https://knowledgebank.irri.org/images/docs/dsr-bangladesh-english.pdf` |
| 13 | **Guidelines for Dry Seeded Rice in Nepal** | IRRI | — | ~20 | CC BY-NC-SA 3.0 | `https://knowledgebank.irri.org/images/docs/dsr-nepal-english.pdf` |
| 14 | **The multiple goods and services of Asian rice production systems** | FAO | 2014 | 45 | CC BY 4.0 | `https://openknowledge.fao.org/bitstreams/eeb48cda-a0d8-46e4-8069-931a82f69d0a/download` |
| 15 | **Save & Grow: Integrating Rice, Fish and Aquatic Biodiversity** | FAO | 2013 | — | CC BY 4.0 | Item page: `https://openknowledge.fao.org/items/a3b2de3e-2b40-44f9-9f0a-d93376d5526b` |

---

## Web Content to Scrape (IRRI Rice Knowledge Bank)

The IRRI Knowledge Bank (`knowledgebank.irri.org`) has structured HTML content that should be scraped and chunked for the vector store. License: **CC BY-NC-SA 3.0**.

### Step-by-Step Production Guides
| Section | URL | Content Coverage |
|---------|-----|-----------------|
| Pre-planting | `knowledgebank.irri.org/step-by-step-production/pre-planting` | Variety selection, crop calendar, seed quality, field preparation |
| Growth | `knowledgebank.irri.org/step-by-step-production/growth` | Planting, soil fertility, pest/disease management, water management, weed control |
| Postharvest | `knowledgebank.irri.org/step-by-step-production/postharvest` | Harvesting, drying, storage, milling, by-products |

### Decision Tools (reference data for agent logic)
| Tool | URL | Use Case |
|------|-----|----------|
| Rice Doctor | `knowledgebank.irri.org/decision-tools/rice-doctor` | Pest/disease diagnosis fact sheets → Climate Risk Agent |
| Crop Manager | `knowledgebank.irri.org/decision-tools/crop-manager` | Nutrient management recommendations |
| Weed Identification | `knowledgebank.irri.org/decision-tools/weed-identification` | Weed ID and management |
| Growth Stage Factors | `knowledgebank.irri.org/decision-tools/growth-stages-and-important-management-factors` | Critical management factors per growth stage |

### Training Materials
| Resource | URL | Use Case |
|----------|-----|----------|
| Fact Sheets | `knowledgebank.irri.org/training/fact-sheets` | Quick-reference answers for farmer queries |
| Training Resources | `knowledgebank.irri.org/training/training-resources` | Extension worker materials |

---

## Supplementary Data Sources (Not for RAG, but for Agent APIs)

| Source | URL | Use |
|--------|-----|-----|
| FAOSTAT Bulk Data (Asia crops) | `fenixservices.fao.org/faostat/static/bulkdownloads/` | Historical production/yield data → Market Intelligence Agent |
| AGROVOC Vocabulary | `agrovoc.fao.org` | Standardized agricultural terminology for NLP/entity extraction |
| World Rice Statistics (IRRI) | `ricestat.irri.org` | Rice price/trade statistics → Market Intelligence Agent |
| Ricepedia | `ricepedia.org` | Rice variety encyclopedia |

---

## Licensing Summary

| Source | License | Commercial Use | Attribution Required |
|--------|---------|---------------|---------------------|
| FAO (OpenKnowledge) | CC BY 4.0 | Yes | Yes |
| IRRI (Knowledge Bank) | CC BY-NC-SA 3.0 | **No** (non-commercial) | Yes, ShareAlike |
| IRRI (Rice Today) | CC BY-NC-SA 4.0 | **No** (non-commercial) | Yes, ShareAlike |
| IRRI (books.irri.org) | CC BY-NC-SA 3.0 | **No** (non-commercial) | Yes, ShareAlike |

> **Note for MVP**: IRRI's NC license is fine for a non-commercial prototype/demo. If AVIS goes to production with commercial use, FAO documents (CC BY 4.0) are safe. IRRI content would need a licensing agreement or replacement with FAO equivalents.

---

## Recommended MVP Loading Order

For the initial RAG vector store build, load in this order:

1. **#1** — 12 Steps for Successful Rice Production (compact, practical, high-value)
2. **#2** — Farmer's Primer on Growing Rice (comprehensive baseline knowledge)
3. **IRRI Knowledge Bank web scrape** — Step-by-step guides (pre-planting, growth, postharvest)
4. **#3** — Save and Grow in Practice: Maize, Rice, Wheat (sustainable intensification)
5. **#8** — Climate Change and Rice Economy in Asia (climate policy context)
6. **#9** — Rice Landscapes and Climate Change workshop report (CSA practices)
7. **#6, #7** — Best Management Practices Cambodia/Lao (SE Asia rainfed context)
8. **#10** — Agroforestry in rice production landscapes SE Asia
9. **Rice Doctor fact sheets** — Pest/disease diagnosis content
10. Remaining Priority 3 documents

**Estimated total corpus**: ~800-1000 pages of PDF content + ~200 web pages of structured HTML content.
