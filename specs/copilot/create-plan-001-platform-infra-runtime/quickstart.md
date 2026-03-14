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
┌───────────────────────────────────────────────────────────────────────────┐
│                         AVIS Platform (Azure)                             │
│                                                                           │
│  ┌──────────────────┐  A2A v1.0 card  ┌──────────────────────────────┐  │
│  │  Agent Registry  │◄───────────────▶│  Agent Container (ACA)        │  │
│  │  (FastAPI / ACA) │  A2ACardResolver│  Microsoft Agent Framework    │  │
│  └────────┬─────────┘                 │  /.well-known/agent-card.json │  │
│           │                           │  /a2a/{agent}/v1/message:..   │  │
│           │ RBAC                      └──────────┬────────────────────┘  │
│           │                                      │                        │
│           │ async pub/sub              async pub/sub + A2A sync           │
│           ▼                                      ▼                        │
│  ┌──────────────────┐              ┌──────────────────────────┐          │
│  │  Azure Service   │              │  Microsoft Fabric        │          │
│  │  Bus (Topics)    │              │  OneLake (Delta Lake)    │          │
│  └──────────────────┘              └──────────────────────────┘          │
│                                                                           │
│  ┌──────────────────┐  ┌───────────────────┐                             │
│  │  Azure App       │  │  Azure Monitor +  │                             │
│  │  Configuration   │  │  App Insights     │                             │
│  └──────────────────┘  └───────────────────┘                             │
└───────────────────────────────────────────────────────────────────────────┘
```

**Key concepts:**
- Every agent is built with **Microsoft Agent Framework** (`agent-framework-a2a`), which automatically serves an A2A v1.0 Agent Card and handles sync A2A task calls.
- Every agent runs in its own **Azure Container Apps** container with enforced CPU/memory limits.
- **Async** inter-agent communication uses **Azure Service Bus topics** with the standard [message envelope](./contracts/message-envelope.schema.json).
- **Sync** agent-to-agent calls (e.g., orchestrator delegating a task) use A2A v1.0 HTTP via `A2AAgent.run()` from the Agent Framework.
- Every agent registers its ACA base URL with the **Agent Registry**; the registry fetches the Agent Card via `A2ACardResolver`.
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

### Install agent development dependencies
```bash
# Core: Microsoft Agent Framework with A2A protocol support
pip install agent-framework-a2a

# Azure SDK dependencies (used by the base agent class)
pip install azure-servicebus azure-identity azure-appconfiguration azure-ai-projects

# Or install everything from the agent_base requirements file:
pip install -r src/agent_base/requirements.txt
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
# The echo agent is included as a reference agent built with Microsoft Agent Framework
docker build -t avisacr.azurecr.io/echo-agent:1.0.0 \
  -f src/agents/echo_agent/Dockerfile \
  src/agents/echo_agent/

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

The echo agent registers itself on startup by calling `POST /v1/registry/agents` with its own ACA base URL. The registry then fetches the Agent Card from `/.well-known/agent-card.json` (auto-served by Microsoft Agent Framework) via `A2ACardResolver`. To verify or register manually:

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

This verifies async inter-agent messaging via Azure Service Bus (User Story 2, SC-002, SC-003).

> **Note**: A2A synchronous calls (orchestrator → agent delegation) use `A2AAgent.run()` from Microsoft Agent Framework. The examples below cover the async pub/sub pattern via Service Bus, which is used for event-driven data pipelines between agents.

### 5a. Publish a message to a Service Bus topic (Python)

