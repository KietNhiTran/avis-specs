# avis-specs Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-03-13

## Active Technologies
- Bicep (IaC), Python 3.12 (agent SDK & registry service), YAML (pipeline definitions) + Azure Container Apps, Azure Service Bus (Premium), Azure App Configuration, Azure Monitor / Log Analytics / Application Insights, Microsoft Entra ID (workload managed identities), Azure Key Vault, Azure Container Registry, Azure Blob Storage (copilot/create-implementation-plan-001)
- Azure Blob Storage (datasets), Azure Table Storage (registry state / agent cards), Azure Key Vault (secrets) (copilot/create-implementation-plan-001)

- Python 3.11+ (platform services and agent SDK) + FastAPI (platform APIs), NATS JetStream (messaging), Docker/Podman (agent containers), Pydantic (data contracts/validation), A2A protocol library (agent discovery) (001-platform-infra-runtime)

## Project Structure

```text
src/
tests/
```

## Commands

cd src; pytest; ruff check .

## Code Style

Python 3.11+ (platform services and agent SDK): Follow standard conventions

## Recent Changes
- copilot/create-implementation-plan-001: Added Bicep (IaC), Python 3.12 (agent SDK & registry service), YAML (pipeline definitions) + Azure Container Apps, Azure Service Bus (Premium), Azure App Configuration, Azure Monitor / Log Analytics / Application Insights, Microsoft Entra ID (workload managed identities), Azure Key Vault, Azure Container Registry, Azure Blob Storage

- 001-platform-infra-runtime: Added Python 3.11+ (platform services and agent SDK) + FastAPI (platform APIs), NATS JetStream (messaging), Docker/Podman (agent containers), Pydantic (data contracts/validation), A2A protocol library (agent discovery)

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
