# avis-specs Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-03-13

## Active Technologies
- Python 3.11 (agent runtime SDK, registry API); Bicep (infrastructure as code) + Azure Container Apps (compute/isolation), Azure Service Bus Standard (messaging), Azure App Configuration (hierarchical config), Azure Monitor + Application Insights (observability), Microsoft Fabric OneLake (shared dataset storage), Azure Container Registry (image storage), Azure Entra ID + Managed Identity (auth/authz), A2A protocol v1.0 (agent registry) (copilot/create-plan-001-platform-infra-runtime)
- Microsoft Fabric OneLake (normalised datasets, versioned by agent + timestamp); Azure Service Bus (message retention up to 72 h); Azure Table Storage (agent registry index + audit log); Azure Blob Storage (agent artefacts / IaC state) (copilot/create-plan-001-platform-infra-runtime)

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
- copilot/create-plan-001-platform-infra-runtime: Added Python 3.11 (agent runtime SDK, registry API); Bicep (infrastructure as code) + Azure Container Apps (compute/isolation), Azure Service Bus Standard (messaging), Azure App Configuration (hierarchical config), Azure Monitor + Application Insights (observability), Microsoft Fabric OneLake (shared dataset storage), Azure Container Registry (image storage), Azure Entra ID + Managed Identity (auth/authz), A2A protocol v1.0 (agent registry)

- 001-platform-infra-runtime: Added Python 3.11+ (platform services and agent SDK) + FastAPI (platform APIs), NATS JetStream (messaging), Docker/Podman (agent containers), Pydantic (data contracts/validation), A2A protocol library (agent discovery)

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
