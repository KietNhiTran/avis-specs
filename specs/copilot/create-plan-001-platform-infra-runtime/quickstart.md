# Quickstart: AVIS Platform Infrastructure & Agent Runtime

**Audience**: Agent developers, platform engineers, operations team  
**Feature**: 001-platform-infra-runtime  
**Date**: 2026-03-14  
**Prerequisites**: Azure CLI, Docker, Python 3.11+, access to AVIS Azure subscription

---

## Table of Contents

1. [Platform Overview](#1-platform-overview)
2. [Prerequisites & Local Setup](#2-prerequisites--local-setup)
3. [Deploy Platform Infrastructure (Bicep)](#3-deploy-platform-infrastructure-bicep)
4. [Register Your First Agent](#4-register-your-first-agent)
5. [Send and Receive a Message](#5-send-and-receive-a-message)
6. [Read Configuration Values](#6-read-configuration-values)
7. [Verify Observability](#7-verify-observability)
8. [Run the Echo Agent Integration Test](#8-run-the-echo-agent-integration-test)
9. [Operations Runbook Quick Reference](#9-operations-runbook-quick-reference)

---

## 1. Platform Overview

The AVIS platform provides the shared runtime infrastructure that all AVIS agents run on:

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AVIS Platform (Azure)                            │
│                                                                     │
│  ┌──────────────────┐   A2A v1.0   ┌──────────────────────────┐   │
│  │  Agent Registry  │◄────────────▶│  Agent Container (ACA)   │   │
│  │  (FastAPI / ACA) │              │  /.well-known/agent-card  │   │
│  └────────┬─────────┘              └──────────┬───────────────┘   │
│           │                                   │                    │
│           │ RBAC                               │ Publish / Subscribe│
│           ▼                                   ▼                    │
│  ┌──────────────────┐              ┌──────────────────────────┐   │
│  │  Azure Service   │              │  Microsoft Fabric        │   │
│  │  Bus (Topics)    │              │  OneLake (Delta Lake)    │   │
│  └──────────────────┘              └──────────────────────────┘   │
│           │                                                        │
│  ┌──────────────────┐  ┌───────────────────┐                      │
│  │  Azure App       │  │  Azure Monitor +  │                      │
│  │  Configuration   │  │  App Insights     │                      │
│  └──────────────────┘  └───────────────────┘                      │
└─────────────────────────────────────────────────────────────────────┘
```

**Key concepts:**
- Every agent runs in its own **Azure Container Apps** container with enforced CPU/memory limits.
- Agents communicate exclusively through **Azure Service Bus topics** using the standard [message envelope](./contracts/message-envelope.schema.json).
- Every agent publishes an **A2A v1.0 Agent Card** at `/.well-known/agent-card.json` and registers it with the **Agent Registry**.
- Configuration is read at runtime from **Azure App Configuration** — no container restarts required.
- Datasets are written to **Microsoft Fabric OneLake** in Delta Lake format.

---

## 2. Prerequisites & Local Setup

### Required tools
```bash
# Verify versions
az --version          # Azure CLI >= 2.55
docker --version      # Docker >= 24.0
python --version      # Python >= 3.11
pwsh --version        # PowerShell >= 7.3 (for IaC scripts)
```

### Install the AVIS Runtime SDK
```bash
pip install avis-runtime-sdk==1.0.0
# Or from source during development:
pip install -e ./src/runtime_sdk
```

### Authenticate to Azure
```bash
az login
az account set --subscription "AVIS-Dev"

# Verify ACR access
az acr login --name avisacr
```

### Clone and navigate
```bash
git clone https://github.com/avis-asia/avis-platform.git
cd avis-platform
```

---

## 3. Deploy Platform Infrastructure (Bicep)

> **Note**: This step is performed once by a platform engineer. Agent developers start at [Step 4](#4-register-your-first-agent).

### 3a. Set deployment parameters
```bash
# Copy and edit the dev parameters file
cp infra/parameters/dev.bicepparam.example infra/parameters/dev.bicepparam

# Edit required parameters:
# - location (e.g., "southeastasia")
# - environmentName (e.g., "dev")
# - fabricWorkspaceId (from Microsoft Fabric portal)
```

### 3b. Create resource group and deploy
```bash
RESOURCE_GROUP="rg-avis-dev"
LOCATION="southeastasia"
DEPLOYMENT_NAME="avis-platform-$(date +%Y%m%d%H%M%S)"

az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION

az deployment group create \
  --resource-group $RESOURCE_GROUP \
  --template-file infra/main.bicep \
  --parameters infra/parameters/dev.bicepparam \
  --name $DEPLOYMENT_NAME
```

### 3c. Verify deployment outputs
```bash
# Get registry URL and Service Bus namespace
az deployment group show \
  --resource-group $RESOURCE_GROUP \
  --name $DEPLOYMENT_NAME \
  --query "properties.outputs" \
  --output table
```

Expected outputs:
| Output | Example Value |
|--------|---------------|
| `registryApiUrl` | `https://registry.avis-platform.internal` |
| `serviceBusNamespace` | `avis-servicebus` |
| `appConfigEndpoint` | `https://avis-appconfig.azconfig.io` |
| `containerAppsEnvironment` | `avis-cae-dev` |

---

## 4. Register Your First Agent

This walkthrough deploys a minimal "echo" agent that receives messages and responds — satisfying User Story 1 (SC-001: deploy and exchange messages within 30 minutes).

### 4a. Build the echo agent image
```bash
# The echo agent is included in the platform repo for testing
docker build -t avisacr.azurecr.io/echo-agent:1.0.0 \
  -f src/agent_base/echo/Dockerfile \
  src/agent_base/echo/

docker push avisacr.azurecr.io/echo-agent:1.0.0
```

### 4b. Create the echo agent's Managed Identity
```bash
az identity create \
  --name "id-echo-agent" \
  --resource-group $RESOURCE_GROUP

MANAGED_IDENTITY_CLIENT_ID=$(az identity show \
  --name "id-echo-agent" \
  --resource-group $RESOURCE_GROUP \
  --query clientId -o tsv)

MANAGED_IDENTITY_RESOURCE_ID=$(az identity show \
  --name "id-echo-agent" \
  --resource-group $RESOURCE_GROUP \
  --query id -o tsv)

echo "Managed Identity Client ID: $MANAGED_IDENTITY_CLIENT_ID"
echo "Managed Identity Resource ID: $MANAGED_IDENTITY_RESOURCE_ID"
```

### 4c. Deploy the echo agent to Container Apps
```bash
REGISTRY_URL="https://registry.avis-platform.internal"

az containerapp create \
  --name "echo-agent" \
  --resource-group $RESOURCE_GROUP \
  --environment "avis-cae-dev" \
  --image "avisacr.azurecr.io/echo-agent:1.0.0" \
  --registry-server "avisacr.azurecr.io" \
  --user-assigned "$MANAGED_IDENTITY_RESOURCE_ID" \
  --cpu "0.5" \
  --memory "1.0Gi" \
  --min-replicas 1 \
  --max-replicas 1 \
  --ingress internal \
  --target-port 8080 \
  --env-vars \
    "AVIS_REGISTRY_URL=$REGISTRY_URL" \
    "AVIS_SERVICE_BUS_NAMESPACE=avis-servicebus.servicebus.windows.net" \
    "AVIS_APP_CONFIG_ENDPOINT=https://avis-appconfig.azconfig.io" \
    "AZURE_CLIENT_ID=$MANAGED_IDENTITY_CLIENT_ID"
```

### 4d. Register the agent with the platform registry

The echo agent registers itself on startup via the runtime SDK. To verify or register manually:

```bash
# Get the echo agent's internal FQDN
ECHO_AGENT_FQDN=$(az containerapp show \
  --name "echo-agent" \
  --resource-group $RESOURCE_GROUP \
  --query "properties.configuration.ingress.fqdn" -o tsv)

# Register via registry API
REGISTRY_TOKEN=$(az account get-access-token \
  --resource "https://registry.avis-platform.internal" \
  --query accessToken -o tsv)

curl -X POST "$REGISTRY_URL/v1/registry/agents" \
  -H "Authorization: Bearer $REGISTRY_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-Correlation-Id: $(uuidgen)" \
  -d "{
    \"agentCardUrl\": \"https://$ECHO_AGENT_FQDN/.well-known/agent-card.json\",
    \"containerImage\": \"avisacr.azurecr.io/echo-agent:1.0.0\",
    \"managedIdentityClientId\": \"$MANAGED_IDENTITY_CLIENT_ID\",
    \"resourceLimits\": {
      \"cpuCores\": \"0.5\",
      \"memoryMb\": 512
    }
  }"
```

### 4e. Verify registration
```bash
# List all active agents — echo-agent should appear with status: active
curl "$REGISTRY_URL/v1/registry/agents?status=active" \
  -H "Authorization: Bearer $REGISTRY_TOKEN" | python -m json.tool
```

Expected output (abbreviated):
```json
{
  "items": [
    {
      "agentId": "a1b2c3d4-...",
      "name": "echo-agent",
      "version": "1.0.0",
      "status": "active",
      "publishedTopics": ["echo-responses"],
      "subscribedTopics": ["echo-requests"]
    }
  ],
  "totalCount": 1
}
```

---

## 5. Send and Receive a Message

This verifies inter-agent messaging (User Story 2, SC-002, SC-003).

### 5a. Using the Runtime SDK (Python)

```python
# publisher.py — sends a test message to the echo-requests topic
import asyncio
from avis_runtime_sdk.messaging import Publisher
from avis_runtime_sdk.models import MessageEnvelope
import uuid
from datetime import datetime, timezone

async def main():
    publisher = Publisher(
        namespace="avis-servicebus.servicebus.windows.net",
        topic="echo-requests",
        source_agent_id="your-agent-uuid-here"
    )

    envelope = MessageEnvelope(
        message_id=str(uuid.uuid4()),
        correlation_id=str(uuid.uuid4()),
        source_agent_id="your-agent-uuid-here",
        target_topic="echo-requests",
        schema_version="1.0.0",
        timestamp=datetime.now(timezone.utc).isoformat(),
        payload={"text": "Hello, AVIS platform!", "requestedAt": "2026-03-14T08:00:00Z"}
    )

    await publisher.send(envelope)
    print(f"Sent message: {envelope.message_id}")

asyncio.run(main())
```

### 5b. Verify the echo response
```python
# subscriber.py — reads the echo response from echo-responses topic
import asyncio
from avis_runtime_sdk.messaging import Subscriber

async def main():
    subscriber = Subscriber(
        namespace="avis-servicebus.servicebus.windows.net",
        topic="echo-responses",
        subscription="test-consumer",
        consumer_agent_id="your-consumer-agent-uuid"
    )

    async with subscriber:
        async for envelope in subscriber.receive(max_messages=1, timeout_seconds=10):
            print(f"Received echo response:")
            print(f"  message_id:    {envelope.message_id}")
            print(f"  correlation_id: {envelope.correlation_id}")
            print(f"  payload:        {envelope.payload}")
            break

asyncio.run(main())
```

### Expected flow:
```
Test publisher ─── [echo-requests topic] ──▶ Echo Agent
                                              │
                                              ▼ (echoes payload back)
Test consumer ◀── [echo-responses topic] ──── Echo Agent
```

**Latency check**: Message should be received within 5 seconds (SC-003).

---

## 6. Read Configuration Values

Demonstrates the hierarchical configuration system (User Story 4, FR-010, FR-011).

### 6a. Set configuration values via Azure portal or CLI

```bash
APP_CONFIG_ENDPOINT="https://avis-appconfig.azconfig.io"

# System-wide default
az appconfig kv set \
  --endpoint "$APP_CONFIG_ENDPOINT" \
  --key "avis/messaging/retention-hours" \
  --value "72" \
  --label "system" \
  --yes

# Village-level override for VLG-001
az appconfig kv set \
  --endpoint "$APP_CONFIG_ENDPOINT" \
  --key "avis/messaging/retention-hours" \
  --value "48" \
  --label "village:VLG-001" \
  --yes
```

### 6b. Read configuration in an agent using the Runtime SDK

```python
# config_example.py
from avis_runtime_sdk.config import ConfigClient

config = ConfigClient(
    endpoint="https://avis-appconfig.azconfig.io",
    village_id="VLG-001",
    region_id="SEA-TH"
)

# Resolves: village:VLG-001 → region:SEA-TH → system (highest priority wins)
retention_hours = config.get("avis/messaging/retention-hours")
print(f"Retention hours for VLG-001: {retention_hours}")  # → "48"

# System-level value (no village override for this key)
heartbeat_interval = config.get("avis/agent/heartbeat-interval-seconds")
print(f"Heartbeat interval: {heartbeat_interval}")  # → "30"
```

### 6c. Dynamic refresh (no restart required)

```python
# Dynamic refresh — agent polls for changes every 30 seconds
config = ConfigClient(
    endpoint="https://avis-appconfig.azconfig.io",
    village_id="VLG-001",
    region_id="SEA-TH",
    refresh_interval_seconds=30
)

# Change the value in App Configuration, then:
# The next config.get() call after 30 s will return the new value
# without any agent restart (SC-005: < 60 s propagation)
```

---

## 7. Verify Observability

Demonstrates operations monitoring (User Story 3, FR-013 through FR-016).

### 7a. View agent health in Azure Monitor

```bash
# Query agent health status from Log Analytics
az monitor log-analytics query \
  --workspace "avis-law-dev" \
  --analytics-query "
    customMetrics
    | where name == 'avis.agent.status'
    | summarize avg(value) by tostring(customDimensions.agentName)
    | order by avg_value desc
  " \
  --timespan "PT1H"
```

### 7b. Check message throughput

```bash
az monitor log-analytics query \
  --workspace "avis-law-dev" \
  --analytics-query "
    AzureMetrics
    | where ResourceType == 'MICROSOFT.SERVICEBUS/NAMESPACES'
    | where MetricName in ('IncomingMessages', 'ActiveMessages')
    | summarize sum(Total) by MetricName, bin(TimeGenerated, 5m)
    | order by TimeGenerated desc
  " \
  --timespan "PT1H"
```

### 7c. Trace a request across agents using correlation ID

```bash
CORRELATION_ID="550e8400-e29b-41d4-a716-446655440000"

az monitor log-analytics query \
  --workspace "avis-law-dev" \
  --analytics-query "
    traces
    | where customDimensions.correlationId == '$CORRELATION_ID'
    | project timestamp, cloud_RoleName, message, customDimensions
    | order by timestamp asc
  " \
  --timespan "PT24H"
```

### 7d. Open the Azure Monitor Workbook dashboard

1. Navigate to: **Azure Monitor → Workbooks → AVIS Platform Health**
2. The workbook shows:
   - Agent status grid (active / inactive / error per agent)
   - Message throughput graph (messages/minute per topic)
   - Queue depth and consumer lag per topic
   - Alert history (last 24 hours)

---

## 8. Run the Echo Agent Integration Test

This is the **mandatory independent test** from User Story 1: deploy a minimal echo agent, verify it appears in registry, receives messages, and publishes output.

```bash
# From repository root
cd tests/integration

# Set environment variables
export AVIS_REGISTRY_URL="https://registry.avis-platform.internal"
export AVIS_SERVICE_BUS_NAMESPACE="avis-servicebus.servicebus.windows.net"
export AVIS_APP_CONFIG_ENDPOINT="https://avis-appconfig.azconfig.io"
export AZURE_SUBSCRIPTION_ID="<your-subscription-id>"
export RESOURCE_GROUP="rg-avis-dev"

# Run the integration test suite
pytest test_echo_agent.py -v --timeout=120

# Expected output:
# PASSED test_echo_agent_appears_in_registry
# PASSED test_echo_agent_receives_message
# PASSED test_echo_agent_publishes_response
# PASSED test_message_latency_under_5_seconds
# PASSED test_schema_validation_rejects_invalid_contract
```

---

## 9. Operations Runbook Quick Reference

### Check platform health
```bash
curl "$REGISTRY_URL/health" | python -m json.tool
```

### List all agents and their status
```bash
curl "$REGISTRY_URL/v1/registry/agents" \
  -H "Authorization: Bearer $REGISTRY_TOKEN" | python -m json.tool
```

### Force-deregister a stopped/error agent
```bash
AGENT_ID="<agent-uuid>"
curl -X DELETE "$REGISTRY_URL/v1/registry/agents/$AGENT_ID" \
  -H "Authorization: Bearer $REGISTRY_TOKEN" \
  -H "X-Correlation-Id: $(uuidgen)"
```

### Update a configuration value
```bash
az appconfig kv set \
  --endpoint "$APP_CONFIG_ENDPOINT" \
  --key "avis/agent/heartbeat-interval-seconds" \
  --value "60" \
  --label "system" \
  --yes
# Running agents pick up this change within 30 seconds (no restart needed)
```

### View configuration audit log
```bash
az monitor log-analytics query \
  --workspace "avis-law-dev" \
  --analytics-query "
    AuditLogs
    | where OperationName contains 'AppConfiguration'
    | project TimeGenerated, InitiatedBy, TargetResources, Result
    | order by TimeGenerated desc
    | limit 50
  " \
  --timespan "P7D"
```

### Trigger manual Agent Card refresh
```bash
AGENT_ID="<agent-uuid>"
curl -X POST "$REGISTRY_URL/v1/registry/agents/$AGENT_ID/card/refresh" \
  -H "Authorization: Bearer $REGISTRY_TOKEN" \
  -H "X-Correlation-Id: $(uuidgen)"
```

---

## Next Steps

- **S02 — Village Identity & Data Governance**: Attach village-level data ownership and per-country sovereignty policies to the platform storage layer.
- **S03+ — Domain Agents**: Use this quickstart as the reference for deploying Climate Risk, Market Intelligence, and other domain agents onto the platform.
- **Tasks**: See `tasks.md` (generated by `speckit.tasks`) for the full implementation task breakdown.
