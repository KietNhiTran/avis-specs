# AVIS Orchestrator Agent

AVIS Orchestrator Agent (`zd-ca-orchestrator-dev-sea`) — central intent classifier and router for smallholder farmer conversations in Southeast Asia. Built on the **Microsoft Agent Framework** with Azure AI Foundry V2 as the LLM provider.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ Orchestrator Agent (FastAPI + Agent Framework)               │
│                                                              │
│  POST /api/v1/conversation        → farmer conversation      │
│  GET  /api/v1/conversation/{id}   → conversation history     │
│  GET  /api/v1/agents              → registered agents        │
│  GET  /healthz                    → liveness probe           │
│  GET  /readyz                     → readiness probe          │
│  POST /a2a                        → A2A JSON-RPC endpoint    │
│  GET  /a2a/.well-known/agent.json → A2A agent card discovery │
│                                                              │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌───────────┐ │
│  │ Intent     │ │ A2A Tools  │ │ AI Search  │ │ Cosmos    │ │
│  │ Classifier │ │ (2 remote) │ │ Context    │ │ History   │ │
│  │ (LLM tool │ │ + 1 local  │ │ Provider   │ │ Provider  │ │
│  │  selection)│ │            │ │ (RAG)      │ │           │ │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘ └─────┬─────┘ │
│        │              │              │              │        │
└────────┼──────────────┼──────────────┼──────────────┼────────┘
         │              │              │              │
         │     ┌────────┴────────┐     │              │
         │     │    A2A Protocol │     │              │
         │     ▼                 ▼     │              │
   ┌───────────────┐  ┌──────────────┐ │              │
   │ Climate Risk  │  │ Market       │ │              │
   │ Alert Agent   │  │ Intelligence │ │              │
   │ (port 8000)   │  │ Agent (8001) │ │              │
   └───────────────┘  └──────────────┘ │              │
                                       │              │
                                 ┌─────▼──────┐ ┌────▼────────┐
                                 │ AI Search  │ │ Cosmos DB   │
                                 │ (avis-rag- │ │ (convo-     │
                                 │  knowledge)│ │  history,   │
                                 └────────────┘ │  agent-     │
                                                │  registry)  │
                                                └─────────────┘
```

### How Intent Classification Works

The orchestrator uses **LLM tool selection as intent classification** — the Agent Framework's native `@tool` mechanism replaces a separate NLU/classifier layer:

1. Farmer sends a message via `POST /api/v1/conversation`
2. The LLM sees three tool definitions and selects the best match:
   - `assess_climate_risk` → routes to **Climate Agent** via A2A
   - `match_market_buyer` → routes to **Market Agent** via A2A
   - `query_agricultural_knowledge` → answered locally with **AI Search RAG**
3. For simple greetings or general chat, the LLM responds directly (no tool call)
4. Multi-turn conversations propagate `session_id` to specialist agents via A2A `context_id`

This pattern was validated with a 96.7% accuracy POC (58/60 utterances classified correctly across Vietnamese, English, and mixed-domain queries).

### Key Components

| File | Purpose |
|---|---|
| `orchestrator_agent/app.py` | FastAPI application with lifespan, A2A mount, REST endpoints |
| `orchestrator_agent/agent.py` | Agent Framework agent — wires A2A tools, RAG, history provider |
| `orchestrator_agent/tools.py` | Local `@tool`: `query_agricultural_knowledge` (agronomic fallback) |
| `orchestrator_agent/config.py` | Pydantic-settings configuration from env vars |
| `orchestrator_agent/models.py` | Request/response Pydantic models (camelCase aliases) |
| `orchestrator_agent/telemetry.py` | OpenTelemetry + Azure Monitor setup |
| `orchestrator_agent/prompts/system_prompt.py` | System prompt defining the 3-tool routing schema |

### A2A Multi-Turn Session Propagation

The orchestrator sets **both** `session_id` and `service_session_id` on `AgentSession`:

```python
session = AgentSession(session_id=sid, service_session_id=sid)
```

This ensures `A2AAgent.run()` sends `service_session_id` as the A2A `context_id`, which the specialist agent receives and uses to resume the same conversation history.

## Prerequisites

- Python 3.11+
- Azure subscription with deployed AVIS infrastructure (Stages 1–3)
- Azure AI Foundry V2 model deployment (`gpt-4.1`)
- Azure Cosmos DB with `avis-db` database and containers (`conversation-history`, `agent-registry`)
- Azure AI Search with `avis-rag-knowledge` index populated
- Climate and Market agents running (for A2A routing)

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
| `SERVICE_NAME` | No | `avis-orchestrator` | OTel service name (→ App Insights `cloud_RoleName`) |
| `SERVICE_VERSION` | No | `0.1.0` | OTel service version |
| `AGENT_ID` | No | `agent-orchestrator` | Agent registry ID |
| `AGENT_NAME` | No | `AVIS Orchestrator Agent` | Agent display name |
| `AGENT_ENDPOINT` | No | — | Self-registration endpoint (auto-detected on Container Apps) |
| `CLIMATE_AGENT_URL` | No | `http://zd-ca-climate-dev-sea:8000/a2a` | Climate agent A2A endpoint |
| `MARKET_AGENT_URL` | No | `http://zd-ca-market-dev-sea:8000/a2a` | Market agent A2A endpoint |