```python
# publisher.py — sends a test message to the echo-requests topic
import asyncio
import uuid
from datetime import datetime, timezone
from azure.servicebus.aio import ServiceBusClient
from azure.identity.aio import DefaultAzureCredential
import json

SERVICE_BUS_NAMESPACE = "avis-servicebus.servicebus.windows.net"
SOURCE_AGENT_ID = "your-agent-uuid-here"

async def main():
    credential = DefaultAzureCredential()
    async with ServiceBusClient(SERVICE_BUS_NAMESPACE, credential) as client:
        sender = client.get_topic_sender(topic_name="echo-requests")
        async with sender:
            envelope = {
                "protocolVersion": "1.0",
                "messageId": str(uuid.uuid4()),
                "correlationId": str(uuid.uuid4()),
                "sourceAgentId": SOURCE_AGENT_ID,
                "targetTopic": "echo-requests",
                "schemaVersion": "1.0.0",
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "payload": {"text": "Hello, AVIS platform!", "requestedAt": "2026-03-14T08:00:00Z"}
            }
            from azure.servicebus import ServiceBusMessage
            message = ServiceBusMessage(json.dumps(envelope))
            await sender.send_messages(message)
            print(f"Sent message: {envelope['messageId']}")

asyncio.run(main())
```

### 5b. Receive the echo response from a Service Bus subscription (Python)

```python
# subscriber.py — reads the echo response from the echo-responses topic
import asyncio
import json
from azure.servicebus.aio import ServiceBusClient
from azure.identity.aio import DefaultAzureCredential

SERVICE_BUS_NAMESPACE = "avis-servicebus.servicebus.windows.net"

async def main():
    credential = DefaultAzureCredential()
    async with ServiceBusClient(SERVICE_BUS_NAMESPACE, credential) as client:
        receiver = client.get_subscription_receiver(
            topic_name="echo-responses",
            subscription_name="test-consumer"
        )
        async with receiver:
            messages = await receiver.receive_messages(max_message_count=1, max_wait_time=10)
            for msg in messages:
                envelope = json.loads(str(msg))
                print(f"Received echo response:")
                print(f"  message_id:     {envelope['messageId']}")
                print(f"  correlation_id: {envelope['correlationId']}")
                print(f"  payload:        {envelope['payload']}")
                await receiver.complete_message(msg)

asyncio.run(main())
```

### 5c. Synchronous A2A call (agent-to-agent delegation)

For synchronous request-response between agents (e.g., an orchestrator calling the echo agent directly), use Microsoft Agent Framework's `A2AAgent`:

```python
# a2a_call.py — synchronous A2A call using Microsoft Agent Framework
import asyncio
import httpx
from a2a.client import A2ACardResolver
from agent_framework.a2a import A2AAgent

ECHO_AGENT_URL = "https://echo-agent.internal.avis-cae-dev.southeastasia.azurecontainerapps.io"

async def main():
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        # Discover the remote agent's capabilities via its A2A card
        resolver = A2ACardResolver(httpx_client=http_client, base_url=ECHO_AGENT_URL)
        agent_card = await resolver.get_agent_card()
        print(f"Discovered agent: {agent_card.name} (skills: {[s.id for s in agent_card.skills]})")

    # Delegate a task synchronously via A2A
    async with A2AAgent(name=agent_card.name, agent_card=agent_card, url=ECHO_AGENT_URL) as agent:
        response = await agent.run("Echo this message: Hello from the orchestrator")
        for message in response.messages:
            print(f"Agent response: {message}")

asyncio.run(main())
```

### Expected flow:
```
# Async pub/sub (Service Bus):
Test publisher ─── [echo-requests topic] ──▶ Echo Agent (Agent Framework)
                                              │
                                              ▼ (echoes payload back)
Test consumer ◀── [echo-responses topic] ──── Echo Agent

# Sync A2A delegation (Agent Framework):
Orchestrator ─── A2AAgent.run() ──▶ Echo Agent /a2a/echo/v1/message:stream
             ◀── streaming SSE ────────────────────────────────────────────
```

**Latency check**: Async message should be received within 5 seconds (SC-003).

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

### 6b. Read configuration in an agent using Azure App Configuration SDK

