# Market Intelligence Agent

AVIS Market Intelligence Agent (`zd-ca-market-dev-sea`) — buyer-seller matching with privacy-by-design consent flow for smallholder farmers in Southeast Asia. Built on the **Microsoft Agent Framework** with Azure AI Foundry V2 as the LLM provider.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ Market Intelligence Agent (FastAPI + Agent Framework)        │
│                                                              │
│  POST /api/v1/match              → matching session          │
│  POST /api/v1/match/{id}/consent → consent grant/deny        │
│  GET  /api/v1/match/activity     → dashboard activity        │
│  GET  /healthz                   → liveness probe            │
│  GET  /readyz                    → readiness probe           │
│                                                              │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌───────────┐ │
│  │ Scoring    │ │ @tool      │ │ AI Search  │ │ Cosmos    │ │
│  │ Engine     │ │ Functions  │ │ Context    │ │ History   │ │
│  │ (5-crit)   │ │ (5 tools)  │ │ Provider   │ │ Provider  │ │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘ └─────┬─────┘ │
│        │              │              │              │        │
│  ┌─────┴──────┐       │              │              │        │
│  │ Consent    │       │              │              │        │
│  │ Machine    │       │              │              │        │
│  └─────┬──────┘       │              │              │        │
│        │              │              │              │        │
│  ┌─────┴──────┐       │              │              │        │
│  │ Privacy    │       │              │              │        │
│  │ Gate       │       │              │              │        │
│  └────────────┘       │              │              │        │
└───────────────────────┼──────────────┼──────────────┼────────┘
                        │              │              │
                  ┌─────▼─────┐ ┌─────▼──────┐ ┌────▼────────┐
                  │ AI Foundry│ │ AI Search  │ │ Cosmos DB   │
                  │ V2 (LLM)  │ │ (avis-rag- │ │ (buyers,    │
                  │           │ │  knowledge)│ │  matching,  │
                  └───────────┘ └────────────┘ │  prices,    │
                                               │  history)   │
                                               └─────────────┘
```

### Key Components

| File | Purpose |
|---|---|
| `market_agent/app.py` | FastAPI application with lifespan, endpoints, agent registration |
| `market_agent/agent.py` | Microsoft Agent Framework agent with FoundryChatClient |
| `market_agent/tools.py` | Five `@tool` functions: `query_buyer_profiles`, `query_market_prices`, `compute_match_scores`, `request_buyer_consent`, `skip_current_buyer` |
| `market_agent/services/scoring_engine.py` | Weighted 5-criteria matching algorithm (price, speed, distance, relationship, cost) |
| `market_agent/services/consent_machine.py` | 7-state consent FSM with bi-directional consent (farmer + buyer) and audit trail |
| `market_agent/services/privacy_gate.py` | PII stripping for buyer profiles |
| `market_agent/services/cosmos_service.py` | Cosmos DB data access layer (buyers, matching, prices, registry) |
| `market_agent/config.py` | Pydantic-settings configuration from env vars |
| `market_agent/telemetry.py` | OpenTelemetry + Azure Monitor setup |
| `market_agent/prompts/system_prompt.py` | Crop-agnostic advisory system prompt |
| `market_agent/models.py` | Request/response models (re-exports shared models from `avis_shared`) |

### Consent State Machine

Consent is **bi-directional** — both the farmer and the buyer must agree before details are exchanged:

- **Farmer consent**: Farmer agrees to share their basic info (name, quantity, variety) with the buyer. Recorded as `farmerConsentStatus` on the matching record.
- **Buyer consent**: Buyer agrees to share their contact details (name, phone, email, location) with the farmer. Tracked by the state machine below.

```
                        farmer consents
                             ↓
criteria-gathering → matching → consent-requested → consent-granted → disclosed
                         ↑           ↓
                         │     consent-denied
                         │           ↓
                         └─────── matching (next buyer)
                         ↑
                         │        expired (24h timeout)
                         │           ↓
                         └─────── matching (next buyer)