## Local Development

### 1. Install dependencies

```bash
cd src/orchestrator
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

### 3. Start specialist agents first

The orchestrator routes to climate and market agents via A2A. Start them in separate terminals:

```bash
# Terminal 1 — Climate Agent (port 8000)
cd src/climate
uvicorn climate_agent.app:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Market Agent (port 8001)
cd src/market
uvicorn market_agent.app:app --host 0.0.0.0 --port 8001 --reload
```

### 4. Run the orchestrator

```bash
cd src/orchestrator
uvicorn orchestrator_agent.app:app --host 0.0.0.0 --port 8002 --reload
```

> Port 8002 to avoid conflict with climate (8000) and market (8001) agents.

The API is available at `http://localhost:8002`.

### 5. Test the endpoints

**Send a farmer message (climate intent):**
```powershell
Invoke-RestMethod -Uri http://localhost:8002/api/v1/conversation -Method Post -ContentType "application/json" -Body '{"farmerId": "farmer-001-minh", "message": "Thời tiết tuần này có ảnh hưởng gì đến lúa của tôi không?"}'
```

**Send a farmer message (market intent):**
```powershell
Invoke-RestMethod -Uri http://localhost:8002/api/v1/conversation -Method Post -ContentType "application/json" -Body '{"farmerId": "farmer-001-minh", "message": "Tôi muốn bán 2 tấn gạo ST25, giá bao nhiêu?"}'
```

**Send a farmer message (agronomic intent — handled locally via RAG):**
```powershell
Invoke-RestMethod -Uri http://localhost:8002/api/v1/conversation -Method Post -ContentType "application/json" -Body '{"farmerId": "farmer-001-minh", "message": "Làm thế nào để phòng trừ sâu đục thân trên lúa?"}'
```

**Continue a conversation (multi-turn with sessionId):**
```powershell
Invoke-RestMethod -Uri http://localhost:8002/api/v1/conversation -Method Post -ContentType "application/json" -Body '{"farmerId": "farmer-001-minh", "sessionId": "<sessionId-from-previous-response>", "message": "Vậy tôi nên làm gì để bảo vệ lúa?"}'
```

**Retrieve conversation history:**
```powershell
Invoke-RestMethod -Uri http://localhost:8002/api/v1/conversation/<sessionId>
```

**List registered agents:**
```powershell
Invoke-RestMethod -Uri http://localhost:8002/api/v1/agents
```

**Health checks:**
```powershell
Invoke-RestMethod -Uri http://localhost:8002/healthz
Invoke-RestMethod -Uri http://localhost:8002/readyz
```

## Testing

### Run all tests

```bash
cd src/orchestrator
pytest tests/ -v
```

### Run by category

