# Buyer-Seller Matching: Algorithm & Open-Source Research

## TOPSIS Algorithm (used in AVIS Market Intelligence Agent)

**TOPSIS** (Technique for Order of Preference by Similarity to Ideal Solution) — a multi-criteria decision-making method proposed by Hwang & Yoon (1981).

### How It Works

1. **Normalize** — Convert all criteria to a common scale (vector normalization)
2. **Weight** — Multiply normalized values by farmer's preference weights
3. **Ideal Best & Worst** — Identify best and worst values per criterion across all buyers
4. **Distance** — Calculate each buyer's Euclidean distance to ideal best (D⁺) and ideal worst (D⁻)
5. **Score** — Relative closeness: C = D⁻ / (D⁺ + D⁻) — closer to 1.0 = better match
6. **Rank** — Sort descending by score

### Why "TOPSIS-inspired" in AVIS

The architecture uses the core concept (weighted scoring + normalization + ranking) but simplifies it:
- Weights come from conversational LLM walkthrough, not rigid numeric input
- Scoring may be simplified vs. full academic TOPSIS
- Privacy-gated disclosure adds a consent layer not present in standard TOPSIS

### Python Libraries Implementing TOPSIS

| Library | Install | Notes |
|---------|---------|-------|
| `scikit-criteria` | `pip install scikit-criteria` | Full MCDM toolkit (TOPSIS, ELECTRE, PROMETHEE) |
| `pymcdm` | `pip install pymcdm` | Lightweight MCDM methods collection |
| `mcdm` | `pip install mcdm` | Another MCDM toolkit |

For the prototype, TOPSIS is ~20 lines of Python — no external dependency needed.

---

## Real-World Open-Source Buyer-Seller Matching

### Agricultural / Marketplace Platforms

| Project | Description | Relevance |
|---------|-------------|-----------|
| **Open Food Network** | Open-source food marketplace connecting farmers to buyers (food hubs, retailers). Ruby on Rails. | Closest to AVIS use case — has matching logic built in |
| **Sharetribe** (Community Ed.) | Generic two-sided marketplace platform with buyer-seller discovery | Not agriculture-specific |
| **Digital Green / CropIn** | AgTech platforms with market linkage features | Partially open-source; core matching is proprietary |

### Algorithm Libraries (Build Your Own)

| Library | Language | Use Case |
|---------|----------|----------|
| **matching** (`pip install matching`) | Python | Stable matching (Gale-Shapley) — adaptable for buyer-seller |
| **scipy.optimize.linear_sum_assignment** | Python | Hungarian algorithm for optimal one-to-one assignment |
| **Google OR-Tools** | Python/C++/Java | Constraint programming + optimization with complex constraints |
| **NetworkX** | Python | Graph-based bipartite matching algorithms |
| **Elasticsearch / OpenSearch** | Multi | Discovery/filtering step — find buyers by crop, region, quantity |

### What Production Systems Actually Use

Most real-world agricultural buyer-seller matching is **custom-built** using:
1. **Elasticsearch** for discovery/filtering (crop type, region, quantity range)
2. **MCDM or optimization library** for scoring (TOPSIS, OR-Tools, scipy)
3. **Recommendation engine** (collaborative or content-based filtering)
4. **LLM layer** (emerging) for conversational preference elicitation

Platforms like Alibaba and IndiaMART use similar patterns internally but are proprietary.

### AVIS Approach Summary

AVIS combines three patterns into a modern hybrid:
- **Conversational AI** — LLM-guided preference elicitation (replaces rigid forms)
- **Classical MCDM** — Deterministic, explainable TOPSIS ranking
- **Privacy-by-design** — Consent gate before buyer disclosure

This is more sophisticated than most open-source marketplace platforms (which use simple filter + sort) and aligns with emerging best practices in agricultural market linkage systems.

---

*Research compiled for AVIS Asia prototype — Market Intelligence Agent design reference.*