```

States where buyer PII is **stripped**: `criteria-gathering`, `matching`, `consent-requested`, `consent-denied`, `expired`

States where buyer PII is **disclosed**: `consent-granted`, `disclosed`

### Matching Algorithm

1. Farmer specifies importance for each criterion (low/medium/high → 0.2/0.5/0.9)
2. Weights are normalised to sum to 1.0
3. Each buyer is scored per-criterion (0–1 scale)
4. Composite score = weighted sum of per-criterion scores
5. Buyers ranked descending; tie-breaking: higher price score, then alphabetical

## Prerequisites

- Python 3.11+
- Azure subscription with deployed AVIS infrastructure (Stages 1–3)
- Azure AI Foundry V2 model deployment (`gpt-4.1`)
- Azure Cosmos DB with `avis-db` database and containers (`buyer-profiles`, `matching-records`, `market-prices`, `farmer-profiles`, `agent-registry`, `conversation-history`)
- Azure AI Search with `avis-rag-knowledge` index populated

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `FOUNDRY_PROJECT_ENDPOINT` | Yes | — | Azure AI Foundry V2 project endpoint |
| `FOUNDRY_MODEL` | No | `gpt-4.1` | Model deployment name |
| `COSMOS_ENDPOINT` | Yes | — | Cosmos DB account endpoint |
| `COSMOS_DATABASE` | No | `avis-db` | Cosmos DB database name |
| `COSMOS_HISTORY_CONTAINER` | No | `conversation-history` | Cosmos DB container for conversation history |
| `AZURE_SEARCH_ENDPOINT` | Yes | — | Azure AI Search service endpoint |
| `AZURE_SEARCH_INDEX_NAME` | No | `avis-rag-knowledge` | Search index name |
| `AZURE_SEARCH_AZURE_OPENAI_RESOURCE_URL` | Yes | — | AI Services endpoint for embeddings |
| `AZURE_SEARCH_EMBEDDING_MODEL` | No | `text-embedding-3-large` | Embedding model name |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | No | — | App Insights connection string for telemetry |
| `SERVICE_NAME` | No | `avis-market-agent` | OTel service name (→ App Insights `cloud_RoleName`) |
| `SERVICE_VERSION` | No | `0.1.0` | OTel service version |
| `AGENT_ID` | No | `agent-market-intelligence` | Agent registry ID |
| `AGENT_NAME` | No | `Market Intelligence Agent` | Agent display name |

## Local Development

### 1. Install dependencies

```bash
cd src/market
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
cd src/market
uvicorn market_agent.app:app --host 0.0.0.0 --port 8001 --reload
```

> Port 8001 to avoid conflict with the climate agent on port 8000.

The API is available at `http://localhost:8001`.

### 4. Test the endpoints

**Start a matching session:**
```powershell
Invoke-RestMethod -Uri http://localhost:8001/api/v1/match -Method Post -ContentType "application/json" -Body '{"farmerId": "farmer-001-minh", "regionId": "VN-CT-codo", "message": "I want to sell my rice"}'
```

**Process consent:**
```powershell
Invoke-RestMethod -Uri http://localhost:8001/api/v1/match/match-test-001/consent -Method Post -ContentType "application/json" -Body '{"action": "grant"}'
```

**Check activity:**
```powershell
Invoke-RestMethod -Uri http://localhost:8001/api/v1/match/activity
```

**Health check:**
```powershell
Invoke-RestMethod -Uri http://localhost:8001/healthz
Invoke-RestMethod -Uri http://localhost:8001/readyz
```

## Testing

### Run all tests

```bash
cd src/market
pytest tests/ -v
```

### Run by category

```bash
# Unit tests only — scoring engine
pytest tests/test_scoring_engine.py -v

# Unit tests only — consent state machine
pytest tests/test_consent_machine.py -v

# Unit tests only — privacy gate
pytest tests/test_privacy_gate.py -v

# With coverage
pytest tests/ -v --cov=market_agent --cov-report=term-missing
```

### Test summary (42 tests)

| Test file | Count | What it covers |
|---|---|---|
| `test_scoring_engine.py` | 11 | Weight normalisation, score ranges, ranking order, single-criterion extremes, edge cases |
| `test_consent_machine.py` | 21 | All valid/invalid transitions, audit trail, timestamps, expiry, advance-to-next-buyer |
| `test_privacy_gate.py` | 10 | PII stripping in 5 non-disclosure states, PII included when granted/disclosed, immutability |

