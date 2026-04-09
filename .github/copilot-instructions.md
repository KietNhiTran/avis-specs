# AVIS Prototype — Copilot Instructions

## Project Overview

AVIS (Agricultural Value Intelligence System) is a multi-agent platform for smallholder farmers in Southeast Asia. The codebase is Python-only, built on FastAPI + Azure services, deployed as containerised microservices via Azure Container Apps.

- **Infra:** Bicep (stages 1–7)
- **Apps:** FastAPI microservices (stages 10–16) in `concept/apps/`
- **Data:** Cosmos DB, Azure AI Search, Azure OpenAI

## 1. Git Branching

**Always create a feature branch before implementing changes.**

- Branch from `master` using the pattern: `feature/<stage-or-scope>/<short-description>`
  - Examples: `feature/stage-10/a2a-wrapper`, `feature/infra/apim-rate-limiting`, `feature/docs/trade-off-records`
- For bug fixes: `fix/<stage-or-scope>/<short-description>`
- Never commit directly to `master`.
- Each feature branch should address a single, cohesive change. Do not bundle unrelated changes.
- Write clear commit messages: `<type>(<scope>): <description>` (e.g., `feat(stage-10): add A2A agent card wrapper`)

## 2. Testing Requirements

**Every new implementation must include tests.**

### Unit Tests
- Create a `tests/` directory inside each stage's root (e.g., `concept/apps/stage-10-agent-registry/tests/`)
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
cd concept/apps/stage-{N}-{name}
pip install -r requirements.txt
pip install pytest pytest-asyncio httpx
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

### App Stage Layout
Follow this structure for new or modified stages:
```
concept/apps/stage-{N}-{name}/
├── requirements.txt
├── deploy.sh
├── .env.example
├── README.md
├── tests/
│   ├── conftest.py
│   ├── test_models.py
│   └── integration/
└── src/app/          (or app/ — match the existing stage's convention)
    ├── __init__.py
    ├── main.py       (create_app() factory)
    ├── config.py     (pydantic-settings, @lru_cache)
    ├── identity.py   (DefaultAzureCredential)
    ├── telemetry.py  (OpenTelemetry setup)
    ├── models.py     (Pydantic models)
    ├── routes/       (FastAPI routers)
    ├── services/     (business logic)
    └── clients/      (HTTP clients to other services)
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
Example: zd-ca-registry-dev-ase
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