```python
# config_example.py — uses azure-appconfiguration (wrapped by src/agent_base/config.py)
from azure.appconfiguration import AzureAppConfigurationClient
from azure.identity import DefaultAzureCredential

APP_CONFIG_ENDPOINT = "https://avis-appconfig.azconfig.io"
VILLAGE_ID = "VLG-001"
REGION_ID = "SEA-TH"

credential = DefaultAzureCredential()
client = AzureAppConfigurationClient(base_url=APP_CONFIG_ENDPOINT, credential=credential)

def get_config(key: str, village_id: str, region_id: str) -> str:
    """Resolves config with village → region → system priority order."""
    for label in [f"village:{village_id}", f"region:{region_id}", "system"]:
        try:
            setting = client.get_configuration_setting(key=key, label=label)
            if setting:
                return setting.value
        except Exception:
            continue
    raise KeyError(f"Config key '{key}' not found")

# Resolves: village:VLG-001 → region:SEA-TH → system (highest priority wins)
retention_hours = get_config("avis/messaging/retention-hours", VILLAGE_ID, REGION_ID)
print(f"Retention hours for VLG-001: {retention_hours}")  # → "48"

# System-level value (no village override for this key)
heartbeat_interval = get_config("avis/agent/heartbeat-interval-seconds", VILLAGE_ID, REGION_ID)
print(f"Heartbeat interval: {heartbeat_interval}")  # → "30"
```

> In practice, agents use the `config.py` wrapper in `src/agent_base/` which handles label priority resolution and dynamic refresh automatically.

### 6c. Dynamic refresh (no restart required)

```python
# Dynamic refresh using the azure-appconfiguration watch feature
# (the agent_base/config.py wrapper enables this automatically)
from azure.appconfiguration import AzureAppConfigurationClient
from azure.identity import DefaultAzureCredential

# The base agent starts a background thread that calls watch() every 30 s.
# After a config change in App Configuration, the next get_config() call
# returns the new value without any agent restart (SC-005: < 60 s propagation).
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

This is the **mandatory independent test** from User Story 1: deploy a minimal echo agent (built with Microsoft Agent Framework), verify it appears in the registry, serves an A2A Agent Card, receives async messages, and publishes output.

```bash
# From repository root
cd tests/integration

# Set environment variables
export AVIS_REGISTRY_URL="https://registry.avis-platform.internal"
export AVIS_SERVICE_BUS_NAMESPACE="avis-servicebus.servicebus.windows.net"
export AVIS_APP_CONFIG_ENDPOINT="https://avis-appconfig.azconfig.io"
export AZURE_SUBSCRIPTION_ID="<your-subscription-id>"
export RESOURCE_GROUP="rg-avis-dev"
export ECHO_AGENT_URL="https://echo-agent.internal.avis-cae-dev.southeastasia.azurecontainerapps.io"

# Run the integration test suite
pytest test_echo_agent.py -v --timeout=120

# Expected output:
# PASSED test_echo_agent_appears_in_registry
# PASSED test_echo_agent_card_served_at_well_known_path       ← Agent Framework auto-serve
# PASSED test_echo_agent_a2a_card_valid                       ← A2A v1.0 schema check
# PASSED test_echo_agent_a2a_sync_call                        ← A2AAgent.run() test
# PASSED test_echo_agent_receives_service_bus_message         ← Async pub/sub test
# PASSED test_echo_agent_publishes_response
# PASSED test_message_latency_under_5_seconds
# PASSED test_schema_validation_rejects_invalid_contract
```

The test suite covers both communication patterns:
- **A2A sync** (`test_echo_agent_a2a_sync_call`): Uses `A2ACardResolver` to fetch the agent card, then `A2AAgent.run()` to send a task and verify the streaming response.
- **Service Bus async** (`test_echo_agent_receives_service_bus_message`): Publishes a standard message envelope to the `echo-requests` topic and asserts a correlated response appears on `echo-responses` within 5 seconds.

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
