# Quickstart: AVIS Platform Infrastructure & Agent Runtime

**Spec**: S01 — Platform Infrastructure & Agent Runtime  
**Branch**: `001-platform-infra-runtime`  
**Date**: 2026-03-13

This guide walks an agent developer through the complete journey of:
1. Setting up local development prerequisites
2. Deploying the AVIS platform to Azure
3. Building and registering a new agent
4. Sending and receiving messages through the platform
5. Reading and writing runtime configuration

---

## Prerequisites

### Required Tools

| Tool | Version | Install |
|---|---|---|
| Azure CLI | ≥ 2.57 | https://learn.microsoft.com/en-us/cli/azure/install-azure-cli |
| Bicep CLI | ≥ 0.26 | `az bicep install` |
| Docker | ≥ 24 | https://docs.docker.com/get-docker/ |
| Python | 3.12 | https://www.python.org/downloads/ |
| jq | any | `apt install jq` / `brew install jq` |

### Required Access

- **Azure subscription** with Contributor role (or Owner for RBAC assignments).
- **Azure Container Registry (ACR)** — provisioned as part of platform deployment.
- The AVIS platform infrastructure repository cloned locally:
  ```bash
  git clone https://github.com/avis-asia/avis-platform.git
  cd avis-platform
  ```

---

## Step 1: Authenticate to Azure

```bash
az login
az account set --subscription "<your-subscription-id>"

# Verify you're in the right subscription
az account show --query "{name:name, id:id}" -o table
```

---

## Step 2: Deploy the Platform Infrastructure

The AVIS platform is deployed entirely from the Bicep templates in `infra/bicep/`.

### 2a. Configure Parameters

Copy the dev parameter template and fill in your values:

```bash
cp infra/bicep/parameters/dev.bicepparam infra/bicep/parameters/local.bicepparam
```

Edit `local.bicepparam`:

```bicep
using './main.bicep'

param environmentName = 'dev'
param location        = 'eastasia'           // or 'southeastasia'
param platformAdminObjectId = '<your-entra-id-object-id>'
```

### 2b. Create Resource Group

```bash
RESOURCE_GROUP="avis-platform-dev"
LOCATION="eastasia"

az group create \
  --name "$RESOURCE_GROUP" \
  --location "$LOCATION"
```

### 2c. Deploy All Platform Resources

```bash
az deployment group create \
  --resource-group "$RESOURCE_GROUP" \
  --template-file infra/bicep/main.bicep \
  --parameters infra/bicep/parameters/local.bicepparam \
  --name "avis-platform-deploy-$(date +%Y%m%d%H%M%S)"
```

This deployment provisions:
- Azure Container Apps Environment
- Azure Service Bus (Standard tier, with default topics)
- Azure Cosmos DB (agent-registry, agent-cards, data-contracts, config-audit-log containers)
- Azure App Configuration (Standard)
- Azure Blob Storage (normalized-datasets container)
- Azure Key Vault
- Azure Log Analytics Workspace + Application Insights
- Managed Identities for platform services

Deployment takes approximately **8–12 minutes**.

### 2d. Verify Deployment

```bash
bash infra/scripts/deploy.sh --verify --resource-group "$RESOURCE_GROUP"
```

Expected output:
```
✓ Container Apps Environment:  avis-platform-dev-env
✓ Service Bus Namespace:        avis-platform-dev-sb
✓ Cosmos DB Account:            avis-platform-dev-cosmos
✓ App Configuration:            avis-platform-dev-config
✓ Storage Account:              avissdev<random>
✓ Application Insights:         avis-platform-dev-ai
✓ Key Vault:                    avis-platform-dev-kv
Platform deployment: OK
```

---

## Step 3: Install the AVIS Platform SDK

The `avis-platform` Python SDK provides pre-built helpers for messaging, configuration, and
telemetry that every agent should use.

```bash
pip install avis-platform
```

Or, when developing from source:
```bash
cd platform/sdk
pip install -e ".[dev]"
```

---

## Step 4: Build a New Agent

### 4a. Create Agent Directory

```bash
mkdir agents/my-weather-agent
cd agents/my-weather-agent
```

### 4b. Write the Agent Card (`agent-card.json`)

Every agent must publish an A2A Agent Card at `GET /.well-known/agent-card.json` on its Container Apps URL. See `contracts/agent-card.schema.json` for the
full JSON Schema (A2A spec v1.0.0 + AVIS extensions); here is a minimal example:

