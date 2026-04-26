# AVIS Prototype — Copilot Instructions

## Project Overview

AVIS (Agricultural Value Intelligence System) is a multi-agent platform for smallholder farmers in Southeast Asia. Python-first monorepo: FastAPI + Microsoft Agent Framework + Azure services, deployed as containerised microservices via Azure Container Apps.

- **Infra:** Bicep modules in `infra/` (stamp-based deployment)
- **Apps:** Python services in `src/`, shared library in `src/shared/`
- **Data:** Cosmos DB (serverless), Azure AI Search, Azure AI Foundry V2

## 1. Git Branching

- Branch from `master`: `feature/<scope>/<short-description>` or `fix/<scope>/<short-description>`
- Never commit directly to `master`. One cohesive change per branch.
- Commit messages: `<type>(<scope>): <description>` (e.g., `feat(orchestrator): add A2A agent card wrapper`)

## 2. Testing Requirements

- `pytest` in `tests/` inside each service root. Name files `test_<module>.py`.
- Mock external dependencies (Cosmos DB, Azure Identity, HTTP clients) — never call live Azure services in unit tests
- Integration tests in `tests/integration/`, prefix `test_integration_`
- Run: `cd src/{service-name} && pip install -e ".[dev]" && pytest tests/ -v`

## 3. Trade-off Documentation

Document architectural decisions in `docs/decisions/YYYY-MM-DD-<short-title>.md` with: Context, Options Considered, Decision, Trade-offs, Impact.

## 4. Project Structure Conventions

### Key Directories
- `infra/modules/stamp/` — foundation (Stage 1), data (Stage 2), ai-services (Stage 3)
- `src/shared/` — `avis_shared` common library
- `src/{orchestrator,climate,market,dashboard}/` — agent services (each has Dockerfile)
- `src/data-generator/` — seed data CLI (not deployed)

### Service Layout (Python)
```
src/{service-name}/
├── pyproject.toml
├── Dockerfile                 # build context = repo root
├── {package_name}/
│   ├── app.py                 # FastAPI entry point + lifespan
│   ├── agent.py               # Agent Framework agent definition
│   ├── config.py              # pydantic-settings, @lru_cache
│   ├── models.py              # Pydantic request/response models
│   ├── tools.py               # @tool functions (LLM-callable)
│   ├── telemetry.py           # OTel + Azure Monitor bootstrap
│   ├── prompts/               # LLM prompt templates
│   ├── services/              # Business logic
│   └── clients/               # HTTP clients to other services
└── tests/
    ├── conftest.py
    ├── test_*.py
    └── integration/
```

### Python Conventions
- `from __future__ import annotations` in all modules
- Pydantic `Field(alias="camelCase")` for API contracts
- `@lru_cache` for singleton settings/credentials
- Type hints on all signatures; snake_case for everything except PascalCase classes

### Azure Resource Naming
`{zone_id}-{type}-{service}-{env}-{region_short}` → e.g. `zd-ca-orchestrator-dev-sea`

## 5. Code Quality

- Do not add features, refactor code, or make improvements beyond what was requested
- When modifying existing files, preserve the existing style and patterns in that file
- Validate changes against downstream consumers before altering shared models or API contracts
- When a model change affects multiple stages, list all impacted files before proceeding
- Run `ruff check src/` before committing — CI enforces this on every PR (F401 unused imports, F841 unused variables will fail)

## 6. Security

- Never hardcode credentials, connection strings, or API keys
- Use `DefaultAzureCredential` / managed identity for all Azure service auth
- API keys are fallback only, loaded from environment variables
- Validate all external input at API boundaries
- Follow OWASP Top 10 guidelines

## 7. Microsoft Agent Framework (Python)

**All agent services MUST be built using the [Microsoft Agent Framework](https://github.com/microsoft/agent-framework).**

Install via `pip install agent-framework` plus provider extras. Always consult https://github.com/microsoft/agent-framework for the latest API.

### Package → Import Mapping

| pip install | import |
|---|---|
| `agent-framework` | `from agent_framework import Agent, tool` |
| `agent-framework[foundry]` | `from agent_framework.foundry import FoundryChatClient` |
| `agent-framework-azure-cosmos` | `from agent_framework_azure_cosmos import CosmosHistoryProvider` |
| `agent-framework-azure-ai-search` | `from agent_framework_azure_ai_search import AzureAISearchContextProvider` |

### Core Pattern — Agent + FoundryChatClient + @tool

```python
from agent_framework import Agent, AgentSession, tool
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential

# Sync credential for FoundryChatClient
client = FoundryChatClient(
    project_endpoint=settings.foundry_project_endpoint,
    model=settings.foundry_model,
    credential=DefaultAzureCredential(),
)

# Async credential for context providers (CosmosHistoryProvider, AzureAISearchContextProvider)
history_provider = CosmosHistoryProvider(
    endpoint=settings.cosmos_endpoint,
    database_name=settings.cosmos_database,
    container_name=settings.cosmos_history_container,
    credential=AsyncDefaultAzureCredential(),
    store_inputs=True, store_outputs=True, load_messages=True,
)

agent = Agent(
    client=client,
    name="MyAgent",
    instructions="System prompt...",
    tools=[my_tool],
    context_providers=[search_provider, history_provider],  # HistoryProvider IS a ContextProvider
)

# Multi-turn: pass AgentSession with session_id
session = AgentSession(session_id="unique-id")  # No 'state' param
result = await agent.run("user query", session=session)
```

### Key Rules
- **`FoundryChatClient`** uses **sync** `DefaultAzureCredential`
- **Context providers** (`CosmosHistoryProvider`, `AzureAISearchContextProvider`) use **async** `DefaultAzureCredential` from `azure.identity.aio`
- **`HistoryProvider` extends `ContextProvider`** — pass it in `context_providers=[]`, NOT as a separate parameter
- **`AgentSession(session_id=...)`** — constructor takes only `session_id`, no `state` param
- **`@tool`** decorator: docstring → LLM schema, type hints → JSON schema. Place tools in `tools.py`
- **Environment variables**: `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL`

### Telemetry Pattern
Each agent service must include a `telemetry.py`:
```python
from agent_framework.observability import configure_otel_providers
configure_otel_providers()

# Azure Monitor — logger_name must match Python package (underscores, not hyphens)
configure_azure_monitor(connection_string=conn_str, logger_name="climate_agent")
```

### What NOT to do
- Do not use `openai.AzureOpenAI` or `openai.AsyncAzureOpenAI` directly
- Do not manually construct chat completion messages — let `Agent.run()` handle the lifecycle
- Do not manually implement tool-call parsing — the framework handles invocation automatically
- Do not pass `HistoryProvider` as a standalone kwarg — it goes in `context_providers`
- Do not mix sync/async credentials — `FoundryChatClient` = sync, context providers = async

## 8. Querying Microsoft Documentation

You have access to MCP tools called `microsoft_docs_search`, `microsoft_docs_fetch`, and `microsoft_code_sample_search` - these tools allow you to search through and fetch Microsoft's latest official documentation and code samples, and that information might be more detailed or newer than what's in your training data set.

When handling questions around how to work with native Microsoft technologies, such as C#, F#, ASP.NET Core, Microsoft.Extensions, NuGet, Entity Framework, agent framework, foundry, azure, the `dotnet` runtime etc - please use these tools for research purposes when dealing with specific / narrowly defined questions that may occur.
