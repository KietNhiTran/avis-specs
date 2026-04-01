# RAG Knowledge Base — Ingestion Guide

This folder contains the source documents for the AVIS Asia RAG (Retrieval-Augmented Generation) vector store, backed by **Azure AI Search**.

The index schema is designed for **multi-crop expansion** from day one — adding a new crop requires no schema changes, just new documents with a different `crop` value.

---

## Folder Structure

```
data/rag/
├── README.md                          ← You are here
├── ingest.py                          ← Ingestion pipeline → Azure AI Search
├── .env.template                      ← Copy to .env and fill in Azure credentials
├── download_documents.py              ← Re-download PDFs (idempotent, skips existing)
├── scrape_irri_knowledgebank.py       ← Scrape IRRI web content to markdown
│
├── priority-1-core-agronomic/         ← Load FIRST — foundational rice knowledge
│   ├── 01-irri-12-steps-successful-rice-production.pdf
│   ├── 02-irri-farmers-primer-growing-rice.pdf
│   └── 03-fao-save-and-grow-in-practice-2015.pdf
│
├── priority-2-climate-sea/            ← Load SECOND — climate & SE Asia context
│   ├── 06-irri-bmp-rainfed-rice-cambodia.pdf
│   ├── 07-irri-bmp-rainfed-rice-lao-pdr.pdf
│   ├── 08-fao-climate-change-rice-economy-asia-2018.pdf
│   ├── 09-fao-rice-landscapes-climate-change-asia-2019.pdf
│   └── 10-fao-agroforestry-rice-landscapes-sea-2017.pdf
│
├── priority-3-specialized/            ← Load THIRD — organic farming, ecosystem services
│   ├── 11-irri-primer-organic-rice-farming.pdf
│   └── 14-fao-multiple-goods-services-asian-rice-2014.pdf
│
└── web-scraped/                       ← Load LAST — scraped IRRI Knowledge Bank articles
    ├── step-by-step/                  ← Production guides (pre-planting → postharvest)
    ├── rice-doctor/                   ← Pest/disease diagnostic fact sheets
    └── training/                      ← Training module fact sheets
```

---

## Ingestion Priority & Loading Order

Load documents into the Azure AI Search index in this order. Earlier documents get higher relevance weight if your scoring profile supports boosting by metadata.

### Priority 1 — Core Agronomic Knowledge (load first)
| File | Source | License | Why It Matters |
|------|--------|---------|----------------|
| `01-irri-12-steps-successful-rice-production.pdf` | IRRI | CC BY-NC-SA 3.0 | Concise best-practice checklist — the Orchestrator Agent's primary grounding |
| `02-irri-farmers-primer-growing-rice.pdf` | IRRI | CC BY-NC-SA 3.0 | Comprehensive rice science textbook (~220 pages, 39 MB) |
| `03-fao-save-and-grow-in-practice-2015.pdf` | FAO | CC BY 4.0 | Sustainable intensification practices for rice, maize, wheat |

### Priority 2 — SE Asia & Climate Adaptation
| File | Source | License | Why It Matters |
|------|--------|---------|----------------|
| `06-irri-bmp-rainfed-rice-cambodia.pdf` | IRRI | CC BY-NC-SA 3.0 | Rainfed lowland practices — directly relevant to Mekong Delta climate |
| `07-irri-bmp-rainfed-rice-lao-pdr.pdf` | IRRI | CC BY-NC-SA 3.0 | Same region, complements Cambodia practices |
| `08-fao-climate-change-rice-economy-asia-2018.pdf` | FAO | CC BY 4.0 | Climate-rice economic analysis — grounds Climate Risk Agent |
| `09-fao-rice-landscapes-climate-change-asia-2019.pdf` | FAO | CC BY 4.0 | Climate-smart rice technologies across Asia |
| `10-fao-agroforestry-rice-landscapes-sea-2017.pdf` | FAO | CC BY 4.0 | Agroforestry integration in rice systems |

### Priority 3 — Specialized Topics
| File | Source | License | Why It Matters |
|------|--------|---------|----------------|
| `11-irri-primer-organic-rice-farming.pdf` | IRRI | CC BY-NC-SA 3.0 | Organic rice practices (~60 pages, 70 MB — large file) |
| `14-fao-multiple-goods-services-asian-rice-2014.pdf` | FAO | CC BY 4.0 | Ecosystem services of rice — market & sustainability context |

### Priority 4 — Web-Scraped Content
Load after all PDFs. These are smaller, focused articles scraped from IRRI Knowledge Bank.

---

## Ingestion Pipeline

### Quick Start

```bash
# 1. Copy and fill in Azure credentials
cp data/rag/.env.template data/rag/.env

# 2. Install dependencies
pip install azure-search-documents azure-identity openai pymupdf python-dotenv

# 3. Create the search index
python data/rag/ingest.py --create-index

# 4. Ingest all rice content (PDFs + web-scraped)
python data/rag/ingest.py --crop rice --content-type all

# 5. Dry-run to preview without uploading (no Azure credentials needed)
python data/rag/ingest.py --crop rice --content-type all --dry-run
```

### What the Script Does

1. **Extract** — Reads PDFs with PyMuPDF, reads markdown files directly
2. **Chunk** — Splits text into ~1000-token overlapping chunks at paragraph boundaries
3. **Tag** — Adds metadata: `crop`, `region`, `topic`, `priority`, `source_org`, `license`
4. **Embed** — Generates vectors via Azure OpenAI `text-embedding-3-small`
5. **Upload** — Upserts to Azure AI Search (idempotent via deterministic chunk IDs)

