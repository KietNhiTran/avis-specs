# AVIS Prototype — Copilot Instructions

## Project Overview

AVIS (Agricultural Value Intelligence System) is a multi-agent platform for smallholder farmers in Southeast Asia. The codebase is a Python-first monorepo built on FastAPI + Microsoft Agent Framework + Azure services, deployed as containerised microservices via Azure Container Apps.

- **Infra:** Bicep modules in `infra/` (stamp-based deployment)
- **Apps:** Python services in `src/`, shared library in `src/shared/`
- **Data:** Cosmos DB, Azure AI Search, Azure AI Foundry V2

## 1. Git Branching

**Always create a feature branch before implementing changes.**

- Branch from `master` using the pattern: `feature/<scope>/<short-description>`
  - Examples: `feature/infra/apim-rate-limiting`, `feature/orchestrator/a2a-wrapper`, `feature/docs/trade-off-records`, `feature/repo/align-monorepo-structure`
- For bug fixes: `fix/<scope>/<short-description>`
- Never commit directly to `master`.
- Each feature branch should address a single, cohesive change. Do not bundle unrelated changes.
- Write clear commit messages: `<type>(<scope>): <description>` (e.g., `feat(orchestrator): add A2A agent card wrapper`)

## 2. Testing Requirements

**Every new implementation must include tests.**

### Unit Tests
- Create a `tests/` directory inside each service's root (e.g., `src/orchestrator-agent/tests/`)
- Use `pytest` as the test framework
- Name test files `test_<module>.py` (e.g., `test_models.py`, `test_repository.py`)
- Use `conftest.py` for shared fixtures
- Mock external dependencies (Cosmos DB, Azure Identity, HTTP clients) — never call live Azure services in unit tests
- Aim for coverage of: model validation, business logic, error paths

### Integration Tests
- Create integration tests when the change involves:
  - API endpoint behaviour (test via `httpx.AsyncClient` + FastAPI `TestClient`)
  - Cross-service communication (e.g., dashboard ↔ registry)
  - Database interactions (use Cosmos DB emulator or mock container)
- Place in `tests/integration/` subdirectory
- Prefix with `test_integration_` for easy filtering: `pytest -k integration`

### Running Tests
```bash
cd src/{service-name}
pip install -e ".[dev]"       # or: pip install -e . && pip install pytest pytest-asyncio httpx
pytest tests/ -v
```

## 3. Trade-off Documentation

**When making architectural or design trade-offs, document them.**

- Create a record in `docs/decisions/` using the filename pattern: `YYYY-MM-DD-<short-title>.md`
- Use this structure:
  ```
  # <Title>
  **Date:** YYYY-MM-DD
  **Status:** Accepted | Superseded | Deprecated
  **Context:** Why this decision was needed
  **Options Considered:** What alternatives were evaluated
  **Decision:** What was chosen and why
  **Trade-offs:** What we gain vs. what we lose
  **Impact:** Which files/stages/services are affected
  ```
- Reference the decision record in relevant code comments when the trade-off is non-obvious
- Examples of decisions worth documenting:
  - Choosing a wrapper over full A2A compliance
  - Using a centralised registry vs. self-hosted agent cards
  - Schema changes that affect multiple stages

## 4. Project Structure Conventions

### Monorepo Layout
```
avis-prototype/
├── .github/workflows/         # CI/CD workflows
├── infra/                     # All Bicep infrastructure
│   ├── main.bicep             # Stamp entry point (subscription scope, deploys all stages)
│   ├── main.bicepparam        # Default stamp parameters
│   ├── modules/
│   │   ├── platform/          # Platform-wide resources (monitoring)
│   │   └── stamp/             # Per-stamp modules
│   │       ├── foundation/    # Stage 1: Identities + Key Vault + Monitoring
│   │       │   ├── foundation.bicep     # Stage orchestrator
│   │       │   ├── identity.bicep
│   │       │   ├── keyvault.bicep
│   │       │   ├── monitoring.bicep
│   │       │   └── rbac-keyvault.bicep
│   │       ├── data/          # Stage 2: Cosmos DB + AI Search + Storage
│   │       │   ├── data.bicep           # Stage orchestrator
│   │       │   ├── cosmosdb.bicep
│   │       │   ├── search.bicep
│   │       │   ├── storage.bicep
│   │       │   ├── diagnostics.bicep
│   │       │   ├── diagnostics-cosmosdb.bicep
│   │       │   ├── rbac.bicep
│   │       │   ├── rbac-cosmosdb.bicep
│   │       │   └── rbac-search.bicep
│   │       └── ai-services/   # Stage 3: Azure AI Foundry V2
│   │           ├── ai-services.bicep    # Stage orchestrator
│   │           ├── foundry.bicep
│   │           ├── speech.bicep
│   │           ├── speech-secret.bicep
│   │           ├── rbac-foundry.bicep
│   │           └── rbac-speech.bicep
│   └── parameters/            # Per-stamp parameter overrides
├── src/                       # All application source code
│   ├── shared/                # Common library (avis_shared)
│   ├── orchestrator/          # Orchestrator Agent (has Dockerfile) → zd-ca-orchestrator-dev-sea
│   ├── climate/               # Climate Risk Agent (has Dockerfile) → zd-ca-climate-dev-sea
│   ├── market/                # Market Intelligence Agent (has Dockerfile) → zd-ca-market-dev-sea
│   ├── dashboard/             # Operations Dashboard (has Dockerfile) → zd-ca-dashboard-dev-sea
│   └── data-generator/        # Data seeding CLI tool (no Dockerfile, not deployed)
├── concept/docs/              # Architecture documentation
├── data/                      # RAG knowledge base documents
├── docs/                      # Decisions, governance, research
└── prototype.yaml
```