## API Reference

### `POST /api/v1/match`

Start or continue a buyer-seller matching session. The agent walks through the 5-criteria questionnaire, scores buyers, and manages the consent flow.

**Request:**
```json
{
  "farmerId": "farmer-001-minh",
  "regionId": "VN-CT-codo",
  "message": "I want to sell my rice",
  "sessionId": "optional-session-id"
}
```

> `sessionId` is optional. If omitted, a UUID is auto-generated. Pass it to continue a conversation.

**Response:**
```json
{
  "correlationId": "uuid",
  "sessionId": "session-uuid",
  "matchId": "match-...",
  "farmerId": "farmer-001-minh",
  "regionId": "VN-CT-codo",
  "consentStatus": "criteria-gathering",
  "message": "What crop are you selling? ...",
  "rankedBuyers": [],
  "metadata": {
    "confidenceScore": 0.85,
    "llmTokensUsed": 1200,
    "processingTimeMs": 2340
  },
  "timestamp": "2026-04-27T10:00:00Z"
}
```

### `POST /api/v1/match/{matchId}/consent`

Process a consent action (grant or deny) for a specific matching record.

**Request:**
```json
{
  "action": "grant"
}
```

**Response:**
```json
{
  "matchId": "match-...",
  "consentStatus": "disclosed",
  "buyerId": "buyer-001-thanhlong-mill",
  "buyerDetails": {
    "name": "Nhà máy xay xát Thành Long",
    "contactPhone": "0281234567",
    "buyerType": "mill"
  }
}
```

### `GET /api/v1/match/activity`

Matching activity summary for the dashboard.

**Response:**
```json
{
  "activeMatches": 5,
  "completedMatches": 12,
  "pendingConsent": 3
}
```

### `GET /healthz`

Liveness probe. Returns `200 OK` with `{"status": "alive"}`.

### `GET /readyz`

Readiness probe. Checks Cosmos DB connectivity. Returns `200` if healthy, `503` if Cosmos is unreachable.

## Deployment

The market agent is deployed as an Azure Container App (`zd-ca-market-dev-sea`).

### CI/CD

Push changes to `src/market/` on `master` to trigger the `deploy-apps.yml` workflow, which:
1. Builds the Docker image via ACR Tasks
2. Pushes to Azure Container Registry
3. Updates the Container App with the new image

Manual deployment for a specific service:
```
gh workflow run "Deploy Apps" -f app=market
```

### Infrastructure

Environment variables, RBAC, and health probes are configured in the Bicep infrastructure:

- **Env vars**: `infra/modules/stamp/compute/compute.bicep` (market CA block)
- **RBAC**: Cosmos DB Data Contributor, AI Search Index Data Reader, Cognitive Services User (AI Foundry), Key Vault Secrets User, App Insights Metrics Publisher
- **Probes**: Liveness (`/healthz`), Readiness (`/readyz`) on port 8000

### Docker

Build locally (from repo root):
```bash
docker build -f src/market/Dockerfile -t avis/market:dev .
docker run -p 8001:8000 --env-file src/market/.env avis/market:dev
```

## Project Structure

```
src/market/
├── pyproject.toml
├── Dockerfile
├── .env                          # Local dev env vars (not committed)
├── market_agent/
│   ├── __init__.py
│   ├── app.py                    # FastAPI entry point + lifespan
│   ├── agent.py                  # Agent Framework agent definition
│   ├── config.py                 # pydantic-settings, @lru_cache
│   ├── models.py                 # Request/response models
│   ├── tools.py                  # @tool functions (LLM-callable)
│   ├── telemetry.py              # OTel + Azure Monitor
│   ├── prompts/
│   │   └── system_prompt.py      # LLM system prompt
│   └── services/
│       ├── cosmos_service.py     # Cosmos DB data access
│       ├── scoring_engine.py     # Weighted matching algorithm
│       ├── consent_machine.py    # Consent state machine
│       └── privacy_gate.py       # PII stripping logic
└── tests/
    ├── conftest.py
    ├── test_scoring_engine.py
    ├── test_consent_machine.py
    └── test_privacy_gate.py
```
