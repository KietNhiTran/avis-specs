# Quickstart: AVIS Platform Infrastructure & Agent Runtime

**Spec**: S01 — Platform Infrastructure & Agent Runtime  
**Branch**: `001-platform-infra-runtime`  
**Audience**: Agent developers, platform administrators, DevOps engineers  
**Estimated completion time**: ~30 minutes end-to-end (SC-001 target: agent registered and exchanging messages within 30 minutes of packaging)

---

## Overview

This guide walks you through:
1. Setting up your local development environment
2. Deploying the platform infrastructure to Azure
3. Registering and deploying your first agent
4. Verifying end-to-end message flow between two agents
5. Confirming observability and health monitoring

---

## Prerequisites

### Tools Required

| Tool | Version | Install |
|---|---|---|
| Azure CLI | ≥ 2.57 | `brew install azure-cli` / [docs.microsoft.com](https://learn.microsoft.com/cli/azure/install-azure-cli) |
| Bicep CLI | ≥ 0.25 | `az bicep install` |
| Python | 3.12+ | `brew install python@3.12` / [python.org](https://python.org) |
| Docker Desktop | ≥ 4.28 | [docker.com/products/docker-desktop](https://docker.com/products/docker-desktop) |
| Git | ≥ 2.40 | `brew install git` |
| PowerShell | ≥ 7.4 | `brew install --cask powershell` / [github.com/PowerShell](https://github.com/PowerShell/PowerShell) |

### Azure Permissions Required

You need the following roles on the target Azure subscription:
- `Contributor` (to create resource groups and resources)
- `User Access Administrator` (to assign RBAC roles to managed identities)

### Azure Subscription Setup

```bash
# Log in to Azure
az login

# Set your target subscription
az account set --subscription "<your-subscription-id>"

# Verify you're in the right subscription
az account show --query "{name:name, id:id}" -o table
```

---

## Step 1: Clone the Repository and Install the SDK

```bash
# Clone the AVIS monorepo
git clone https://github.com/avis-asia/avis-specs.git
cd avis-specs

# Install the AVIS platform SDK (Python)
cd sdk/python
pip install -e ".[dev]"

# Verify installation
python -c "import avis_platform; print('SDK ready:', avis_platform.__version__)"
```

---

## Step 2: Deploy Platform Infrastructure

The platform is deployed via Bicep IaC. All resources are provisioned into a single Azure Resource Group.

### 2a. Configure Parameters

```bash
# Copy the dev parameters template
cp infra/parameters/dev.bicepparam.example infra/parameters/dev.bicepparam

# Edit dev.bicepparam — set your values:
#   - location: "australiaeast"  (or nearest supported region)
#   - prefix: "avis"             (resource name prefix)
#   - environment: "dev"
nano infra/parameters/dev.bicepparam
```

**`dev.bicepparam` key settings**:

```bicep
using '../main.bicep'

param location = 'australiaeast'
param prefix = 'avis'
param environment = 'dev'
param serviceBusSku = 'Premium'        // Required for VNet integration
param configStoreSku = 'Standard'
param logRetentionDays = 30
```

### 2b. Validate and Deploy

```bash
# Lint the Bicep templates
az bicep lint infra/main.bicep

# Validate the deployment (dry-run — no resources created)
az deployment sub validate \
  --location australiaeast \
  --template-file infra/main.bicep \
  --parameters infra/parameters/dev.bicepparam

# Deploy (takes ~5–10 minutes)
az deployment sub create \
  --location australiaeast \
  --template-file infra/main.bicep \
  --parameters infra/parameters/dev.bicepparam \
  --name "avis-platform-dev"
```

### 2c. Verify Deployed Resources

After deployment, you should see these resources in your resource group `rg-avis-dev`:

| Resource | Type |
|---|---|
| `avis-dev-aca-env` | Azure Container Apps Environment |
| `avis-dev-sb` | Azure Service Bus Namespace (Premium) |
| `avis-dev-appconfig` | Azure App Configuration |
| `avis-dev-kv` | Azure Key Vault |
| `avis-dev-acr` | Azure Container Registry |
| `avis-dev-storage` | Azure Storage Account (Blob + Table) |
| `avis-dev-law` | Log Analytics Workspace |
| `avis-dev-ai` | Application Insights |
| `registry-api` | Azure Container App (Registry API) |

```bash
# Verify resource group contents
az resource list --resource-group rg-avis-dev -o table

# Get the Registry API URL
REGISTRY_URL=$(az containerapp show \
  --name registry-api \
  --resource-group rg-avis-dev \
  --query "properties.configuration.ingress.fqdn" -o tsv)
echo "Registry API: https://$REGISTRY_URL"

# Health check
curl "https://$REGISTRY_URL/health"
# Expected: {"status":"healthy", ...}
```

---

## Step 3: Build and Push Your First Agent Image

We'll use the included `echo-agent` example, which receives a message and publishes it back with a response envelope.

```bash
cd samples/echo-agent

# Build the Docker image
docker build -t echo-agent:1.0.0 .

# Authenticate to Azure Container Registry
ACR_NAME=$(az acr list --resource-group rg-avis-dev --query "[0].name" -o tsv)
az acr login --name $ACR_NAME

# Tag and push
docker tag echo-agent:1.0.0 $ACR_NAME.azurecr.io/echo-agent:1.0.0
docker push $ACR_NAME.azurecr.io/echo-agent:1.0.0

echo "Image pushed: $ACR_NAME.azurecr.io/echo-agent:1.0.0"
```

---

## Step 4: Register the Echo Agent

Get an Entra ID token and call the Registry API to register your agent.

```bash
# Get a token (developer account — in CI/CD use managed identity)
TOKEN=$(az account get-access-token \
  --resource "https://avis.asia/registry" \
  --query "accessToken" -o tsv)

# Register the agent
curl -X POST "https://$REGISTRY_URL/agents" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d @samples/echo-agent/registration.json

# Expected response (201 Created):
# {
#   "agentId": "<uuid>",
#   "name": "Echo Agent",
#   "version": "1.0.0",
#   "state": "starting",
#   ...
# }
```

**`samples/echo-agent/registration.json`** structure (reference — not a real file path until implementation):

```json
{
  "name": "Echo Agent",
  "version": "1.0.0",
  "containerImageUri": "<acr-name>.azurecr.io/echo-agent:1.0.0",
  "resourceLimits": { "cpu": 0.5, "memoryGiB": 1.0 },
  "agentCard": {
    "name": "Echo Agent",
    "description": "Test agent that echoes received messages back to the echo-responses topic.",
    "version": "1.0.0",
    "provider": { "organization": "AVIS Asia" },
    "supportedInterfaces": [
      { "protocol": "http", "baseUrl": "https://echo-agent.internal.azurecontainerapps.io" }
    ],
    "skills": [
      {
        "id": "echo-message",
        "name": "Echo Message",
        "description": "Echoes any message received on echo-requests back to echo-responses.",
        "tags": ["test", "echo"],
        "subscribedTopics": ["echo-requests"],
        "publishedTopics": ["echo-responses"]
      }
    ],
    "securitySchemes": {
      "entraId": {
        "type": "oauth2",
        "flows": {
          "clientCredentials": {
            "tokenUrl": "https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/token",
            "_note": "Replace <tenant-id> with your Azure Entra ID tenant ID (found in Azure Portal > Entra ID > Overview > Tenant ID).",
            "scopes": { "https://servicebus.azure.net/.default": "Service Bus access" }
          }
        }
      }
    },
    "securityRequirements": [
      { "entraId": ["https://servicebus.azure.net/.default"] }
    ]
  }
}
```

### Wait for Agent to Become Active

```bash
AGENT_ID="<uuid-from-registration-response>"

# Poll until state = active (usually < 60 seconds)
watch -n 5 "curl -s -H 'Authorization: Bearer $TOKEN' \
  https://$REGISTRY_URL/agents/$AGENT_ID | jq '.state'"
```

---

## Step 5: Verify Agent Registry Discovery

Test A2A runtime discovery — query the registry for agents with the `test` tag:

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "https://$REGISTRY_URL/agent-cards?tags=test&state=active" | jq .

# Expected: 1 result with the Echo Agent's card
```

---

## Step 6: Send a Test Message

Use the AVIS SDK to publish a message to the `echo-requests` topic:

```python
# test_messaging.py
import asyncio
from avis_platform.messaging import PlatformMessagingClient
from avis_platform.models import MessageEnvelope
import uuid

async def main():
    client = PlatformMessagingClient.from_env()  # reads AVIS_SERVICE_BUS_NAMESPACE etc.
    
    envelope = MessageEnvelope(
        source_agent_id="<your-test-sender-agent-id>",
        topic="echo-requests",
        schema_version="1.0.0",
        correlation_id=str(uuid.uuid4()),
        payload={"message": "Hello from AVIS quickstart!", "test": True}
    )
    
    await client.publish(envelope)
    print(f"Published message {envelope.message_id} to echo-requests")
    print(f"Correlation ID: {envelope.correlation_id}")

asyncio.run(main())
```

```bash
# Set connection environment variable (from Key Vault via App Configuration)
export AVIS_SERVICE_BUS_NAMESPACE="avis-dev-sb.servicebus.windows.net"
export AZURE_CLIENT_ID="<managed-identity-client-id>"

python test_messaging.py
```

### Verify Echo Response

```bash
# Subscribe to echo-responses to verify the agent processed the message
python -c "
import asyncio
from avis_platform.messaging import PlatformMessagingClient

async def main():
    client = PlatformMessagingClient.from_env()
    async for msg in client.subscribe('echo-responses', max_messages=1, timeout=30):
        print('Echo received:', msg.payload)
        print('Correlation ID:', msg.correlation_id)

asyncio.run(main())
"
```

---

## Step 7: Verify Observability

### Check Agent Health via Registry API

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "https://$REGISTRY_URL/health/agents/$AGENT_ID" | jq .

# Expected:
# {
#   "agentId": "<uuid>",
#   "state": "active",
#   "uptimeSeconds": 120,
#   "resourceUtilization": { "cpuPercent": 2.1, "memoryPercent": 12.5 }
# }
```

### View Structured Logs in Log Analytics

```bash
# Query Log Analytics for messages with your correlation ID
WORKSPACE_ID=$(az monitor log-analytics workspace show \
  --resource-group rg-avis-dev \
  --workspace-name avis-dev-law \
  --query "customerId" -o tsv)

az monitor log-analytics query \
  --workspace $WORKSPACE_ID \
  --analytics-query "
    traces
    | where customDimensions.correlationId == '<your-correlation-id>'
    | project timestamp, message, customDimensions.agentId, customDimensions.topic
    | order by timestamp asc
  " \
  -o table
```

### Open Azure Monitor Dashboard

1. Navigate to [portal.azure.com](https://portal.azure.com)
2. Open resource group `rg-avis-dev`
3. Open `avis-dev-ai` (Application Insights)
4. Go to **Application Map** — you'll see the echo agent and message flow visualized
5. Go to **Live Metrics** — real-time CPU, memory, and message throughput

---

## Step 8: Test Configuration Hierarchy

```python
# test_config.py
from avis_platform.config import HierarchicalConfigClient

client = HierarchicalConfigClient.from_env()

# Read a system-level default
value = client.get("agents/echo/max-payload-kb")
print(f"System default: {value}")

# Set a village-level override (requires admin role)
client.set(
    key="agents/echo/max-payload-kb",
    value="512",
    scope="village",
    scope_id="village-123"
)

# Read with hierarchy resolution (village > region > system)
value = client.get("agents/echo/max-payload-kb", scope="village", scope_id="village-123")
print(f"Village override: {value}")  # Should print 512
```

```bash
export AVIS_APP_CONFIG_ENDPOINT="https://avis-dev-appconfig.azconfig.io"
python test_config.py
```

---

## Step 9: Test Security Enforcement

Verify unauthorized access is rejected:

```bash
# Attempt without a token — expect 401
curl -X GET "https://$REGISTRY_URL/agents" 
# Expected: {"status": 401, "title": "Unauthorized", ...}

# Attempt with an invalid token — expect 401
curl -X GET "https://$REGISTRY_URL/agents" \
  -H "Authorization: Bearer invalid-token-here"
# Expected: {"status": 401, ...}
```

---

## Troubleshooting

### Agent Stuck in `starting` State

```bash
# Check Container App logs
az containerapp logs show \
  --name echo-agent \
  --resource-group rg-avis-dev \
  --follow

# Common causes:
# - Image pull failure (check ACR permissions)
# - Missing environment variables (check Container App configuration)
# - Health probe endpoint not responding (check /health route in agent code)
```

### Messages Not Delivered

```bash
# Check Service Bus topic metrics
az monitor metrics list \
  --resource "/subscriptions/<sub-id>/resourceGroups/rg-avis-dev/providers/Microsoft.ServiceBus/namespaces/avis-dev-sb" \
  --metric "DeadletteredMessages" \
  --interval PT1M \
  -o table

# Check dead-letter queue
az servicebus topic subscription list \
  --resource-group rg-avis-dev \
  --namespace-name avis-dev-sb \
  --topic-name echo-requests \
  -o table
```

### Registry API Returns 503

```bash
# Check Registry API Container App status
az containerapp show \
  --name registry-api \
  --resource-group rg-avis-dev \
  --query "properties.runningStatus" -o tsv

# Restart if needed
az containerapp revision restart \
  --name registry-api \
  --resource-group rg-avis-dev \
  --revision latest
```

---

## Summary Checklist

After completing this quickstart, verify:

- [ ] Platform infrastructure deployed to Azure (all 9 resources in `rg-avis-dev`)
- [ ] Registry API health endpoint returns `{"status":"healthy"}`
- [ ] Echo agent container image pushed to ACR
- [ ] Echo agent registered and reached `active` state within 60 seconds (SC-001)
- [ ] Test message published to `echo-requests`
- [ ] Echo response received from `echo-responses` with matching `correlationId`
- [ ] Agent health visible in Registry API `/health/agents/{id}` (FR-013)
- [ ] Structured logs queryable in Log Analytics by `correlationId` (FR-015)
- [ ] Unauthorized requests rejected with 401 (FR-017, FR-021)
- [ ] Village-level config override takes effect without agent restart (SC-005)

---

## Next Steps

| What | Where |
|---|---|
| Build a real domain agent | See `samples/agent-template/` and the [Agent SDK Reference](../sdk/python/README.md) |
| Deploy Village Identity (S02) | See `specs/002-village-identity/spec.md` |
| Add a new Service Bus topic | See `contracts/registry-api.openapi.yaml` → `POST /topics` |
| Review all data contracts | See `contracts/` in this directory |
| Understand the entity model | See `data-model.md` in this directory |
| View Azure service rationale | See `research.md` in this directory |
