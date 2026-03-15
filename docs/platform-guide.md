# AVIS Platform Developer Guide

**Task**: T055 (Phase 8)

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Agent Development Workflow](#agent-development-workflow)
3. [API Reference](#api-reference)
4. [Configuration Management](#configuration-management)
5. [Security Model](#security-model)
6. [Observability](#observability)
7. [Deployment Guide](#deployment-guide)

---

## Architecture Overview

AVIS (Agentic Village Intelligence System) is a multi-agent platform built on Azure, designed for agricultural advisory services across South and Southeast Asia.

### Core Components

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Compute** | Azure Container Apps | Container-per-agent isolation |
| **Messaging** | Azure Service Bus Standard | Topic-based pub/sub messaging |
| **Configuration** | Azure App Configuration | Hierarchical config (system → region → village) |
| **Storage** | Azure Table Storage | Agent registry index |
| **Data Lake** | Microsoft Fabric OneLake | Delta Lake datasets |
| **Observability** | Azure Monitor + App Insights | Metrics, logs, traces, dashboards |
| **Security** | Azure Entra ID | Managed Identity, OAuth 2.0, RBAC |
| **IaC** | Bicep | Infrastructure as Code |

### Communication Patterns

- **Synchronous (A2A Protocol)**: Agent-to-agent direct calls via A2A v1.0
- **Asynchronous (Service Bus)**: Topic-based pub/sub for decoupled messaging

### Directory Structure

```
infra/                          # Bicep IaC modules
├── main.bicep                  # Top-level orchestration
├── modules/                    # Individual resource modules
├── parameters/                 # Environment parameters (dev, prod)
└── dashboards/                 # Azure Monitor Workbook templates

src/
├── registry/                   # FastAPI Registry API
│   ├── main.py                 # Application entry point
│   ├── models/                 # Pydantic data models
│   ├── routers/                # API endpoint handlers
│   ├── services/               # Business logic layer
│   └── middleware/             # Auth, logging, security
├── agent_base/                 # Shared base agent image
│   ├── avis_agent.py           # Base agent class (extends Agent Framework)
│   ├── messaging.py            # Service Bus pub/sub
│   ├── config.py               # App Configuration client
│   ├── content_safety.py       # Content Safety filtering
│   └── observability.py        # OpenTelemetry + logging
└── agents/
    └── echo_agent/             # Reference implementation

tests/
├── contract/                   # Schema/API contract validation
├── integration/                # ACA + Service Bus E2E tests
└── unit/                       # Pure logic unit tests
```

---

## Agent Development Workflow

### 1. Create Your Agent

Extend `AvisAgent` to create a new domain agent:

```python
from agent_base.avis_agent import AvisAgent
from agent_framework import AgentResponse, AgentThread

class MyAgent(AvisAgent):
    async def run(self, messages, *, thread=None, **kwargs):
        # Your domain logic here
        return AgentResponse(message="Result")
```

### 2. Define Agent Card Skills

Your agent's A2A Agent Card is auto-served by the Microsoft Agent Framework at `/.well-known/agent-card.json`. Configure skills via the framework's skill registration.

### 3. Register with Platform

Registration is performed by the deployment pipeline:

```bash
curl -X POST https://registry.avis.internal/v1/registry/agents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "agentCardUrl": "https://my-agent.internal/.well-known/agent-card.json",
    "containerImage": "avisacr.azurecr.io/my-agent:1.0.0",
    "managedIdentityClientId": "...",
    "resourceLimits": {"cpuCores": "0.5", "memoryMb": 1024}
  }'
```

### 4. Subscribe to Topics

Declare topics in your Agent Card skills using tags:
- `publishes:topic-name` — topics you publish to
- `subscribes:topic-name` — topics you subscribe to

### 5. Publish and Consume Messages

```python
from agent_base.messaging import MessagePublisher, MessageSubscriber

# Publish
publisher = MessagePublisher(namespace="avis-sb.servicebus.windows.net")
await publisher.publish(
    topic="my-topic",
    payload={"data": "value"},
    source_agent_id="my-agent-id",
)

# Subscribe
subscriber = MessageSubscriber(namespace="avis-sb.servicebus.windows.net")
await subscriber.subscribe(
    topic="my-topic",
    subscription="my-agent",
    handler=my_handler,
)
```

---

## API Reference

### Agent Registration

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/v1/registry/agents` | Register a new agent |
| `GET` | `/v1/registry/agents` | List/discover agents |
| `GET` | `/v1/registry/agents/{agentId}` | Get agent detail |
| `PUT` | `/v1/registry/agents/{agentId}/status` | Update status |
| `DELETE` | `/v1/registry/agents/{agentId}` | Deregister agent |
| `POST` | `/v1/registry/agents/{agentId}/heartbeat` | Send heartbeat |
| `POST` | `/v1/registry/agents/{agentId}/card/refresh` | Refresh card |

### Platform Health

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Platform health summary |
| `GET` | `/.well-known/agent-card.json` | Registry's A2A card |

### Error Responses

All errors follow RFC 7807 Problem Details format:

```json
{
  "type": "https://avis.asia/problems/validation-error",
  "title": "Validation Error",
  "status": 422,
  "detail": "One or more request fields failed validation.",
  "correlationId": "550e8400-e29b-41d4-a716-446655440000",
  "errors": {
    "body.agentCardUrl": ["agentCardUrl must be an HTTPS URL."]
  }
}
```

---

## Configuration Management

### Hierarchical Resolution

Configuration values are resolved with priority:
1. **Village** (`village:{village-id}`) — most specific
2. **Region** (`region:{region-id}`) — regional defaults
3. **System** (no label) — platform-wide defaults

### Well-Known Configuration Keys

| Key | Default | Description |
|-----|---------|-------------|
| `avis/agent/heartbeat-interval-seconds` | 30 | Heartbeat emission interval |
| `avis/agent/inactive-timeout-seconds` | 90 | Heartbeat timeout before error |
| `avis/messaging/retention-hours` | 72 | Message retention period |
| `avis/messaging/max-retries` | 3 | Message delivery retry count |

### Hot Reload

Agents using `AppConfigClient` automatically poll for changes every 30 seconds (configurable). No restart required — changes take effect within 60 seconds (SC-005).

---

## Security Model

### Authentication

- **Registry API**: Azure Entra ID Bearer tokens (JWT)
- **Agent-to-Agent**: OAuth 2.0 client credentials via Managed Identity
- **Azure Services**: System-assigned Managed Identity (no API keys — FR-017)

### Authorisation

- **Topic-level RBAC**: Agents can only access topics declared in their registration
- **Service Bus roles**: Data Sender for published topics, Data Receiver for subscribed topics
- **Key Vault**: Secrets User role for accessing secrets

### Content Safety

AI agent I/O is filtered through Azure AI Content Safety for:
- Hate speech, violence, sexual content, self-harm
- Blocked content generates security events and ops alerts

### Encryption

- **In transit**: TLS 1.2+ (mTLS for internal ACA communication)
- **At rest**: AES-256 (Azure platform-managed keys)

---

## Observability

### Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `avis.agent.status` | Gauge | Agent active/inactive status |
| `avis.agent.cpu_pct` | Histogram | CPU usage percentage |
| `avis.agent.memory_mb` | Histogram | Memory usage in MB |

### Dashboards

The platform health dashboard (`infra/dashboards/platform-health.json`) provides:
- Agent status table
- Message throughput timeline
- Queue depth per topic
- CPU/memory utilisation
- Error rate timeline
- Dead-letter queue depth

### Alerts

| Alert | Severity | Condition |
|-------|----------|-----------|
| Agent Error State | Warning | Any agent enters error state |
| Queue Depth High | Warning | Active messages > 1000 |
| Dead Letter Growth | Critical | Dead-lettered messages > 10 |
| Delivery Failure | Warning | Delivery failures > 5 per 5 min |

---

## Deployment Guide

### Prerequisites

- Azure subscription with Contributor access
- Azure CLI installed and authenticated
- Python 3.11+ for local development

### Deploy Infrastructure

```bash
# Deploy to dev environment
az deployment group create \
  --resource-group rg-avis-dev \
  --template-file infra/main.bicep \
  --parameters infra/parameters/dev.bicepparam
```

### Build and Deploy Registry

```bash
# Build and push container image
az acr build \
  --registry avisacr \
  --image avis-registry:latest \
  --file src/registry/Dockerfile .

# Deploy to Container Apps
az containerapp create \
  --name avis-registry \
  --environment avis-dev-cae \
  --image avisacr.azurecr.io/avis-registry:latest \
  --target-port 8080 \
  --ingress external
```

### Build and Deploy Echo Agent

```bash
az acr build \
  --registry avisacr \
  --image echo-agent:latest \
  --file src/agents/echo_agent/Dockerfile .

az containerapp create \
  --name echo-agent \
  --environment avis-dev-cae \
  --image avisacr.azurecr.io/echo-agent:latest \
  --target-port 8081
```
