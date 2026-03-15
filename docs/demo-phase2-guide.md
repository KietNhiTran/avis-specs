# AVIS Platform — Phase 2 Demo Guide

**Feature**: 001 — Platform Infrastructure & Agent Runtime  
**Phase**: 2 — Foundational (Blocking Prerequisites)  
**Date**: 2026-03-15

---

## Overview

Phase 2 establishes the foundational infrastructure, data models, and base agent image that **all user stories depend on**. This guide walks through verifying each component.

---

## Prerequisites

- Python 3.11+
- Azure CLI (for Bicep validation)
- `pydantic>=2.7.0` (installed via `pip install -e ".[dev]"`)

---

## Step 1: Verify Project Structure

```bash
# Check all infrastructure modules exist
ls -la infra/modules/
# Expected: acr.bicep, app-configuration.bicep, container-apps-env.bicep,
#           fabric-workspace.bicep, key-vault.bicep, monitor.bicep,
#           network.bicep, service-bus.bicep

# Check main orchestration
ls infra/main.bicep

# Check parameter files
cat infra/parameters/dev.bicepparam
cat infra/parameters/prod.bicepparam
```

---

## Step 2: Validate Bicep Templates

```bash
# Validate individual modules (requires Azure CLI with Bicep)
az bicep build --file infra/modules/acr.bicep
az bicep build --file infra/modules/container-apps-env.bicep
az bicep build --file infra/modules/service-bus.bicep
az bicep build --file infra/modules/app-configuration.bicep
az bicep build --file infra/modules/monitor.bicep
az bicep build --file infra/modules/key-vault.bicep
az bicep build --file infra/modules/network.bicep

# Validate main orchestration
az bicep build --file infra/main.bicep
```

### Key Infrastructure Modules

| Module | Purpose | Key Configuration |
|--------|---------|-------------------|
| `acr.bicep` | Container Registry | Standard SKU, RBAC (AcrPull/AcrPush) |
| `container-apps-env.bicep` | ACA Environment | Log Analytics binding, VNet, zone redundancy |
| `service-bus.bicep` | Messaging | Standard tier, 72h retention, dead-letter, sessions |
| `app-configuration.bicep` | Config Management | System config keys, label hierarchy |
| `fabric-workspace.bicep` | Data Storage | OneLake (placeholder — SaaS provisioned separately) |
| `monitor.bicep` | Observability | Log Analytics (90 days) + Application Insights |
| `key-vault.bicep` | Secrets | RBAC auth, soft delete, purge protection |
| `network.bicep` | Network Isolation | VNet, subnets, private DNS, private endpoints |
| `main.bicep` | Orchestration | Composes all modules with Managed Identity |

---

## Step 3: Validate Pydantic Models

```bash
# Install dependencies
pip install pydantic>=2.7.0

# Run model validation
PYTHONPATH=src python -c "
from registry.models.agent import Agent, AgentStatus, is_valid_transition
from registry.models.agent_card import AgentCard, AgentInterface, AgentSkill, AgentCapabilities, SecuritySchemeDefinition
from registry.models.topic import Topic
from registry.models.message_envelope import MessageEnvelope, TaskState, MessageRole
from registry.models.config import ConfigEntry, ConfigAuditEvent, ConfigScope
from registry.models.health import HealthEvent, HealthStatus
from registry.models.api import RegisterAgentRequest, ResourceLimits, ProblemDetails
from uuid import uuid4
from datetime import datetime, timezone

print('All models imported successfully')

# Test lifecycle state machine
assert is_valid_transition(AgentStatus.PENDING, AgentStatus.STARTING)
assert not is_valid_transition(AgentStatus.PENDING, AgentStatus.ACTIVE)
assert is_valid_transition(AgentStatus.ACTIVE, AgentStatus.ERROR)
assert not is_valid_transition(AgentStatus.STOPPED, AgentStatus.ACTIVE)
print('State machine transitions validated')

# Create a sample Agent Card
card = AgentCard(
    protocolVersion='1.0',
    id=str(uuid4()),
    name='Echo Agent',
    version='1.0.0',
    description='AVIS echo agent for testing',
    supportedInterfaces=[
        AgentInterface(type='https', endpoint='https://echo.avis-platform.internal')
    ],
    skills=[
        AgentSkill(id='echo', name='Echo', tags=['messaging', 'echo'])
    ],
    securitySchemes={
        'bearer': SecuritySchemeDefinition(type='http', scheme='bearer', bearerFormat='JWT')
    },
    security=[{'bearer': []}],
    capabilities=AgentCapabilities(pushNotifications=False, streaming=False, stateTransitionHistory=False),
)
print(f'Agent Card created: {card.name} v{card.version}')

# Validate registration request
req = RegisterAgentRequest(
    agentCardUrl='https://echo.avis-platform.internal/.well-known/agent-card.json',
    containerImage='avisacr.azurecr.io/echo:1.0.0',
    managedIdentityClientId=str(uuid4()),
    resourceLimits=ResourceLimits(cpuCores='0.5', memoryMb=512),
)
print(f'Registration request validated: {req.container_image}')

print('\\n=== ALL MODELS VALIDATED ===')
"
```

### Core Models

