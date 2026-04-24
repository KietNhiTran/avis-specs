# AVIS RAG Corpus Manifest

**Generated:** 2026-04-15
**Branch:** `feature/rag/local-execute-116-117-118`

## Summary

| Category | Files | Pages | Chars |
|----------|------:|------:|------:|
| PDF — priority-1-core-agronomic | 3 | 383 | 437,721 |
| PDF — priority-2-climate-sea | 5 | 295 | 594,432 |
| PDF — priority-3-specialized | 2 | 232 | 155,678 |
| PDF — vietnam-mekong-delta | 13 | 472 | 921,042 |
| Markdown — web-scraped | 21 | — | — |
| **Total** | **44** | **1,382+** | **2,108,873+** |

## PDF Corpus

| Folder | File | Size KB | Pages | Chars | Org |
|--------|------|--------:|------:|------:|-----|
| priority-1-core-agronomic | 01-irri-12-steps-successful-rice-production.pdf | 1,210 | 31 | 26,267 | IRRI |
| priority-1-core-agronomic | 02-irri-farmers-primer-growing-rice.pdf | 40,027 | 228 | 65,116 | IRRI |
| priority-1-core-agronomic | 03-fao-save-and-grow-in-practice-2015.pdf | 12,482 | 124 | 346,338 | FAO |
| priority-2-climate-sea | 06-irri-bmp-rainfed-rice-cambodia.pdf | 2,774 | 32 | 37,225 | IRRI |
| priority-2-climate-sea | 07-irri-bmp-rainfed-rice-lao-pdr.pdf | 2,615 | 34 | 40,142 | IRRI |
| priority-2-climate-sea | 08-fao-climate-change-rice-economy-asia-2018.pdf | 1,605 | 64 | 165,080 | FAO |
| priority-2-climate-sea | 09-fao-rice-landscapes-climate-change-asia-2019.pdf | 4,884 | 59 | 100,923 | FAO |
| priority-2-climate-sea | 10-fao-agroforestry-rice-landscapes-sea-2017.pdf | 5,252 | 106 | 251,062 | FAO |
| priority-3-specialized | 11-irri-primer-organic-rice-farming.pdf | 71,375 | 187 | 64,493 | IRRI |
| priority-3-specialized | 14-fao-multiple-goods-services-asian-rice-2014.pdf | 2,946 | 45 | 91,185 | FAO |
| vietnam-mekong-delta | v01-cgiar-digital-resources-climate-rice-mekong-delta-2022.pdf | 1,577 | 10 | 16,186 | CGIAR |
| vietnam-mekong-delta | v02-cgiar-field-testing-digital-tools-rice-mekong-delta-2023.pdf | 2,616 | 14 | 23,454 | CGIAR |
| vietnam-mekong-delta | v03-cgiar-climate-risk-rice-shrimp-mekong-delta-2023.pdf | 2,634 | 38 | 108,712 | CGIAR |
| vietnam-mekong-delta | v04-cgiar-1m5r-rice-management-mekong-delta-2021.pdf | 87 | 4 | 9,380 | CGIAR |
| vietnam-mekong-delta | v05-cgiar-climate-change-perceptions-policies-vietnam-2015.pdf | 911 | 41 | 59,929 | CGIAR |
| vietnam-mekong-delta | v06-cgiar-early-rice-planting-impact-mekong-delta-2021.pdf | 1,575 | 64 | 133,710 | CGIAR |
| vietnam-mekong-delta | v07-cgiar-digital-salinity-maps-mekong-delta-2024.pdf | 8,804 | 126 | 166,239 | CGIAR |
| vietnam-mekong-delta | v08-cgiar-land-use-analysis-13-provinces-mekong-delta-2024.pdf | 3,294 | 55 | 80,268 | CGIAR |
| vietnam-mekong-delta | v09-cgiar-tra-hat-village-needs-assessment-bac-lieu-2015.pdf | 2,143 | 70 | 169,223 | CGIAR |
| vietnam-mekong-delta | v10-cgiar-climate-info-services-mekong-delta-fgd-2024.pdf | 6,699 | 9 | 12,365 | CGIAR |
| vietnam-mekong-delta | v11-cgiar-ndvi-drought-rice-mekong-delta-2023.pdf | 3,822 | 1 | 4,148 | CGIAR |
| vietnam-mekong-delta | v16-mdpi-climate-change-impacts-rice-mekong-delta-2020.pdf | 12,485 | 21 | 71,980 | MDPI |
| vietnam-mekong-delta | v17-mdpi-rice-improvement-vietnam-regional-disparities-2026.pdf | 1,455 | 19 | 65,448 | MDPI |

## Web-Scraped Corpus (Markdown)

| Subfolder | Files | Source |
|-----------|------:|--------|
| rice-doctor | 3 | IRRI Rice Knowledge Bank |
| step-by-step/growth | 1 | IRRI Rice Knowledge Bank |
| step-by-step/postharvest | 6 | IRRI Rice Knowledge Bank |
| step-by-step/pre-planting | 1 | IRRI Rice Knowledge Bank |
| training | 10 | IRRI Rice Knowledge Bank |

## Download Sources

- **CGIAR (v01–v11):** DSpace 7 REST API (`/server/api/core/bitstreams/{uuid}/content`) — no rate-limiting
- **MDPI (v16–v17):** Direct urllib with `Referer` header to article page
- **Priority 1–3:** Previously downloaded via `download_documents.py`
- **Web-scraped:** IRRI Rice Knowledge Bank via `scrape_irri_knowledgebank.py`

## Notes

- All PDFs confirmed text-based (PyMuPDF extraction validated)
- Tables: text content extracted via `get_text("text")` — structure flattened but data searchable
- Charts/maps: only captions extracted; visual data in chart images is not OCR'd (acceptable for MVP)
- v12–v15 from original list were already available in priority-1/2/3 folders or skipped
