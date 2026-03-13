# avis-specs Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-03-13

## Active Technologies
- Python 3.12 (agent SDK, registry microservice, config gateway); Bicep + Azure CLI (IaC) + Azure Container Apps, Azure Service Bus (Standard tier), Azure Cosmos DB (NoSQL API), Azure App Configuration (Standard), Azure Monitor + Application Insights, Azure Blob Storage, Azure Entra ID + Managed Identity, Azure Key Vault (001-platform-infra-runtime)
- Azure Cosmos DB (agent registry, audit log entries); Azure Blob Storage (normalized datasets, versioned); Azure Service Bus (in-flight messages, 72-hour retention per FR-009) (001-platform-infra-runtime)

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
- 001-platform-infra-runtime: Added Python 3.12 (agent SDK, registry microservice, config gateway); Bicep + Azure CLI (IaC) + Azure Container Apps, Azure Service Bus (Standard tier), Azure Cosmos DB (NoSQL API), Azure App Configuration (Standard), Azure Monitor + Application Insights, Azure Blob Storage, Azure Entra ID + Managed Identity, Azure Key Vault

- 001-platform-infra-runtime: Added Python 3.11+ (platform services and agent SDK) + FastAPI (platform APIs), NATS JetStream (messaging), Docker/Podman (agent containers), Pydantic (data contracts/validation), A2A protocol library (agent discovery)

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
