# Climate Risk Alert Agent

AVIS Climate Risk Alert Agent (`zd-ca-climate-dev-sea`) — assesses weather-related agricultural risks for smallholder farmers in Southeast Asia. Built on the **Microsoft Agent Framework** with Azure AI Foundry V2 as the LLM provider.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ Climate Risk Alert Agent (FastAPI + Agent Framework)         │
│                                                              │
│  POST /api/v1/assess   → single-region assessment            │
│  POST /api/v1/scan     → multi-region scan                   │
│  GET  /api/v1/alerts/  → recent alerts by region             │
│  GET  /healthz         → liveness probe                      │
│  GET  /readyz          → readiness probe                     │
│                                                              │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌───────────┐ │
│  │ Severity   │ │ @tool      │ │ AI Search  │ │ Cosmos    │ │
│  │ Engine     │ │ Functions  │ │ Context    │ │ History   │ │
│  │ (4-level)  │ │ (3 tools)  │ │ Provider   │ │ Provider  │ │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘ └─────┬─────┘ │
│        │              │              │              │        │
└────────┼──────────────┼──────────────┼──────────────┼────────┘
         │              │              │              │
   ┌─────▼─────┐  ┌─────▼─────┐ ┌─────▼──────┐ ┌────▼────────┐
   │ Cosmos DB │  │ AI Foundry│ │ AI Search  │ │ Cosmos DB   │
   │ (weather, │  │ V2 (LLM)  │ │ (rice-     │ │ (convo-     │
   │  alerts)  │  │           │ │  knowledge)│ │  history)   │
   └───────────┘  └───────────┘ └────────────┘ └─────────────┘
```

### Key Components

| File | Purpose |
|---|---|
| `climate_agent/app.py` | FastAPI application with lifespan, endpoints, telemetry |
| `climate_agent/agent.py` | Microsoft Agent Framework agent with FoundryChatClient |
| `climate_agent/tools.py` | Three `@tool` functions: `query_weather_data`, `create_alert`, `send_simulated_sms` |
| `climate_agent/services/severity_engine.py` | Deterministic 4-level severity classifier (LOW / MODERATE / HIGH / CRITICAL) |
| `climate_agent/services/cosmos_service.py` | Cosmos DB data access layer (weather, alerts, registry, farmer profiles) |
| `climate_agent/config.py` | Pydantic-settings configuration from env vars |
| `climate_agent/telemetry.py` | OpenTelemetry + Azure Monitor setup |

### Conversation History

The agent uses `CosmosHistoryProvider` (from `agent-framework-azure-cosmos`) as a context provider to persist conversation history to Cosmos DB. Each `/assess` request creates an `AgentSession` with a `session_id` (caller-provided or auto-generated UUID). The provider stores input/output messages in a dedicated `conversation-history` container (auto-created with `/session_id` partition key). The dashboard can query this container by `session_id` to retrieve conversation history.
| `climate_agent/prompts/system_prompt.py` | Vietnamese agricultural advisory system prompt |
| `climate_agent/models.py` | Request/response models (re-exports shared models from `avis_shared`) |

### Severity Engine Thresholds

| Hazard | LOW (1) | MODERATE (2) | HIGH (3) | CRITICAL (4) |
|---|---|---|---|---|
| Heat | ≥35°C | ≥35.5°C | ≥37°C | ≥39°C |
| Cold | ≤15°C | ≤13.5°C | ≤12°C | ≤10°C |
| Drought | ≥10 dry days | ≥14 dry days | ≥18 dry days | ≥21 dry days |
| Flood | ≥70mm/14d | ≥100mm/14d | ≥150mm/14d | ≥200mm/14d |
| Pest | 85%+28°C | 88%+29°C | 92%+30°C | 95%+32°C |

## Prerequisites

- Python 3.11+
- Azure subscription with deployed AVIS infrastructure (Stages 1–3)
- Azure AI Foundry V2 model deployment (`gpt-4.1`)
- Azure Cosmos DB with `avis-db` database and containers
- Azure AI Search with `rice-knowledge` index populated

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `FOUNDRY_PROJECT_ENDPOINT` | Yes | — | Azure AI Foundry V2 project endpoint |
| `FOUNDRY_MODEL` | No | `gpt-4.1` | Model deployment name |
| `COSMOS_ENDPOINT` | Yes | — | Cosmos DB account endpoint |
| `COSMOS_DATABASE` | No | `avis-db` | Cosmos DB database name |
| `COSMOS_HISTORY_CONTAINER` | No | `conversation-history` | Cosmos DB container for conversation history |
| `AZURE_SEARCH_ENDPOINT` | Yes | — | Azure AI Search service endpoint |
| `AZURE_SEARCH_INDEX_NAME` | No | `rice-knowledge` | Search index name |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | No | — | App Insights connection string for telemetry |
| `SERVICE_NAME` | No | `avis-climate-agent` | OTel service name |
| `SERVICE_VERSION` | No | `0.1.0` | OTel service version |

## Local Development

### 1. Install dependencies

```bash
cd src/climate
pip install -e "../shared"
pip install -e ".[dev]"
```

### 2. Set environment variables

A `.env` file is provided for local development. Load all variables before starting the server.

```bash
# Azure login for DefaultAzureCredential (local dev)
az login
```

**PowerShell:**
```powershell
Get-Content .env | Where-Object { $_ -match '^\w' } | ForEach-Object {
    $k, $v = $_ -split '=', 2
    [System.Environment]::SetEnvironmentVariable($k, $v, 'Process')
}
```

**Bash / WSL:**
```bash
set -a
source .env
set +a
```

### 3. Run the server

```bash
cd src/climate
uvicorn climate_agent.app:app --host 0.0.0.0 --port 8000 --reload
```

The API is available at `http://localhost:8000`.

