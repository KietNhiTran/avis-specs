# Microsoft Agent Framework — Deep-Dive Analysis

> A comprehensive guide to quickly learn the architecture, concepts, and usage patterns of the Microsoft Agent Framework.

---

## 1. What Is It?

Microsoft Agent Framework is a **multi-language** (Python + C#/.NET) framework for **building, orchestrating, and deploying AI agents**. It spans the full lifecycle:

| Concern | What the Framework Provides |
|---|---|
| **Build** | `Agent` class, chat clients, tools, middleware, context providers |
| **Orchestrate** | Graph-based workflows, orchestration patterns (sequential, concurrent, handoff, magentic, group chat) |
| **Deploy** | Azure Functions hosting, A2A protocol, AG-UI protocol, Durable Task support |

It positions itself as a successor/unifier drawing lessons from **Semantic Kernel**, **AutoGen**, **OpenAI Agents SDK**, **Google ADK**, and **LangGraph**.

---

## 2. Repository Layout

```
agent-framework/
├── python/                     # Python implementation (pip install agent-framework)
│   ├── packages/               # Monorepo of ~27 sub-packages
│   │   ├── core/               # agent-framework-core (the foundation)
│   │   ├── foundry/            # Microsoft Foundry integration
│   │   ├── openai/             # OpenAI Responses + Chat Completions
│   │   ├── anthropic/          # Claude API
│   │   ├── ollama/             # Local Ollama models
│   │   ├── orchestrations/     # Orchestration patterns (sequential, handoff, magentic, etc.)
│   │   ├── a2a/                # Agent-to-Agent protocol
│   │   ├── ag-ui/              # AG-UI (Agent-User Interaction) protocol
│   │   ├── devui/              # Developer UI for testing/debugging
│   │   ├── lab/                # Experimental features (benchmarks, RL, research)
│   │   └── ...                 # ~15 more provider/integration packages
│   ├── samples/                # Progressive examples (01-get-started → 05-end-to-end)
│   └── tests/                  # Integration tests
│
├── dotnet/                     # .NET implementation (dotnet add package Microsoft.Agents.AI)
│   ├── src/                    # ~30 projects under Microsoft.Agents.AI.*
│   │   ├── Microsoft.Agents.AI/                  # Core: AIAgent, AgentSession, tools, middleware
│   │   ├── Microsoft.Agents.AI.Abstractions/     # Shared abstractions
│   │   ├── Microsoft.Agents.AI.OpenAI/           # OpenAI provider
│   │   ├── Microsoft.Agents.AI.Foundry/          # Microsoft Foundry provider
│   │   ├── Microsoft.Agents.AI.Workflows/        # Graph-based workflow engine
│   │   ├── Microsoft.Agents.AI.Hosting.A2A.AspNetCore/  # A2A hosting
│   │   ├── Microsoft.Agents.AI.Hosting.AGUI.AspNetCore/  # AG-UI hosting
│   │   └── ...
│   ├── samples/                # Mirrors Python sample structure
│   └── tests/
│
├── declarative-agents/         # YAML-based agent & workflow definitions
│   ├── agent-samples/          # Declarative agent definitions (Azure, Foundry, OpenAI, ChatClient)
│   └── workflow-samples/       # YAML workflow definitions (CustomerSupport, DeepResearch, etc.)
│
├── docs/
│   ├── decisions/              # 25+ Architectural Decision Records (ADRs)
│   ├── design/                 # Design documents
│   └── features/               # Feature specifications (durable agents, code_act, etc.)
│
└── schemas/                    # JSON schemas for durable agent state, etc.
```

---

## 3. Core Concepts (Mental Model)

### 3.1 The Agent

The **`Agent`** is the central abstraction. It wraps:
- A **Chat Client** (LLM connection)
- **Instructions** (system prompt)
- **Tools** (functions the LLM can call)
- **Middleware** (intercept/modify request/response pipeline)
- **Context Providers** (inject dynamic context like memory, RAG, user info)

```
┌─────────────────────────────────────────────┐
│                   Agent                      │
│  ┌─────────────┐  ┌─────────────────────┐   │
│  │ Instructions │  │ Context Providers   │   │
│  └─────────────┘  │ (memory, RAG, etc.) │   │
│                    └─────────────────────┘   │
│  ┌─────────────┐  ┌──────────────────┐      │
│  │    Tools     │  │   Middleware      │      │
│  │ (@tool deco) │  │ (logging, auth)  │      │
│  └─────────────┘  └──────────────────┘      │
│  ┌──────────────────────────────────────┐   │
│  │          Chat Client                  │   │
│  │  (OpenAI / Foundry / Anthropic / ...) │   │
│  └──────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
```

### 3.2 Chat Client

A **Chat Client** is the LLM connection layer. The protocol is `SupportsChatGetResponse` (Python) / `IChatClient` (.NET). Built-in implementations:

| Client | Package | What It Talks To |
|---|---|---|
| `OpenAIChatClient` | core (built-in) | OpenAI Responses API |
| `OpenAIChatCompletionClient` | core (built-in) | OpenAI Chat Completions API |
| `FoundryChatClient` | foundry | Azure AI Foundry endpoints |
| `AnthropicChatClient` | anthropic | Claude API |
| `OllamaChatClient` | ollama | Local Ollama models |
| `BedrockChatClient` | bedrock | AWS Bedrock |
| `GeminiChatClient` | gemini | Google Gemini |

### 3.3 Tools

Tools let the LLM call your code. The `@tool` decorator is the simplest way:

```python
from agent_framework import tool
from typing import Annotated

@tool(approval_mode="always_require")  # or "never_require" for dev
def get_weather(location: Annotated[str, "City name"]) -> str:
    """Get weather for a location."""
    return f"Sunny in {location}"
```

Key tool concepts:
- **FunctionTool** — wraps a Python function, auto-generates JSON schema from type hints
- **Approval modes** — `always_require` (production, asks user), `never_require` (dev)
- **MCP tools** — Model Context Protocol support for external tool servers
- **Hosted tools** — Provider-specific tools (e.g., Foundry code interpreter, web search)

### 3.4 Middleware

Three middleware layers intercept different stages:

| Layer | Intercepts | Use Case |
|---|---|---|
| `AgentMiddleware` | `agent.run()` calls | Logging, auth, rate limiting |
| `ChatMiddleware` | `client.get_response()` | Caching, token tracking |
| `FunctionMiddleware` | Tool invocations | Audit, sandboxing |

Each receives a context object and a `call_next` delegate:

```python
class LoggingMiddleware(AgentMiddleware):
    async def process(self, context: AgentContext, call_next) -> None:
        print(f"Input: {context.messages}")
        await call_next()
        print(f"Output: {context.result}")
```

### 3.5 Sessions & Memory

- **`AgentSession`** — maintains conversation state across turns (history, metadata)
- **`ContextProvider`** — abstract hook with `before_run()` and `after_run()` for injecting dynamic context
- **`HistoryProvider`** — pluggable storage for conversation history (in-memory, file, Cosmos DB, Redis)
- **Session state** — key-value store persisted across turns (e.g., remembering user preferences)

### 3.6 Skills

A **Skill** bundles instructions, resources (static content or dynamic functions), and scripts into a reusable unit. Skills follow **progressive disclosure**: advertise → load → read resources / run scripts.

---

## 4. Workflows & Orchestration

This is where the framework truly shines — connecting agents and functions into complex pipelines.

### 4.1 Two Workflow APIs

| API | Style | Best For |
|---|---|---|
| **Functional** (`@workflow`) | Plain Python async functions | Simple pipelines, rapid prototyping |
| **Graph** (`WorkflowBuilder`) | Explicit nodes + edges | Complex topologies, checkpointing, fan-out/fan-in |

#### Functional Workflow (simple)

```python
@workflow
async def pipeline(topic: str) -> str:
    poem = (await writer.run(f"Write about: {topic}")).text
    review = (await reviewer.run(f"Review: {poem}")).text
    return f"{poem}\n\nReview: {review}"

result = await pipeline.run("cats")
```

#### Graph Workflow (powerful)

```python
upper = UpperCase(id="upper")
workflow = (WorkflowBuilder(start_executor=upper)
    .add_edge(upper, reverse_text)
    .build())
events = await workflow.run("hello")
```

### 4.2 Built-in Orchestration Patterns

The `orchestrations` package provides pre-built multi-agent patterns:

| Pattern | Class | What It Does |
|---|---|---|
| **Sequential** | `SequentialBuilder` | Chain agents A → B → C, shared conversation flows through |
| **Concurrent** | `ConcurrentBuilder` | Fan-out to multiple agents in parallel, aggregate results |
| **Handoff** | `HandoffBuilder` | Mesh topology — agents transfer control to each other based on conversation |
| **Group Chat** | `GroupChatBuilder` | Multi-agent conversation with a selector/manager choosing who speaks next |
| **Magentic** | `MagenticBuilder` | AutoGen-style orchestration with planner, manager, and specialist agents |

#### Handoff Example

```python
# Triage agent routes to specialists
workflow = (HandoffBuilder()
    .add_participant(triage_agent)          # Frontline dispatcher
    .add_participant(refund_agent)          # Handles refunds
    .add_participant(order_agent)           # Checks order status
    .build())
```

### 4.3 Workflow Features

- **Streaming** — `async for event in workflow.run(..., stream=True)`
- **Checkpointing** — Save/restore workflow state for time-travel debugging
- **Human-in-the-loop** — Pause for user approval before tool execution
- **Superstep-based execution** — Deterministic execution model for the graph engine

### 4.4 Declarative Workflows (YAML)

Define entire multi-agent workflows in YAML — no code required:

```yaml
kind: Workflow
trigger:
  kind: OnConversationStart
  actions:
    - kind: InvokeAzureAgent
      agent: { name: SelfServiceAgent }
      input:
        externalLoop:
          when: "=Not(Local.IsResolved)"
    - kind: ConditionGroup
      conditions:
        - condition: "=Local.IsResolved"
          actions:
            - kind: GotoAction
              actionId: all_done
```

---

## 5. Provider & Protocol Ecosystem

### 5.1 LLM Providers

| Provider | Python Package | .NET Package | Status |
|---|---|---|---|
| OpenAI | built-in (`core`) | `Microsoft.Agents.AI.OpenAI` | Released |
| Azure AI Foundry | `agent-framework-foundry` | `Microsoft.Agents.AI.Foundry` | Released |
| Anthropic Claude | `agent-framework-anthropic` | `Microsoft.Agents.AI.Anthropic` | Beta |
| AWS Bedrock | `agent-framework-bedrock` | — | Beta |
| Google Gemini | `agent-framework-gemini` | — | Alpha |
| Ollama (local) | `agent-framework-ollama` | — | Beta |
| Claude Agent SDK | `agent-framework-claude` | — | Beta |
| Foundry Local | `agent-framework-foundry-local` | — | Beta |

### 5.2 Communication Protocols

| Protocol | Purpose | Support |
|---|---|---|
| **A2A** (Agent-to-Agent) | Agents calling other agents over HTTP | Python + .NET |
| **AG-UI** (Agent-User Interaction) | Streaming agent↔frontend communication via SSE | Python + .NET |
| **MCP** (Model Context Protocol) | External tool servers | Python + .NET |

### 5.3 Storage & Memory Integrations

| Integration | Package | Purpose |
|---|---|---|
| Azure Cosmos DB | `azure-cosmos` / `CosmosNoSql` | Conversation history persistence |
| Redis | `redis` | Session storage |
| Azure AI Search | `azure-ai-search` | RAG context provider |
| Mem0 | `mem0` | Long-term memory |

---

## 6. Hosting & Deployment

| Hosting Option | Python | .NET | Description |
|---|---|---|---|
| **Azure Functions** | `AgentFunctionApp` | `Hosting.AzureFunctions` | Serverless HTTP endpoints for agents |
| **A2A Server** | `a2a` package | `Hosting.A2A.AspNetCore` | Agent-to-Agent protocol server |
| **AG-UI Server** | `ag-ui` package | `Hosting.AGUI.AspNetCore` | Agent-to-UI SSE streaming server |
| **Durable Task** | `durabletask` | `DurableTask` | Long-running, fault-tolerant agent processes |
| **Foundry Hosted** | `foundry_hosting` | `Foundry.Hosting` | Deploy to Azure AI Foundry |

### Python Azure Functions Example

```python
from agent_framework.azure import AgentFunctionApp

app = AgentFunctionApp(agents=[my_agent], enable_health_check=True)
# Start with: func start
# Call: POST /api/agents/MyAgent/run
```

---

## 7. Observability — Deep Dive

The Agent Framework provides **first-class OpenTelemetry integration** following the [GenAI Semantic Conventions v1.37 (experimental)](https://opentelemetry.io/docs/specs/semconv/gen-ai/). The implementation is opt-in — no telemetry overhead when disabled — and covers traces, metrics, and structured logging across both Python and .NET.

### 7.1 Architecture Overview

Observability is implemented through **three distinct telemetry layers** that can be composed independently:

| Layer | Python Class | .NET Class | What It Traces |
|---|---|---|---|
| **Agent-level** | `AgentTelemetryLayer` (mixin) | `OpenTelemetryAgent` (wrapper) | `invoke_agent` spans, agent identity, accumulated token usage |
| **Chat-client-level** | `ChatTelemetryLayer` (mixin) | `OpenTelemetryChatClient` (M.E.AI built-in) | `chat` completion spans, model params, per-call token usage |
| **Embedding-level** | `EmbeddingTelemetryLayer` (mixin) | N/A | `embeddings` spans, input token counts |
| **Workflow-level** | N/A | `WorkflowTelemetryContext` | Build, session, invoke, executor, edge-group, message-send spans |

**Design Decision (ADR 0003):** The .NET side chose the "OpenTelemetryAgent Wrapper Pattern" — a `DelegatingAIAgent` that wraps any `AIAgent` with telemetry, exactly mirroring how `OpenTelemetryChatClient` wraps `IChatClient` in Microsoft.Extensions.AI. This was preferred over embedding telemetry directly in core classes (violates SRP) or AOP (framework dependency, inconsistent with M.E.AI patterns).

### 7.2 What Gets Traced

#### Agent Invocations (`invoke_agent`)
Every `agent.run()` call produces a parent span containing:
- **Agent identity:** `gen_ai.agent.id`, `gen_ai.agent.name`, `gen_ai.agent.description`
- **Operation:** `gen_ai.operation.name = "invoke_agent"`
- **Provider:** `gen_ai.provider.name` (e.g., `"azure_openai"`, `"foundry"`)
- **Thread/conversation:** `gen_ai.conversation.id` (from session)
- **Token usage:** Accumulated `gen_ai.usage.input_tokens` / `output_tokens` from all inner chat completions
- **Finish reason:** `gen_ai.response.finish_reasons`
- **Error info:** `error.type` + span status on exceptions

#### Chat Completions (`chat`)
Each LLM call within an agent invocation creates a child span:
- Model request parameters: `gen_ai.request.model`, `temperature`, `top_p`, `max_tokens`, `stop_sequences`, `frequency_penalty`, `presence_penalty`
- Response: `gen_ai.response.model`, `gen_ai.response.id`, finish reasons
- Token usage (per-call): input tokens, output tokens

#### Tool/Function Calls (`execute_tool`)
Each tool invocation creates a span:
- `gen_ai.tool.name`, `gen_ai.tool.call.id`, `gen_ai.tool.type = "function"`
- `gen_ai.tool.description` (if defined)
- When sensitive data is enabled: `gen_ai.tool.call.arguments`, `gen_ai.tool.call.result`

#### Workflow Spans (.NET only)
Workflow telemetry creates a hierarchy of activities:
- `workflow.build` — Graph construction/validation
- `workflow.session` — Lifetime of a workflow execution
- `workflow.invoke` — Single input-to-halt cycle
- `executor.process {executorId}` — Individual executor runs (with input/output when sensitive data enabled)
- `edge_group.process` — Edge group routing
- `message.send` — Message passing between executors (with `source_id`, `target_id`)

#### Sensitive Data (Messages & Content)
When sensitive data is enabled, full message content is logged as span events:
- `gen_ai.system.message`, `gen_ai.user.message`, `gen_ai.assistant.message`, `gen_ai.tool.message`
- System instructions (`gen_ai.system_instructions`)
- Tool definitions (`gen_ai.tool.definitions`)

### 7.3 Metrics

Two histogram metrics are recorded at both agent and chat-client levels:

| Metric | Unit | Description | Bucket Boundaries |
|---|---|---|---|
| `gen_ai.client.operation.duration` | seconds | Duration of LLM/agent operations | 0.01, 0.02, 0.04 … 81.92 (14 buckets, exponential) |
| `gen_ai.client.token.usage` | tokens | Token counts (tagged `input`/`output`) | 1, 4, 16 … 67M (14 buckets, exponential) |

Additional custom metrics can be added. The .NET sample demonstrates:
- `agent_interactions_total` — Counter for total agent interactions
- `agent_response_time_seconds` — Histogram for response time

Python also records:
- `agent_framework.function.invocation.duration` — Function tool execution duration

### 7.4 Python Setup

#### Quick Start (Recommended)
```python
from agent_framework.observability import configure_otel_providers

# One-liner: enables instrumentation + auto-configures providers from env vars
configure_otel_providers(enable_sensitive_data=True)
```

This single call:
1. Sets `OBSERVABILITY_SETTINGS.enable_instrumentation = True`
2. Reads `OTEL_EXPORTER_OTLP_ENDPOINT` and related env vars to create OTLP exporters
3. Configures `TracerProvider`, `MeterProvider`, and `LoggerProvider` with those exporters
4. Optionally adds console exporters (`ENABLE_CONSOLE_EXPORTERS=true`)
5. Optionally connects to VS Code AI Toolkit (`VS_CODE_EXTENSION_PORT`)

#### Environment Variables
```bash
# Core OTLP configuration
OTEL_EXPORTER_OTLP_ENDPOINT="http://localhost:4317"   # Aspire Dashboard, Jaeger, etc.
OTEL_EXPORTER_OTLP_PROTOCOL="grpc"                    # or "http/protobuf"

# Per-signal endpoint overrides
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT="..."
OTEL_EXPORTER_OTLP_METRICS_ENDPOINT="..."
OTEL_EXPORTER_OTLP_LOGS_ENDPOINT="..."

# Service identity
OTEL_SERVICE_NAME="my-agent-app"
OTEL_SERVICE_VERSION="1.0.0"
OTEL_RESOURCE_ATTRIBUTES="deployment.environment=dev"

# Agent Framework-specific
ENABLE_INSTRUMENTATION=true          # Auto-enable without calling configure_otel_providers
ENABLE_SENSITIVE_DATA=true           # ⚠️ Dev/test only — logs full prompts & responses
ENABLE_CONSOLE_EXPORTERS=true        # Debug: print traces to stdout
VS_CODE_EXTENSION_PORT=4317          # Connect to AI Toolkit extension
```

#### Two-Step Setup (BYO Providers)
If you already have providers configured (e.g., via Azure Monitor SDK):
```python
from agent_framework.observability import enable_instrumentation
from azure.monitor.opentelemetry import configure_azure_monitor

configure_azure_monitor(connection_string="InstrumentationKey=...")
enable_instrumentation(enable_sensitive_data=True)
```

#### Custom Parent Spans for Scenario Grouping
```python
from agent_framework.observability import get_tracer
from opentelemetry.trace import SpanKind

with get_tracer().start_as_current_span("Scenario: Customer Support", kind=SpanKind.CLIENT) as span:
    # All agent calls within this block are grouped under one trace
    response = await agent.run("Help me reset my password", session=session)
```

### 7.5 .NET Setup

#### Agent-Level Telemetry
```csharp
// Create agent with telemetry wrapper via builder pattern
var agent = new ChatClientAgent(chatClient, name: "MyAgent", instructions: "...")
    .AsBuilder()
    .UseOpenTelemetry(sourceName: "MyApp", configure: cfg => cfg.EnableSensitiveData = true)
    .Build();
```

#### Chat-Client-Level Telemetry
```csharp
// Also instrument the underlying chat client
using var chatClient = new AzureOpenAIClient(endpoint, credential)
    .GetChatClient(model)
    .AsIChatClient()
    .AsBuilder()
    .UseFunctionInvocation()
    .UseOpenTelemetry(sourceName: "MyApp", configure: cfg => cfg.EnableSensitiveData = true)
    .Build();
```

**Best practice:** Enable telemetry at **both** chat-client and agent levels to get the full span hierarchy (invoke_agent → chat → tool calls).

#### Provider Configuration (TracerProvider + MeterProvider + LoggerProvider)
```csharp
var otlpEndpoint = Environment.GetEnvironmentVariable("OTEL_EXPORTER_OTLP_ENDPOINT")
    ?? "http://localhost:4317";

using var tracerProvider = Sdk.CreateTracerProviderBuilder()
    .AddService("MyService", serviceVersion: "1.0.0")
    .AddSource("MyApp")                       // Custom activity source
    .AddHttpClientInstrumentation()            // Capture HTTP calls
    .AddOtlpExporter(o => o.Endpoint = new Uri(otlpEndpoint))
    .AddAzureMonitorTraceExporter(o => o.ConnectionString = appInsightsConnStr) // Optional
    .Build();

using var meterProvider = Sdk.CreateMeterProviderBuilder()
    .AddService("MyService")
    .AddMeter("MyApp")
    .AddOtlpExporter(o => o.Endpoint = new Uri(otlpEndpoint))
    .Build();

// Logging via DI
services.AddLogging(b => b.AddOpenTelemetry(o => {
    o.AddOtlpExporter(opt => opt.Endpoint = new Uri(otlpEndpoint));
    o.IncludeScopes = true;
    o.IncludeFormattedMessage = true;
}));
```

#### Workflow Telemetry (.NET)
```csharp
var workflow = new WorkflowBuilder(executor1)
    .AddEdge(executor1, executor2)
    .WithOpenTelemetry(
        configure: cfg => cfg.EnableSensitiveData = true,
        activitySource: myActivitySource)  // Optional: use custom ActivitySource
    .Build();
```

Granular control via `WorkflowTelemetryOptions`:
- `DisableWorkflowBuild` — Skip build-phase spans
- `DisableWorkflowRun` — Skip session/invoke spans
- `DisableExecutorProcess` — Skip executor spans
- `DisableEdgeGroupProcess` — Skip edge routing spans
- `DisableMessageSend` — Skip message-passing spans
- `EnableSensitiveData` — Include executor inputs/outputs and message payloads

**Important:** Add `.AddSource("Microsoft.Agents.AI.Workflows*")` to your TracerProvider if not using a custom `activitySource`.

### 7.6 Sensitive Data Control

| Setting | Python | .NET |
|---|---|---|
| **Enable** (programmatic) | `configure_otel_providers(enable_sensitive_data=True)` | `.UseOpenTelemetry(configure: cfg => cfg.EnableSensitiveData = true)` |
| **Enable** (env var) | `ENABLE_SENSITIVE_DATA=true` | `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true` |
| **Default** | `False` | `False` |

**Security considerations:**
- When enabled, **full prompt text, LLM responses, function arguments, and function results** are emitted as telemetry events
- May contain PII or other sensitive information
- **Only enable in dev/test environments** with appropriate access controls
- Ensure your telemetry backend has proper data retention policies

### 7.7 Semantic Conventions (`OtelAttr` Enum)

Python defines the full set of GenAI semantic convention attributes in the `OtelAttr` enum ([observability.py](python/packages/core/agent_framework/observability.py)). Key categories:

| Category | Example Attributes |
|---|---|
| **Operation** | `gen_ai.operation.name` (`chat`, `invoke_agent`, `execute_tool`, `embeddings`) |
| **Provider** | `gen_ai.provider.name`, `server.address`, `server.port` |
| **Request** | `gen_ai.request.model`, `.temperature`, `.top_p`, `.max_tokens`, `.stop_sequences` |
| **Response** | `gen_ai.response.model`, `.id`, `.finish_reasons` |
| **Usage** | `gen_ai.usage.input_tokens`, `.output_tokens` |
| **Agent** | `gen_ai.agent.id`, `.name`, `.description`, `gen_ai.conversation.id` |
| **Tool** | `gen_ai.tool.name`, `.call.id`, `.type`, `.description`, `.call.arguments`, `.call.result` |
| **Workflow** | `workflow.id`, `.name`, `executor.id`, `.type`, `edge_group.id`, `message.source_id` |

### 7.8 Supported Backends

| Backend | Protocol | Notes |
|---|---|---|
| **Aspire Dashboard** | OTLP/gRPC (`:4317`) | Recommended for local dev; rich trace + metrics UI |
| **Jaeger** | OTLP/gRPC or HTTP | Open-source distributed tracing |
| **Azure Monitor / Application Insights** | Azure Monitor exporter | Production-grade; .NET uses `AddAzureMonitorTraceExporter()` |
| **Console** | stdout | Quick debugging; `ENABLE_CONSOLE_EXPORTERS=true` (Python) or `AddConsoleExporter()` (.NET) |
| **Any OTLP-compatible** | gRPC/HTTP | Grafana Tempo, Honeycomb, Datadog, New Relic, etc. |

### 7.9 Best Practices

1. **Instrument both layers** — In .NET, call `.UseOpenTelemetry()` on both the `IChatClient` builder *and* the `AIAgent` builder. In Python, the `AgentTelemetryLayer` and `ChatTelemetryLayer` are automatically composed via MRO when using framework-provided clients.

2. **Use custom parent spans** — Group related agent calls under a scenario span (`get_tracer().start_as_current_span("Scenario: ...")`) to correlate multi-turn conversations in your trace viewer.

3. **Keep sensitive data off in production** — Default to `false`; only enable in dev/test. Token counts, durations, and error types are always captured without sensitive data.

4. **Add custom metrics** — Use `get_meter()` (Python) or `new Meter(sourceName)` (.NET) for application-specific counters/histograms (e.g., user satisfaction scores, retry counts).

5. **Use metric views in Python** — Call `create_metric_views()` to get default views that filter to `agent_framework*` and `gen_ai*` prefixed metrics, dropping unrelated noise.

6. **Leverage VS Code AI Toolkit** — Set `VS_CODE_EXTENSION_PORT` to stream traces directly to the AI Toolkit or Azure AI Foundry VS Code extensions for in-editor debugging.

7. **Workflow granularity** — Use `WorkflowTelemetryOptions` to selectively disable verbose span types (e.g., edge groups, message sends) in production while keeping executor and run-level spans.

### 7.10 Key Observability Samples

| Sample | Path | What It Demonstrates |
|---|---|---|
| Python Agent Observability | [python/samples/02-agents/observability/](python/samples/02-agents/observability/) | `configure_otel_providers()`, custom parent spans, streaming with telemetry |
| .NET Agent + Aspire | [dotnet/samples/02-agents/AgentOpenTelemetry/](dotnet/samples/02-agents/AgentOpenTelemetry/) | Full TracerProvider/MeterProvider/LoggerProvider setup, custom metrics, Azure Monitor |
| .NET Workflow + Aspire | [dotnet/samples/03-workflows/Observability/AspireDashboard/](dotnet/samples/03-workflows/Observability/AspireDashboard/) | `WithOpenTelemetry()` on workflow builder, custom ActivitySource |
| .NET Workflow + App Insights | [dotnet/samples/03-workflows/Observability/ApplicationInsights/](dotnet/samples/03-workflows/Observability/ApplicationInsights/) | Azure Monitor exporter with workflow telemetry |

### 7.11 Trace Hierarchy Visualization

A typical trace for an agent interaction looks like:

```
[invoke_agent WeatherAgent]                        ← AgentTelemetryLayer / OpenTelemetryAgent
  ├─ [chat gpt-4o-mini]                            ← ChatTelemetryLayer / OpenTelemetryChatClient
  │    (model params, token usage, finish reason)
  ├─ [execute_tool get_weather]                    ← Function tool span
  │    (tool name, call id, arguments, result)
  └─ [chat gpt-4o-mini]                            ← Second LLM call after tool result
       (model params, token usage, finish reason)
```

For workflows:
```
[workflow.session]
  └─ [workflow.invoke]
       ├─ [executor.process uppercase]
       │    ├─ [edge_group.process]
       │    └─ [message.send]
       └─ [executor.process reverse]
```

---

## 8. Key Design Decisions (from ADRs)

| ADR | Decision | Rationale |
|---|---|---|
| **0001** — Agent Run Response | Separate Primary (result) vs Secondary (progress) output; simple `run()` returns just the result | Easy getting-started experience; streaming returns both |
| **0002** — Agent Tools | Provider-specific `AITool`-derived types in provider packages | Consistent with `Microsoft.Extensions.AI` abstractions |
| **0007** — Filtering Middleware | Three-layer middleware (agent, chat, function) | Fine-grained interception at each pipeline stage |
| **0010** — AG-UI Support | Internal event types with framework-native abstractions | Protects consumers from protocol churn |
| **0015** — Agent Run Context | `SessionContext` carries state through the pipeline | Enables context providers, middleware, and session state |

---

## 9. Learning Path — Recommended Order

### Phase 1: Hello World (30 min)
1. `python/samples/01-get-started/01_hello_agent.py` — Simplest agent
2. `python/samples/01-get-started/02_add_tools.py` — Add a function tool
3. `python/samples/01-get-started/03_multi_turn.py` — Multi-turn with sessions

### Phase 2: Core Concepts (1-2 hours)
4. `python/samples/01-get-started/04_memory.py` — Context providers & session state
5. `python/samples/02-agents/middleware/` — Middleware pipeline
6. `python/samples/02-agents/tools/` — Advanced tool patterns (approval, MCP)
7. `python/samples/02-agents/providers/` — Swap LLM providers

### Phase 3: Workflows (2-3 hours)
8. `python/samples/01-get-started/06_functional_workflow_basics.py` — Functional workflow
9. `python/samples/01-get-started/07_first_graph_workflow.py` — Graph workflow
10. `python/samples/03-workflows/orchestrations/sequential_agents.py` — Sequential
11. `python/samples/03-workflows/orchestrations/handoff_simple.py` — Handoff
12. `python/samples/03-workflows/orchestrations/magentic.py` — Magentic (multi-agent)

### Phase 4: Production (2-3 hours)
13. `python/samples/01-get-started/08_host_your_agent.py` — Azure Functions hosting
14. `python/samples/04-hosting/a2a/` — A2A protocol
15. `python/samples/02-agents/observability/` — OpenTelemetry
16. `python/samples/03-workflows/checkpoint/` — Checkpointing & time-travel

### Phase 5: Advanced
17. `declarative-agents/workflow-samples/` — YAML-based declarative workflows
18. `docs/decisions/` — Read ADRs for deep architectural understanding
19. `python/packages/lab/` — Experimental features

---

## 10. Quick-Start Cheat Sheet

### Install

```bash
# Python — everything
pip install agent-framework

# Python — just core + foundry
pip install agent-framework-core agent-framework-foundry

# .NET
dotnet add package Microsoft.Agents.AI
dotnet add package Microsoft.Agents.AI.Foundry
```

### Minimal Agent (Python)

```python
import asyncio
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential

async def main():
    agent = Agent(
        client=FoundryChatClient(credential=AzureCliCredential()),
        name="MyAgent",
        instructions="You are helpful.",
    )
    print(await agent.run("Hello!"))

asyncio.run(main())
```

### Minimal Agent (.NET)

```csharp
var agent = new AIProjectClient(new Uri(endpoint), new DefaultAzureCredential())
    .AsAIAgent(model: "gpt-4o", name: "MyAgent", instructions: "You are helpful.");
Console.WriteLine(await agent.RunAsync("Hello!"));
```

### Agent + Tool (Python)

```python
@tool(approval_mode="never_require")
def search(query: str) -> str:
    """Search the web."""
    return f"Results for: {query}"

agent = Agent(client=client, tools=[search], instructions="Use search to answer.")
```

### Agent + Middleware (Python)

```python
agent = Agent(client=client, middleware=[LoggingMiddleware()])
```

### Multi-turn Session (Python)

```python
session = agent.create_session()
await agent.run("My name is Alice.", session=session)
await agent.run("What's my name?", session=session)  # Remembers!
```

### Functional Workflow (Python)

```python
@workflow
async def my_pipeline(input: str) -> str:
    step1 = await agent_a.run(input)
    return (await agent_b.run(step1.text)).text

result = await my_pipeline.run("start")
```

---

## 11. Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                        USER / APPLICATION                         │
│  (CLI, Web App, Azure Functions, A2A Client, AG-UI Frontend)     │
└──────────────────────┬───────────────────────────────────────────┘
                       │
          ┌────────────▼─────────────┐
          │    Hosting / Protocol     │
          │  (Azure Functions, A2A,   │
          │   AG-UI, Durable Task)    │
          └────────────┬─────────────┘
                       │
          ┌────────────▼─────────────┐
          │   Workflow / Orchestrator  │
          │  (Sequential, Concurrent,  │
          │   Handoff, Magentic,       │
          │   Graph, Functional)       │
          └────────────┬─────────────┘
                       │
          ┌────────────▼─────────────┐
          │         Agent(s)          │
          │  ┌─────────────────────┐  │
          │  │  Agent Middleware    │  │
          │  ├─────────────────────┤  │
          │  │  Context Providers   │  │
          │  │  (Memory, RAG, etc.) │  │
          │  ├─────────────────────┤  │
          │  │  Session / History   │  │
          │  └────────┬────────────┘  │
          └───────────┼───────────────┘
                      │
          ┌───────────▼───────────────┐
          │       Chat Client          │
          │  ┌─────────────────────┐   │
          │  │  Chat Middleware     │   │
          │  ├─────────────────────┤   │
          │  │  Function Invoking   │   │
          │  │  (Tool Execution)    │   │
          │  └────────┬────────────┘   │
          └───────────┼────────────────┘
                      │
          ┌───────────▼───────────────┐
          │      LLM Provider          │
          │  (OpenAI / Foundry /       │
          │   Anthropic / Ollama /     │
          │   Bedrock / Gemini)        │
          └────────────────────────────┘
```

---

## 12. Comparison with Other Frameworks

| Feature | Agent Framework | Semantic Kernel | AutoGen | LangGraph | OpenAI Agents SDK |
|---|---|---|---|---|---|
| Multi-language | Python + .NET | Python + .NET + Java | Python + .NET | Python + JS | Python |
| Graph workflows | Yes (built-in) | No (plugins) | Yes (via teams) | Yes (core) | No |
| Declarative YAML agents | Yes | No | No | No | No |
| Built-in orchestrations | 5 patterns | No | GroupChat, Swarm | Custom graphs | Handoff only |
| A2A protocol | Yes | No | No | No | No |
| AG-UI protocol | Yes | No | No | Yes | No |
| MCP support | Yes | Yes | No | No | No |
| OpenTelemetry | Built-in | Built-in | Partial | Partial | No |
| Middleware pipeline | 3 layers | Filters | No | No | No |
| Durable execution | Yes | No | No | Yes (LangGraph Cloud) | No |
| DevUI | Yes | No | AutoGen Studio | LangGraph Studio | No |

---

## 13. Glossary

| Term | Meaning |
|---|---|
| **Agent** | An LLM-backed entity with instructions, tools, and middleware |
| **Chat Client** | Connection to an LLM provider (OpenAI, Foundry, etc.) |
| **Tool** | A function the LLM can call (decorated with `@tool`) |
| **Middleware** | Interceptor in the agent/chat/function pipeline |
| **Context Provider** | Injects dynamic context (memory, RAG) before each agent run |
| **Session** | Conversation state persisted across turns |
| **Workflow** | A pipeline connecting agents and functions with data flow |
| **Executor** | A node in a graph workflow that processes messages |
| **Orchestrator** | A pre-built multi-agent pattern (sequential, handoff, etc.) |
| **A2A** | Agent-to-Agent protocol for inter-agent HTTP communication |
| **AG-UI** | Agent-User Interaction protocol for streaming UI updates |
| **MCP** | Model Context Protocol for external tool servers |
| **ADR** | Architectural Decision Record documenting design choices |
| **Foundry** | Azure AI Foundry — Microsoft's AI project platform |
| **DevUI** | Interactive developer UI for testing agents and workflows |

---

## 14. Azure OpenAI Client vs Foundry Client

Both clients connect to Azure-hosted models, but they differ in scope and capabilities:

| Aspect | Azure OpenAI (`OpenAIChatClient` / `AzureOpenAIChatClient`) | Foundry (`FoundryChatClient` / `FoundryAgent`) |
|---|---|---|
| **What it talks to** | A single Azure OpenAI resource endpoint | An Azure AI Foundry **project** endpoint |
| **Auth** | API key or Entra ID to the OpenAI resource | Entra ID to the Foundry project |
| **Model access** | Only models deployed on that OpenAI resource | Any model in the Foundry model catalog (OpenAI, Mistral, Cohere, Llama, etc.) |
| **Hosted tools** | None (tools are client-side only) | `file_search`, `code_interpreter`, `web_search`, `image_generation`, `bing_grounding`, MCP servers, toolboxes |
| **RAG** | Client-side only (you manage retrieval) | Both client-side ContextProviders AND server-side `file_search` with vector stores |
| **Memory** | None built-in | `FoundryMemoryProvider` for persistent semantic memory |
| **Agent versioning** | N/A | `AgentAdministrationClient` for server-side agent CRUD |
| **Evals** | N/A | `FoundryEvals` / `evaluate_traces()` for built-in evaluation |
| **API protocol** | Chat Completions API | Responses API (richer: citations, hosted tool outputs, streaming events) |
| **Multi-model** | No (locked to one deployment) | Yes (Foundry project can route to many models) |

### When to use which

- **Azure OpenAI Client**: Simple setups, direct OpenAI model access, no Foundry dependency, maximum control over retrieval and tool execution.
- **Foundry Client**: Production agents needing hosted tools (code interpreter, file search, web search), server-side vector stores, memory, evaluation, agent versioning, or access to non-OpenAI models through Foundry.

### Python example — same Agent, different clients

```python
# Azure OpenAI
from agent_framework.openai import OpenAIChatClient

agent = Agent(
    client=OpenAIChatClient(azure_endpoint=endpoint, model="gpt-4o", credential=cred),
    instructions="...", tools=[my_tool],
)

# Foundry
from agent_framework.foundry import FoundryChatClient

agent = Agent(
    client=FoundryChatClient(project_endpoint=endpoint, model="gpt-4o", credential=cred),
    instructions="...", tools=[my_tool],
)
```

### .NET example

```csharp
// Azure OpenAI
AIAgent agent = new AzureOpenAIClient(new Uri(endpoint), credential)
    .GetChatClient("gpt-4o")
    .AsAIAgent(new ChatClientAgentOptions { ... });

// Foundry
AIAgent agent = new AIProjectClient(new Uri(endpoint), credential)
    .AsAIAgent("gpt-4o", instructions: "...", tools: [...]);
```

---

## 15. RAG Patterns & Foundry IQ

The framework provides **five RAG approaches** at different abstraction levels:

### 15.1 AzureAISearchContextProvider — Semantic Mode (client-side)

Fast hybrid search (vector + keyword) with semantic ranking against an Azure AI Search index.

```python
from agent_framework.azure import AzureAISearchContextProvider

search_provider = AzureAISearchContextProvider(
    endpoint=search_endpoint,
    index_name=index_name,
    mode="semantic",
    top_k=3,
    embedding_function=embedding_client,  # optional, enables vector search
)

agent = Agent(
    client=FoundryChatClient(...),
    context_providers=[search_provider],
)
```

**Best for:** straightforward Q&A, latency-sensitive scenarios.

### 15.2 AzureAISearchContextProvider — Agentic Mode (= Foundry IQ)

Uses Azure AI Search **Knowledge Bases** for multi-hop reasoning and query planning. This **is** Foundry IQ — the sample links to the [Foundry IQ blog post](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/foundry-iq-boost-response-relevance-by-36-with-agentic-retrieval/4470720) claiming a **36% relevance boost**.

```python
search_provider = AzureAISearchContextProvider(
    endpoint=search_endpoint,
    mode="agentic",
    knowledge_base_name="my-kb",              # existing KB
    knowledge_base_output_mode="extractive_data",  # or "answer_synthesis"
    retrieval_reasoning_effort="minimal",          # "minimal", "medium", "low"
)
```

You can reference an **existing Knowledge Base** or **auto-create one** from a search index:

```python
search_provider = AzureAISearchContextProvider(
    endpoint=search_endpoint,
    mode="agentic",
    index_name="my-index",                         # auto-create KB from this index
    azure_openai_resource_url="https://myoai.openai.azure.com",
    model_deployment_name="gpt-4o",
)
```

**Best for:** complex queries across multiple documents, highest accuracy.

### 15.3 Foundry Service-Side RAG (FileSearchTool + Vector Stores)

Let the Foundry service handle retrieval entirely — upload files, create vector stores, attach a `file_search` tool.

```csharp
// .NET: Upload file → create vector store → attach tool
FileSearchTool fileSearchTool = new([vectorStore.Id]);

var agentVersion = await aiProjectClient.AgentAdministrationClient
    .CreateAgentVersionAsync("AskContoso",
        new ProjectsAgentVersionCreationOptions(
            new DeclarativeAgentDefinition(model: "gpt-4o")
            {
                Instructions = "Answer using provided context...",
                Tools = { fileSearchTool }
            }));
FoundryAgent agent = aiProjectClient.AsAIAgent(agentVersion);
```

**Best for:** zero retrieval code, Foundry manages chunking and vector stores.

### 15.4 TextSearchProvider (custom search backend)

A generic provider accepting any async search callback — plug in Elasticsearch, Cosmos DB, SQL, etc.

```csharp
// .NET
AIAgent agent = client.AsAIAgent(new ChatClientAgentOptions
{
    AIContextProviders = [new TextSearchProvider(MySearchAsync, options)]
});
```

**Best for:** existing search infrastructure, non-Azure backends.

### 15.5 FoundryMemoryProvider (persistent semantic memory)

Not document RAG — this provides **cross-session conversational memory** via Azure AI Foundry Memory Store.

```python
from agent_framework.foundry import FoundryMemoryProvider

memory = FoundryMemoryProvider(project_endpoint=endpoint, credential=credential)
agent = Agent(
    client=FoundryChatClient(...),
    context_providers=[memory],  # auto-searches before, stores after each turn
)
```

`before_run()` retrieves relevant memories; `after_run()` stores new conversation context.

### RAG Decision Matrix

| Approach | Speed | Accuracy | Managed by | Foundry IQ? | Language |
|---|---|---|---|---|---|
| Semantic mode | Fast | Good | Client-side | No | Python |
| **Agentic mode** | Slower | **Best** | Client + AI Search KB | **Yes** | Python |
| FileSearchTool | Medium | Good | Foundry service | No | .NET |
| TextSearchProvider | Varies | Depends | Client-side (any) | No | .NET (Python planned) |
| FoundryMemoryProvider | Fast | N/A (memory) | Foundry service | No | Both |

### Best Practice Pattern

All RAG approaches follow the **ContextProvider** abstraction:

1. **`before_run()`** — retrieves context and injects it into `SessionContext` before the LLM call
2. **`after_run()`** — post-processing (e.g., storing memories, logging citations)
3. **Composition** — multiple providers can be stacked: `context_providers=[search, memory]`

**Recommendation:** Start with **agentic mode** (Foundry IQ) for document grounding and add **FoundryMemoryProvider** for cross-session memory.

### Key Samples

| Sample | Path |
|---|---|
| Semantic RAG (Python) | `python/samples/02-agents/context_providers/azure_ai_search/search_context_semantic.py` |
| Agentic RAG / Foundry IQ (Python) | `python/samples/02-agents/context_providers/azure_ai_search/search_context_agentic.py` |
| Foundry Service RAG (.NET) | `dotnet/samples/02-agents/AgentWithRAG/AgentWithRAG_Step04_FoundryServiceRAG/` |
| Custom Search RAG (.NET) | `dotnet/samples/02-agents/AgentWithRAG/AgentWithRAG_Step03_CustomRAGDataSource/` |
| Hosted RAG (.NET) | `dotnet/samples/04-hosting/FoundryHostedAgents/responses/Hosted-TextRag/` |
