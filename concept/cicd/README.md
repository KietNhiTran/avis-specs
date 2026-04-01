# Stage 20 — CI/CD Pipeline

> GitHub Actions workflows for continuous integration and deployment of the AVIS Asia prototype.

## Workflows

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| **CI** (`ci.yml`) | PR → `main` | Lint, test, Bicep validate, Docker build |
| **Deploy Infrastructure** (`deploy-infra.yml`) | Push → `main` (infra paths) | Deploy Bicep stages to Azure |
| **Deploy Apps** (`deploy-apps.yml`) | Push → `main` (app paths) | Build images → ACR → Container Apps |

All workflows support `workflow_dispatch` for manual triggers.

## Path-Based Triggers

The monorepo uses path filtering so only relevant pipelines run:

- `concept/infra/bicep/**` → Deploy Infrastructure
- `concept/apps/**` → Deploy Apps
- Both → CI (on PRs)

## Prerequisites

### GitHub Secrets

Configure these in **Settings → Secrets and variables → Actions**:

| Secret | Description | Source |
|--------|-------------|--------|
| `AZURE_CLIENT_ID` | `avis-github-deploy` app registration client ID | Stage 19 |
| `AZURE_TENANT_ID` | Entra tenant ID | Stage 19 |
| `AZURE_SUBSCRIPTION_ID` | Target Azure subscription ID | Azure Portal |

### GitHub Environment

Create a `dev` environment in **Settings → Environments** for deployment protection rules.

### Azure Setup (Stage 19)

The OIDC trust must be configured in the `avis-github-deploy` Entra app registration:

1. Add a federated credential for the repository (`repo:<org>/<repo>:ref:refs/heads/main`)
2. Grant the service principal `Contributor` + `AcrPush` on `zd-rg-avis-dev-ase`

## App Registry

| App | Stage Dir | Image | Container App |
|-----|-----------|-------|---------------|
| Agent Registry | `stage-10-agent-registry` | `avis/agent-registry` | `zd-ca-registry-dev-ase` |
| Climate Agent | `stage-11-climate-agent` | `avis/climate-agent` | `zd-ca-climate-dev-ase` |
| Market Agent | `stage-12-market-agent` | `avis/market-agent` | `zd-ca-market-dev-ase` |
| Voice Gateway | `stage-14-voice-gateway` | `avis/voice-gateway` | `zd-ca-voicegw-dev-ase` |
| Dashboard | `stage-15-dashboard` | `avis/dashboard` | `zd-ca-dashboard-dev-ase` |
| Data Generator | `stage-16-data-generator` | `avis/data-generator` | `zd-ca-datagen-dev-ase` |

## Manual Deployment

Deploy a single app:

```
gh workflow run "Deploy Apps" -f app=agent-registry
```

Deploy a single infra stage:

```
gh workflow run "Deploy Infrastructure" -f stage=stage-1-foundation
```

## Image Tagging

- Every deploy tags with the full git SHA (`avis/agent-registry:<sha>`)
- A `latest` tag is also applied for convenience
- ACR Tasks handle the build on Azure's side (no local Docker required)