## Testing

### Run all tests

```bash
cd src/climate
pytest tests/ -v
```

### Run by category

```bash
# Unit tests only
pytest tests/test_severity_engine.py tests/test_models.py tests/test_tools.py -v

# Integration tests only (mocked, no Azure needed)
pytest tests/integration/ -v

# With coverage
pytest tests/ -v --cov=climate_agent --cov-report=term-missing
```

### Test summary (44 tests)

| Test file | Count | What it covers |
|---|---|---|
| `test_severity_engine.py` | 14 | All hazard thresholds, edge cases, mixed hazards |
| `test_models.py` | 9 | Pydantic model validation, serialisation, defaults |
| `test_tools.py` | 5 | Tool functions with mocked Cosmos DB |
| `test_history_provider.py` | 7 | Session ID in request/response models, CosmosHistoryProvider wiring |
| `integration/test_integration_api.py` | 9 | All API endpoints via FastAPI TestClient |

## API Reference

### `POST /api/v1/assess`

Single-region risk assessment. The agent queries weather data, runs severity classification, searches RAG for remediation advice, creates alerts, and optionally sends simulated SMS.

**Request:**
```json
{
  "regionId": "mekong-delta-01",
  "farmerId": "farmer-001",
  "sessionId": "optional-session-id"
}
```

> `sessionId` is optional. If omitted, a UUID is auto-generated. Pass it to continue a conversation.

**Response:**
```json
{
  "correlationId": "uuid",
  "sessionId": "session-uuid",
  "alertId": "alert-...",
  "regionId": "mekong-delta-01",
  "farmerId": "farmer-001",
  "severity": 3,
  "severityLabel": "High",
  "hazardType": "flood",
  "title": "Flood risk detected",
  "description": "...",
  "remediation": "...",
  "sourceReferences": [],
  "humanReviewRequired": false,
  "metadata": {
    "confidenceScore": 0.85,
    "llmTokensUsed": 1200,
    "processingTimeMs": 2340
  },
  "timestamp": "2026-06-14T10:00:00Z"
}
```

### `POST /api/v1/scan`

Multi-region scan. Assesses all regions (or specified list) and returns aggregated results.

**Request:**
```json
{
  "regionIds": ["mekong-delta-01", "central-highlands-01"]
}
```

**Response:**
```json
{
  "assessments": [
    {
      "regionId": "mekong-delta-01",
      "assessment": "...",
      "metadata": { ... }
    }
  ],
  "totalRegions": 2,
  "completedRegions": 2,
  "scanDurationMs": 5200
}
```

### `GET /api/v1/alerts/{regionId}`

Retrieve recent alert records for a region.

**Response:**
```json
[
  {
    "id": "alert-...",
    "regionId": "mekong-delta-01",
    "severity": 3,
    "hazardType": "heat",
    "message": "...",
    "createdAt": "2026-06-14T10:00:00Z",
    "opsReviewFlag": true
  }
]
```

### `GET /healthz`

Liveness probe. Returns `200 OK` with `{"status": "alive"}`.

### `GET /readyz`

Readiness probe. Checks Cosmos DB connectivity. Returns `200` if healthy, `503` if Cosmos is unreachable.

## Deployment

The climate agent is deployed as an Azure Container App (`zd-ca-climate-dev-sea`).

### CI/CD

Push changes to `src/climate/` on `master` to trigger the `deploy-apps.yml` workflow, which:
1. Builds the Docker image via ACR Tasks
2. Pushes to Azure Container Registry
3. Updates the Container App with the new image

Manual deployment for a specific service:
```
gh workflow run "Deploy Apps" -f app=climate
```

### Infrastructure

Environment variables, RBAC, and health probes are configured in the Bicep infrastructure:

- **Env vars**: `infra/modules/stamp/compute/compute.bicep` (climate CA block)
- **RBAC**: Cosmos DB Data Contributor, AI Search Index Data Reader, Cognitive Services User (AI Foundry), Key Vault Secrets User, App Insights Metrics Publisher
- **Probes**: Liveness (`/healthz`), Readiness (`/readyz`) on port 8000

### Docker

Build locally (from repo root):
```bash
docker build -f src/climate/Dockerfile -t avis/climate:dev .
docker run -p 8000:8000 --env-file .env avis/climate:dev
```
