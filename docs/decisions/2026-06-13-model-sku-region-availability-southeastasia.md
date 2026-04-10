# Model & SKU Selection for Azure AI Foundry in Southeast Asia

**Date:** 2026-06-13
**Status:** Accepted

**Context:**
The stage-3 Azure AI Foundry deployment (`concept/infra/bicep/stage-3-ai-services/`) targets the `southeastasia` region. The original configuration used `gpt-4o` (2024-08-06) and `text-embedding-ada-002` with the `GlobalStandard` SKU. Both models failed to deploy — `gpt-4o` is not available in `southeastasia` under any SKU, and `text-embedding-ada-002` was scheduled for retirement. Two prior PRs (#86, #87) attempted fixes by changing only the SKU without addressing the underlying model availability gap.

Further investigation revealed that **no embedding model** (`text-embedding-3-large`, `text-embedding-3-small`, `text-embedding-ada-002`) is available via the `GlobalStandard` SKU in `southeastasia`. The Microsoft Learn Global Standard model availability table shows `-` for all embedding columns for the `southeastasia` row.

**Options Considered:**

| Option | LLM | Embedding | LLM SKU | Embedding SKU | Pros | Cons |
|--------|-----|-----------|---------|---------------|------|------|
| A — Original | gpt-4o 2024-08-06 | text-embedding-ada-002 | GlobalStandard | GlobalStandard | N/A | Neither model available in southeastasia |
| B — gpt-4.1 + embedding-3-large (both GlobalStandard) | gpt-4.1 2025-04-14 | text-embedding-3-large | GlobalStandard | GlobalStandard | Latest models | Embedding fails — GlobalStandard not available for any embedding in southeastasia |
| C — gpt-4.1 (GlobalStandard) + embedding-3-large (Standard) | gpt-4.1 2025-04-14 | text-embedding-3-large | GlobalStandard | Standard | Both deploy successfully; latest models | Embedding uses regional capacity (not global pool); mixed SKU types |
| D — Move to a different region | gpt-4o / any | any | any | any | Full model catalogue | Adds cross-region latency; breaks co-location with other AVIS resources |

**Decision:**
**Option C — gpt-4.1 (GlobalStandard) + text-embedding-3-large (Standard).**

- **gpt-4.1** (2025-04-14) replaces `gpt-4o` — confirmed available in `southeastasia` via `GlobalStandard`.
- **text-embedding-3-large** replaces `text-embedding-ada-002` — deployed with `Standard` (regional) SKU since `GlobalStandard` is unavailable for any embedding model in `southeastasia`.

**Trade-offs:**

| Gain | Loss |
|------|------|
| Deployments succeed in southeastasia — unblocks CI/CD pipeline | Mixed SKU types (GlobalStandard for LLM, Standard for embedding) adds operational nuance |
| gpt-4.1 is a newer, more capable model than gpt-4o | gpt-4.1 may have different pricing or behaviour vs gpt-4o |
| text-embedding-3-large (3072 dimensions) outperforms ada-002 (1536 dimensions) | Standard SKU uses regional capacity rather than global pool — may have different quota/throttling characteristics |
| Co-location with all other AVIS resources in southeastasia preserved | If Microsoft adds GlobalStandard embedding support for southeastasia later, manual migration would be needed to unify SKUs |

**Evidence:**
- Microsoft Learn — [Azure OpenAI Model Availability](https://learn.microsoft.com/en-us/azure/ai-services/openai/concepts/models): Global Standard availability table for `southeastasia` shows `✅` for gpt-4.1 but `-` for all embedding model columns.
- GitHub Actions failures on issue #84 and PRs #86, #87 confirmed deployment errors for the original models.

**Impact:**
- **Modified:** `concept/infra/bicep/stage-3-ai-services/modules/foundry.bicep`
  - `gpt41Deployment`: model `gpt-4.1`, version `2025-04-14`, SKU `GlobalStandard`, capacity 10
  - `textEmbeddingDeployment`: model `text-embedding-3-large`, version `1`, SKU `Standard`, capacity 120
- **Downstream:** `deploy.sh` reads deployment names via Bicep outputs — no changes required (output names unchanged).
- **Docs:** `concept/docs/ARCHITECTURE.md` still references old model names — update recommended as a follow-up.