### Index Schema (crop-extensible)

Every chunk in the index has these fields — designed so adding a new crop requires **zero schema changes**:

| Field | Type | Filterable | Purpose |
|-------|------|:---:|---------|
| `id` | string | ✅ | Deterministic hash: `{crop}:{file}:{chunk_idx}` |
| `content` | string | — | The chunk text (English analyzer) |
| `content_vector` | vector | — | 1536-dim embedding for semantic search |
| `title` | string | — | Human-readable source title |
| `crop` | string | ✅ | **`rice`**, `cassava`, `maize`, etc. — the expansion key |
| `region` | string | ✅ | `global`, `southeast-asia`, `south-asia`, etc. |
| `topic` | string | ✅ | `agronomic`, `climate`, `pest-disease`, `market`, `postharvest` |
| `source_file` | string | ✅ | Original filename |
| `source_org` | string | ✅ | `FAO`, `IRRI`, `CIAT`, `WorldFish`, etc. |
| `content_type` | string | ✅ | `pdf` or `web-scraped` |
| `priority` | int | ✅ | 1 (core) → 4 (web-scraped) |
| `page_number` | int | ✅ | Page in original PDF |
| `chunk_index` | int | — | Chunk sequence within a file |
| `license` | string | ✅ | `CC BY 4.0`, `CC BY-NC-SA 3.0` |
| `source_url` | string | — | Original URL for web-scraped content |

### How Agents Query at Runtime

Agents use **hybrid search** (vector + keyword) with a **crop filter**:

```python
# Agent searching for rice climate advice
results = search_client.search(
    search_text="drought resistant rice varieties for rainfed lowland",
    vector_queries=[VectorizedQuery(vector=query_embedding, k_nearest_neighbors=5, fields="content_vector")],
    filter="crop eq 'rice' and region eq 'southeast-asia'",
    top=5,
)
```

Cross-crop queries are also possible (e.g., comparing rice and maize practices):

```python
filter="crop eq 'rice' or crop eq 'maize'"
```

---

## Crop Expansion Strategy

Adding a new crop (e.g., cassava) requires **no schema changes and no code changes**:

```
Step 1:  Create data/rag/crops/cassava/ with PDFs and/or markdown
Step 2:  python data/rag/ingest.py --crop cassava --data-dir data/rag/crops/cassava
Step 3:  Agents filter with: crop eq 'cassava'
```

### Folder Convention for Future Crops

```
data/rag/
├── priority-1-core-agronomic/     ← Rice (current MVP)
├── priority-2-climate-sea/
├── priority-3-specialized/
├── web-scraped/
│
└── crops/                          ← Future expansion
    ├── cassava/
    │   ├── core/                   ← Priority 1 cassava docs
    │   └── climate/                ← Priority 2 cassava docs
    ├── maize/
    └── aquaculture/
```

### What stays the same across crops
- Same Azure AI Search index (`avis-rag-knowledge`)
- Same embedding model and chunk size
- Same ingestion script
- Same agent query patterns (just swap the `crop` filter)

### What changes per crop
- Source documents (different organizations, e.g., CIAT for cassava, WorldFish for aquaculture)
- Region values (e.g., `sub-saharan-africa` for cassava)
- Topic values may expand (e.g., `aquaculture` topic for fish-rice systems)

---

## Licensing Summary

| Source | License | Commercial Use | Attribution Required |
|--------|---------|----------------|---------------------|
| **FAO** | CC BY 4.0 | ✅ Yes | Yes — cite FAO |
| **IRRI** | CC BY-NC-SA 3.0 | ❌ Non-commercial only | Yes — cite IRRI |

For the AVIS prototype (non-commercial research), both licenses are fine.

---

## Re-downloading Documents

If you need to re-download (e.g., files corrupted or new machine):

```bash
python data/rag/download_documents.py
```

The script is idempotent — it skips files that already exist and are > 1 KB.

**Known URL patterns:**
- IRRI Knowledge Bank: `http://www.knowledgebank.irri.org/` (must use `http://` with `www`)
- IRRI Books: `http://books.irri.org/` (must use `http://`)
- FAO OpenKnowledge: `https://openknowledge.fao.org/server/api/core/bitstreams/{UUID}/content` (the `/bitstreams/.../download` URLs return HTML, not PDFs)

---

## Scraping IRRI Knowledge Bank Web Content

```bash
python data/rag/scrape_irri_knowledgebank.py
```

This downloads HTML articles from the IRRI Knowledge Bank and saves them as clean markdown files in `web-scraped/`. See the script for details and the explanation below.

### What is web scraping and how do agents use it?

The IRRI Knowledge Bank contains hundreds of **HTML web pages** (not PDFs) with detailed rice production advice — step-by-step guides, pest/disease fact sheets, and training modules. This content only exists as web pages on `knowledgebank.irri.org`.

**Web scraping** means programmatically downloading those web pages and extracting the useful article text (stripping out navigation bars, footers, ads, etc.) into clean text or markdown files.

**The agents don't scrape at runtime.** The process is:

1. **Pre-processing (you run once):** The scraper downloads pages → extracts article text → saves as `.md` files in `web-scraped/`
2. **Ingestion (you run once):** Those `.md` files get chunked, embedded, and loaded into Azure AI Search — same as the PDFs
3. **Runtime (agents use automatically):** When a farmer asks "How do I manage brown planthopper?", the agent searches the vector store and retrieves relevant chunks from the scraped IRRI articles alongside PDF content

The scraped content complements the PDFs — PDFs are comprehensive reference books, while IRRI web articles are concise, practical, topic-specific guides.