```json
{
  "id": "my-weather-agent@1.0.0",
  "agentId": "my-weather-agent",
  "version": "1.0.0",
  "name": "My Weather Agent",
  "description": "Subscribes to raw weather data and publishes normalized weather summaries.",
  "supportedInterfaces": [
    {
      "url": "https://my-weather-agent.internal.avis.example.com",
      "protocolBinding": "JSONRPC",
      "protocolVersion": "1.0"
    }
  ],
  "capabilities": {
    "streaming": false,
    "pushNotifications": false,
    "extendedAgentCard": false
  },
  "securitySchemes": {
    "BearerAuth": {
      "type": "http",
      "scheme": "bearer",
      "bearerFormat": "JWT",
      "description": "Azure Entra ID bearer token with the AVIS Agent Consumer role."
    }
  },
  "securityRequirements": [{"BearerAuth": []}],
  "defaultInputModes": ["application/json"],
  "defaultOutputModes": ["application/json"],
  "skills": [
    {
      "id": "weather-normalization",
      "name": "Weather Normalization",
      "description": "Converts raw Fahrenheit/humidity sensor readings to normalized Celsius-based weather summaries.",
      "tags": ["weather-normalization", "data-transform"],
      "inputModes": ["application/json"],
      "outputModes": ["application/json"]
    }
  ],
  "inputSchemas": [
    {
      "schemaId": "raw-weather-data",
      "schemaVersion": "1.0.0"
    }
  ],
  "outputSchemas": [
    {
      "schemaId": "normalized-weather",
      "schemaVersion": "1.0.0"
    }
  ],
  "supportedTopics": [
    {
      "topicName": "raw-weather-data",
      "role": "subscriber",
      "subscriptionName": "my-weather-agent-sub"
    },
    {
      "topicName": "normalized-weather",
      "role": "publisher"
    }
  ],
  "publishedAt": "2026-03-13T00:00:00Z"
}
```

### 4c. Write the Agent (`main.py`)

```python
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from avis_platform.messaging import MessageBus
from avis_platform.config import ConfigClient
from avis_platform.telemetry import Tracer
from avis_platform.auth import get_credential

AGENT_ID = "my-weather-agent"

class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"healthy"}')
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass  # suppress access log noise

async def main():
    # Start health endpoint on port 8080 (required for Container Apps liveness probe)
    health_server = HTTPServer(("0.0.0.0", 8080), _HealthHandler)
    threading.Thread(target=health_server.serve_forever, daemon=True).start()

    credential = get_credential()                  # Managed Identity via DefaultAzureCredential
    bus = MessageBus(agent_id=AGENT_ID, credential=credential)
    config = ConfigClient(agent_id=AGENT_ID, credential=credential)
    tracer = Tracer(agent_id=AGENT_ID)

    # Read configuration (runtime-refreshed, no restart needed)
    threshold = await config.get("weather/normalization-threshold", scope="system", default=20.0)

    async def handle_message(message):
        with tracer.span("normalize-weather", correlation_id=message.correlation_id):
            raw = message.payload
            # ... normalize raw data ...
            normalized = {"tempC": (raw["tempF"] - 32) * 5 / 9, "humidity": raw["humidity"]}

            await bus.publish(
                topic="normalized-weather",
                schema_id="normalized-weather",
                schema_version="1.0.0",
                payload=normalized,
                correlation_id=message.correlation_id,   # propagate correlation ID
            )

    # Subscribe and process messages (at-least-once delivery, FR-007)
    await bus.subscribe(
        topic="raw-weather-data",
        subscription="my-weather-agent-sub",
        handler=handle_message,
    )

if __name__ == "__main__":
    asyncio.run(main())
```

### 4d. Write the Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py agent-card.json ./

# Health check endpoint (required for Container Apps liveness probe)
EXPOSE 8080
CMD ["python", "main.py"]
```

---

## Step 5: Register and Deploy the Agent

### 5a. Build and Push the Container Image

```bash
DEPLOY_NAME=$(az deployment group list \
  --resource-group "$RESOURCE_GROUP" \
  --query "[?starts_with(name, 'avis-platform-deploy-')].name | [0]" -o tsv)

if [ -z "$DEPLOY_NAME" ]; then
  echo "ERROR: No avis-platform deployment found in resource group '$RESOURCE_GROUP'. Run Step 2 first." >&2
  exit 1
fi