```bash
# Config and models only (fast, no mocking)
pytest tests/test_config.py tests/test_models.py -v

# API endpoint tests (mocked agent + Cosmos)
pytest tests/test_app.py -v

# Prompt and tool tests
pytest tests/test_prompt_and_tools.py -v

# With coverage
pytest tests/ -v --cov=orchestrator_agent --cov-report=term-missing
```

### Test summary (22 tests)

| Test file | Count | What it covers |
|---|---|---|
| `test_config.py` | 3 | Settings defaults, env var override, specialist agent URLs |
| `test_models.py` | 7 | Request/response Pydantic model validation and serialisation |
| `test_app.py` | 8 | Health probes, conversation endpoint (success, session, failure, both-IDs), agents listing |
| `test_prompt_and_tools.py` | 4 | System prompt content validation, agronomic tool function |

### Manual Integration Testing

To test the full orchestration loop with live Azure services:

1. Start all three services (climate :8000, market :8001, orchestrator :8002)
2. Send messages through the orchestrator and verify:
   - Climate queries → forwarded to climate agent, response synthesised
   - Market queries → forwarded to market agent, response synthesised
   - Agronomic queries → answered locally with RAG context
   - Greetings → direct response, no tool call
   - Multi-turn: pass `sessionId` from response back in next request
   - Vietnamese + English both route correctly

Example test script:
```python
import httpx

base = "http://localhost:8002/api/v1/conversation"

# Turn 1: climate intent
r1 = httpx.post(base, json={"farmerId": "farmer-001-minh", "message": "Thời tiết hôm nay thế nào?"})
sid = r1.json()["sessionId"]
print(f"Climate: {r1.json()['message'][:100]}...")

# Turn 2: follow-up in same session
r2 = httpx.post(base, json={"farmerId": "farmer-001-minh", "sessionId": sid, "message": "Tôi nên làm gì?"})
print(f"Follow-up: {r2.json()['message'][:100]}...")

# Turn 3: market intent (new session)
r3 = httpx.post(base, json={"farmerId": "farmer-001-minh", "message": "I want to sell 2 tons of ST25 rice"})
print(f"Market: {r3.json()['message'][:100]}...")

# Turn 4: agronomic intent
r4 = httpx.post(base, json={"farmerId": "farmer-001-minh", "message": "How to control stem borers in rice?"})
print(f"Agronomic: {r4.json()['message'][:100]}...")
```

## API Reference

### `POST /api/v1/conversation`

Main farmer conversation entry point. The orchestrator classifies intent and routes to the appropriate specialist agent.

**Request:**
```json
{
  "farmerId": "farmer-001-minh",
  "message": "Thời tiết tuần này có ảnh hưởng gì đến lúa của tôi không?",
  "sessionId": "optional-session-id-for-multi-turn"
}
```

> `sessionId` is optional. If omitted, a UUID is auto-generated. Pass it to continue a multi-turn conversation.

**Response:**
```json
{
  "correlationId": "uuid",
  "sessionId": "session-uuid",
  "farmerId": "farmer-001-minh",
  "message": "Agent's synthesised response to the farmer",
  "metadata": {
    "processingTimeMs": 2340
  },
  "timestamp": "2026-04-27T10:00:00Z"
}
```

### `GET /api/v1/conversation/{sessionId}`

Retrieve conversation history for a session from Cosmos DB.

**Response:**
```json
{
  "sessionId": "session-uuid",
  "messages": [
    { "role": "user", "content": "...", "_ts": 1234567890 },
    { "role": "assistant", "content": "...", "_ts": 1234567891 }
  ]
}
```

### `GET /api/v1/agents`

List active agents from the Cosmos DB agent-registry.

**Response:**
```json
{
  "agents": [
    {
      "id": "agent-orchestrator",
      "name": "AVIS Orchestrator Agent",
      "status": "active",
      "protocol": "a2a"
    }
  ]
}
```

### `GET /healthz`

Liveness probe — always returns `200`.

### `GET /readyz`

Readiness probe — checks agent initialisation and Cosmos DB connectivity.