| Model | File | Description |
|-------|------|-------------|
| `Agent` | `src/registry/models/agent.py` | Agent entity with lifecycle state enum and transition validation |
| `AgentCard` | `src/registry/models/agent_card.py` | Full A2A v1.0 Agent Card (interfaces, skills, capabilities) |
| `Topic` | `src/registry/models/topic.py` | Service Bus topic with name pattern validation |
| `MessageEnvelope` | `src/registry/models/message_envelope.py` | Standard message wrapper with all A2A v1.0 fields |
| `ConfigEntry` | `src/registry/models/config.py` | Hierarchical config with scope enum |
| `HealthEvent` | `src/registry/models/health.py` | Agent health signal for monitoring |
| `RegisterAgentRequest` | `src/registry/models/api.py` | API request/response models (RFC 7807) |

---

## Step 4: Validate Base Agent

```bash
PYTHONPATH=src python -c "
from agent_base.avis_agent import AvisAgent, CircuitBreaker, CircuitState, ProbeStatus
from agent_framework import BaseAgent

# Test circuit breaker
cb = CircuitBreaker(failure_threshold=5, cool_down_seconds=60.0)
assert cb.state == CircuitState.CLOSED
for _ in range(5):
    cb.record_failure()
assert cb.state == CircuitState.OPEN
print(f'Circuit breaker: {cb.state.value} (opens after 5 failures)')

cb.reset()
assert cb.state == CircuitState.CLOSED
print('Circuit breaker: reset to closed')

# Verify AvisAgent extends Microsoft Agent Framework BaseAgent
assert issubclass(AvisAgent, BaseAgent), 'AvisAgent must extend BaseAgent'
print(f'AvisAgent extends BaseAgent: {issubclass(AvisAgent, BaseAgent)}')

# Test agent initialisation (uses Pydantic model fields)
agent = AvisAgent(
    name='echo-agent',
    description='AVIS echo agent for testing',
    agent_id='test-agent-001',
    registry_url='https://registry.avis-platform.internal',
    service_bus_namespace='avis-sb.servicebus.windows.net',
    app_config_endpoint='https://avis-appconfig.azconfig.io',
)
health = agent.get_health()
print(f'Agent health: readiness={health.readiness.value} liveness={health.liveness.value}')
print(f'Uptime: {health.uptime_seconds}s')

print('\\n=== BASE AGENT VALIDATED ===')
"
```

### Base Agent Features

| Feature | Implementation | Description |
|---------|---------------|-------------|
| Framework Base | `avis_agent.py` | Extends `BaseAgent` from Microsoft Agent Framework |
| A2A Calls | `avis_agent.py` | Uses `A2AAgent` from framework for inter-agent communication |
| Health Probes | `avis_agent.py` | Readiness + liveness endpoints for ACA (30s default) |
| Circuit Breaker | `avis_agent.py` | Opens after 5 failures, 60s cool-down (FR-026) |
| Heartbeat Loop | `avis_agent.py` | Configurable interval (default 30s per FR-024) |
| Observability | `observability.py` | Delegates to framework `configure_otel` + structured logging |
| Container | `Dockerfile` | Python 3.11 slim with health check |

---

## Step 5: Validate Lifecycle State Machine

```bash
PYTHONPATH=src python -c "
from registry.models.agent import AgentStatus, is_valid_transition

transitions = [
    ('pending', 'starting', True),
    ('pending', 'rejected', True),
    ('pending', 'active', False),
    ('starting', 'active', True),
    ('starting', 'error', True),
    ('active', 'inactive', True),
    ('active', 'error', True),
    ('active', 'stopped', False),
    ('inactive', 'active', True),
    ('inactive', 'stopped', True),
    ('error', 'active', True),
    ('error', 'stopped', True),
    ('stopped', 'active', False),
    ('rejected', 'starting', False),
]

print('Agent Lifecycle State Machine')
print('=' * 50)
for src, dst, expected in transitions:
    actual = is_valid_transition(AgentStatus(src), AgentStatus(dst))
    status = '✅' if actual == expected else '❌'
    arrow = '→' if actual else '✗'
    print(f'  {status} {src:10s} {arrow} {dst:10s}')

print('\\nAll transitions validated!')
"
```

---

## Phase 2 Summary

### What Was Built

| Category | Tasks | Files Created |
|----------|-------|---------------|
| Bicep IaC | T005–T011b (9 modules + main) | 9 module files + main.bicep |
| Pydantic Models | T012–T018 (7 model files) | 7 model files + __init__.py |
| Base Agent | T019–T021b (3 files) | avis_agent.py, observability.py, Dockerfile |
| **Total** | **19 tasks** | **20 files** |

### What's Next: Phase 3

Phase 3 implements User Story 1 — "Agent Developer Deploys a New Agent". This builds directly on the models and infrastructure created in Phase 2:

- **Registry Services**: Table Storage client, A2A Card Resolver, registration logic
- **Registry API**: FastAPI endpoints (POST/GET/PUT/DELETE agents, heartbeat, card refresh)
- **Registry App**: FastAPI entry point, middleware, Dockerfile
- **Echo Agent**: Reference implementation with A2A Agent Card

See the Phase 3 issue for full task details.