ACR_NAME=$(az deployment group show \
  --resource-group "$RESOURCE_GROUP" \
  --name "$DEPLOY_NAME" \
  --query properties.outputs.acrName.value -o tsv)

az acr build \
  --registry "$ACR_NAME" \
  --image "my-weather-agent:1.0.0" \
  .
```

### 5b. Register the Agent via the Registry API

```bash
REGISTRY_URL=$(az deployment group show \
  --resource-group "$RESOURCE_GROUP" \
  --query properties.outputs.registryUrl.value -o tsv)

bash infra/scripts/register-agent.sh \
  --registry-url "$REGISTRY_URL" \
  --agent-card agent-card.json \
  --container-image "$ACR_NAME.azurecr.io/my-weather-agent:1.0.0" \
  --cpu 0.5 \
  --memory 1.0
```

Expected output:
```
Registering agent my-weather-agent@1.0.0...
✓ Agent Card validated against schema
✓ Topic authorizations verified (raw-weather-data, normalized-weather)
✓ Container App created: my-weather-agent
✓ Managed Identity assigned
✓ RBAC roles provisioned (Sender: normalized-weather, Receiver: raw-weather-data/my-weather-agent-sub)
✓ Agent registered in Cosmos DB registry
Agent status: STARTING → (check status in ~30 seconds)
```

### 5c. Verify Agent is Active

```bash
# Poll status until ACTIVE
curl -s "$REGISTRY_URL/agents/my-weather-agent" | jq '.status'
# Expected: "ACTIVE" (within ~60 seconds)
```

---

## Step 6: Send and Receive a Test Message

### 6a. Publish a Test Message (using the echo agent)

```bash
# The platform includes a built-in echo agent for testing
bash infra/scripts/register-agent.sh \
  --agent-card agents/echo/agent-card.json \
  --container-image "$ACR_NAME.azurecr.io/echo-agent:latest"

# Send a test message to the echo-in topic
python - <<'EOF'
import asyncio
from avis_platform.messaging import MessageBus
from avis_platform.auth import get_credential

async def test():
    bus = MessageBus(agent_id="test-publisher", credential=get_credential())
    msg_id = await bus.publish(
        topic="echo-in",
        schema_id="echo-payload",
        schema_version="1.0.0",
        payload={"test": "hello-avis", "timestamp": "2026-03-13T10:00:00Z"},
    )
    print(f"Published: {msg_id}")

asyncio.run(test())
EOF
```

### 6b. Verify Echo Response

```bash
python - <<'EOF'
import asyncio
from avis_platform.messaging import MessageBus
from avis_platform.auth import get_credential

async def test():
    bus = MessageBus(agent_id="test-subscriber", credential=get_credential())

    async def handler(msg):
        print(f"Received: {msg.payload}")
        return  # acknowledge message

    await bus.subscribe(
        topic="echo-out",
        subscription="test-sub",
        handler=handler,
        max_messages=1,          # exit after one message
    )

asyncio.run(test())
EOF
```

Expected output:
```
Received: {'test': 'hello-avis', 'timestamp': '2026-03-13T10:00:00Z', 'echo': True}
```

---

## Step 7: Set and Read Runtime Configuration

### 7a. Set a Configuration Value (via Config Gateway API)

```bash
CONFIG_URL=$(az deployment group show \
  --resource-group "$RESOURCE_GROUP" \
  --query properties.outputs.configGatewayUrl.value -o tsv)

# Set a system-level default
curl -X PUT "$CONFIG_URL/config" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "weather/normalization-threshold",
    "value": "22.5",
    "scope": "system"
  }'

# Set a village-level override
curl -X PUT "$CONFIG_URL/config" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "weather/normalization-threshold",
    "value": "18.0",
    "scope": "village",
    "scopeId": "V001"
  }'
```

### 7b. Verify Config in Running Agent (no restart needed)

The agent polls App Configuration every 60 seconds (FR-011). After the TTL, the agent
automatically picks up the new value. You can also verify via the Config Gateway:

```bash
# Reads village override if available, falls back to region/system
curl -s "$CONFIG_URL/config/weather/normalization-threshold?scope=village&scopeId=V001" | jq '.'
# Expected: {"key": "weather/normalization-threshold", "value": "18.0", "scope": "village", "resolvedFrom": "village:V001"}
```

---

## Step 8: Verify Observability

### 8a. View Agent Health Status

```bash
HEALTH_URL=$(az deployment group show \
  --resource-group "$RESOURCE_GROUP" \
  --query properties.outputs.healthApiUrl.value -o tsv)