### Service Layout (Python)
Follow this structure for each Python service in `src/`:
```
src/{service-name}/
├── pyproject.toml             # Package metadata + dependencies
├── Dockerfile                 # Service container image (build context = repo root)
├── {package-name}/            # Service-named package directory
│   ├── __init__.py
│   ├── app.py                 # FastAPI application entry point
│   ├── agent.py               # Microsoft Agent Framework agent definition
│   ├── config.py              # pydantic-settings, @lru_cache
│   ├── prompts/               # LLM prompt templates
│   ├── routes/                # FastAPI routers (if needed)
│   ├── services/              # Business logic
│   └── clients/               # HTTP clients to other services
└── tests/
    ├── conftest.py
    ├── test_*.py
    └── integration/
```

### Python Conventions
- Use `from __future__ import annotations` in all modules
- Pydantic models with `Field(alias="camelCase")` for API contracts
- `@lru_cache` for singleton settings and credential instances
- Type hints on all function signatures
- snake_case for files, modules, functions, variables
- PascalCase for classes

### Azure Resource Naming (Microsoft ALZ)
```
Pattern: {zone_id}-{type}-{service}-{env}-{region_short}
Example: zd-ca-orchestrator-dev-sea
```

## 5. Code Quality

- Do not add features, refactor code, or make improvements beyond what was requested
- When modifying existing files, preserve the existing style and patterns in that file
- Validate changes against downstream consumers before altering shared models or API contracts
- When a model change affects multiple stages, list all impacted files before proceeding

## 6. Security

- Never hardcode credentials, connection strings, or API keys
- Use `DefaultAzureCredential` / managed identity for all Azure service auth
- API keys are fallback only, loaded from environment variables
- Validate all external input at API boundaries
- Follow OWASP Top 10 guidelines

## 7. Microsoft Agent Framework (Python)

**All agent services MUST be built using the [Microsoft Agent Framework](https://github.com/microsoft/agent-framework).**

The framework is installed via `pip install agent-framework` (with provider extras like `agent-framework-foundry`). See `docs/research/microsoft-agent-framework-learning.md` for a getting-started overview, but always consult the latest documentation and code samples at https://github.com/microsoft/agent-framework for deeper reuse.

### Core Pattern — FoundryChatClient + Agent + @tool

All AVIS agents connect to Azure AI Foundry V2 models via `FoundryChatClient`:

```python
from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential

client = FoundryChatClient(
    project_endpoint=settings.foundry_project_endpoint,
    model=settings.foundry_model,
    credential=DefaultAzureCredential(),
)

@tool(approval_mode="never_require")
def my_tool(param: str) -> str:
    """Tool description — docstring becomes the LLM tool schema."""
    ...

agent = Agent(
    client=client,
    name="MyAgent",
    instructions="System prompt...",
    tools=[my_tool],
)

result = await agent.run("user query")
```

### Key Rules
- **`FoundryChatClient`** is the standard provider for all deployed agents (Azure AI Foundry Responses API)
- **`@tool`** decorator converts Python functions into LLM-callable tools; the docstring and type hints auto-generate the JSON schema
- **Do NOT** use the raw `openai.AzureOpenAI` SDK directly — always go through the Agent Framework's `Agent.run()`
- Use `DefaultAzureCredential` (not `AzureCliCredential`) in production code; CLI credential is for local dev samples only
- Environment variables for Foundry: `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL`
- Use `AgentSession` for multi-turn conversations; `HistoryProvider` for persistence
- Use middleware (`AgentMiddleware`, `ChatMiddleware`, `FunctionMiddleware`) for cross-cutting concerns (logging, telemetry)
- Use context providers for injecting dynamic context (memory, RAG) before each agent run
- For multi-agent orchestration, use the framework's built-in patterns (sequential, concurrent, handoff, group chat, magentic)

### What NOT to do
- Do not use `openai.AzureOpenAI` or `openai.AsyncAzureOpenAI` directly
- Do not manually construct chat completion messages — let `Agent.run()` handle the message lifecycle
- Do not manually implement tool-call parsing — the framework handles function invocation automatically

## 8. Querying Microsoft Documentation

You have access to MCP tools called `microsoft_docs_search`, `microsoft_docs_fetch`, and `microsoft_code_sample_search` - these tools allow you to search through and fetch Microsoft's latest official documentation and code samples, and that information might be more detailed or newer than what's in your training data set.

When handling questions around how to work with native Microsoft technologies, such as C#, F#, ASP.NET Core, Microsoft.Extensions, NuGet, Entity Framework, agent framework, foundry, azure, the `dotnet` runtime etc - please use these tools for research purposes when dealing with specific / narrowly defined questions that may occur.