curl -s "$HEALTH_URL/health/agents" | jq '.agents[] | {id: .agentId, status: .status}'
```

### 8b. Query Logs with Correlation ID

```bash
AI_APP_ID=$(az deployment group show \
  --resource-group "$RESOURCE_GROUP" \
  --query properties.outputs.appInsightsAppId.value -o tsv)

# Replace with your correlation ID
CORRELATION_ID="00-abc123def456-7890abcd-01"

az monitor app-insights query \
  --app "$AI_APP_ID" \
  --analytics-query "
    traces
    | where operation_Id == '$CORRELATION_ID'
    | project timestamp, message, customDimensions.agentId
    | order by timestamp asc
  "
```

### 8c. Open the Health Dashboard

```bash
az monitor app-insights show \
  --resource-group "$RESOURCE_GROUP" \
  --app avis-platform-dev-ai \
  --query "appId" -o tsv
# Open in Azure Portal: Application Insights → Application Map
```

---

## Step 9: Run the Acceptance Tests

```bash
cd tests/e2e

# Install test dependencies
pip install -r requirements-test.txt

# Set test environment
export AVIS_RESOURCE_GROUP="$RESOURCE_GROUP"
export AVIS_REGISTRY_URL="$REGISTRY_URL"
export AVIS_HEALTH_URL="$HEALTH_URL"

# Run all acceptance tests
pytest -v \
  test_agent_deploy.py \
  test_messaging.py \
  test_observability.py \
  test_config.py \
  ../security/test_auth.py
```

Expected: **All 5 user stories pass** (US1–US5 acceptance scenarios).

---

## Troubleshooting

### Agent stuck in STARTING state

```bash
# Check Container App logs
az containerapp logs show \
  --name my-weather-agent \
  --resource-group "$RESOURCE_GROUP" \
  --tail 50
```

Common causes:
- Container image failed to pull: check ACR credentials and role assignments.
- Health probe failing: verify the agent exposes `GET /health` on port 8080.
- Service Bus connection failed: check Managed Identity RBAC assignments.

### Messages not delivered

```bash
# Check Service Bus dead-letter queue
az servicebus topic subscription show-message-count \
  --resource-group "$RESOURCE_GROUP" \
  --namespace-name avis-platform-dev-sb \
  --topic-name raw-weather-data \
  --subscription-name my-weather-agent-sub
```

Common causes:
- Consumer agent in ERROR state (check health API).
- `maxDeliveryCount` exceeded; messages moved to DLQ.
- Schema validation failure in agent SDK; check Application Insights for `PayloadValidationError`.

### Configuration not refreshing

The agent SDK polls every 60 seconds. If the agent hasn't refreshed after 120 seconds:
1. Check that the sentinel key `platform/sentinel` was updated in App Configuration.
2. Verify the agent's Managed Identity has `App Configuration Data Reader` RBAC role.
3. Check Application Insights for `ConfigRefreshError` events.

---

## Platform Resource Naming Convention

All platform resources follow this naming convention:
```
avis-{component}-{environment}
```

| Component | Dev | Stg | Prod |
|---|---|---|---|
| Container Apps Env | `avis-platform-dev-env` | `avis-platform-stg-env` | `avis-platform-prod-env` |
| Service Bus | `avis-platform-dev-sb` | `avis-platform-stg-sb` | `avis-platform-prod-sb` |
| Cosmos DB | `avis-platform-dev-cosmos` | `avis-platform-stg-cosmos` | `avis-platform-prod-cosmos` |
| App Configuration | `avis-platform-dev-config` | `avis-platform-stg-config` | `avis-platform-prod-config` |
| App Insights | `avis-platform-dev-ai` | `avis-platform-stg-ai` | `avis-platform-prod-ai` |

---

## Next Steps

| Goal | Guide |
|---|---|
| Deploy the real climate risk agent | See S08 spec: `specs/008-climate-risk-alerts/` |
| Set up village identity and RBAC | See S02 spec: `specs/002-village-identity-governance/` |
| Connect data ingestion pipelines | See S03 spec: `specs/003-data-ingestion-normalization/` |
| Understand agent orchestration | See S05 spec: `specs/005-agent-orchestration-hitl/` |
| API reference for all platform endpoints | See `contracts/registry-api.yaml`, `contracts/config-api.yaml`, `contracts/health-api.yaml` |
