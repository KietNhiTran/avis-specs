# Stage 4: Compute Layer

## Overview

Deploys the AVIS runtime hosting fabric:

| Resource | Name Pattern | Purpose |
|----------|-------------|---------|
| Container Registry | `zdacr{project}{env}{region}` | Private image store |
| Container Apps Environment | `zd-cae-{project}-{env}-{region}` | Shared hosting environment |
| Container Apps (×4) | `zd-ca-{service}-{env}-{region}` | Orchestrator, Climate, Market, Dashboard |
| API Management | `zd-apim-gateway-{env}-{region}` | API gateway |

### Identity Model

| Identity Type | Used For | Why |
|--------------|----------|-----|
| **User-assigned MI** (`zd-id-acrpull-*`) | ACR image pull | Pre-provisioned in Stage 1; RBAC assigned before Container Apps exist — avoids chicken-and-egg problem |
| **System-assigned MI** (per Container App) | Cosmos DB, Key Vault, AI Foundry, AI Search, App Insights | Least-privilege, 1:1 lifecycle with the app |

## Verify Deployment

After the infrastructure pipeline succeeds, run these checks to confirm the compute layer is healthy.

### 1. Check Container Apps are running

```bash
# List all Container Apps in the resource group
az containerapp list \
  --resource-group zd-rg-avis-dev-sea \
  --output table \
  --query "[].{Name:name, Status:properties.provisioningState, Replicas:properties.latestRevisionFqdn}"

# Verify each app has a running revision
for app in orchestrator climate market dashboard; do
  echo "--- zd-ca-${app}-dev-sea ---"
  az containerapp revision list \
    --name "zd-ca-${app}-dev-sea" \
    --resource-group zd-rg-avis-dev-sea \
    --output table \
    --query "[].{Revision:name, Active:properties.active, Replicas:properties.replicas, Health:properties.healthState}"
done
```

### 2. Verify the helloworld container responds

```bash
# Dashboard has external ingress — get its FQDN
DASHBOARD_FQDN=$(az containerapp show \
  --name zd-ca-dashboard-dev-sea \
  --resource-group zd-rg-avis-dev-sea \
  --query properties.configuration.ingress.fqdn -o tsv)

echo "Dashboard URL: https://${DASHBOARD_FQDN}"
curl -s -o /dev/null -w "%{http_code}" "https://${DASHBOARD_FQDN}"
# Expected: 200
```

For internal apps (Orchestrator, Climate, Market), ingress is internal-only. Verify via logs:

```bash
for app in orchestrator climate market; do
  echo "--- zd-ca-${app}-dev-sea ---"
  az containerapp logs show \
    --name "zd-ca-${app}-dev-sea" \
    --resource-group zd-rg-avis-dev-sea \
    --type system \
    --tail 20
done
```

Look for: `Replica started` and no crash loops.

### 3. Verify ACR pull identity & RBAC

```bash
# Check ACR pull identity has AcrPull role
ACR_ID=$(az acr show --name zdacravisdevsea --query id -o tsv)
az role assignment list \
  --scope "${ACR_ID}" \
  --role AcrPull \
  --output table

# Check Container Apps use the user-assigned identity
az containerapp show \
  --name zd-ca-orchestrator-dev-sea \
  --resource-group zd-rg-avis-dev-sea \
  --query identity \
  --output json
# Expected: type = "SystemAssigned,UserAssigned" with the acrPull identity listed
```

### 4. Verify APIM is accessible

```bash
APIM_URL=$(az apim show \
  --name zd-apim-gateway-dev-sea \
  --resource-group zd-rg-avis-dev-sea \
  --query gatewayUrl -o tsv)

echo "APIM Gateway: ${APIM_URL}"
curl -s -o /dev/null -w "%{http_code}" "${APIM_URL}/status-0123456789abcdef"
# Expected: 401 (no subscription key) or 200
```

### 5. Quick all-in-one check

```bash
echo "=== Container Apps ==="
az containerapp list -g zd-rg-avis-dev-sea -o table

echo "=== ACR ==="
az acr show --name zdacravisdevsea --query "{Name:name, LoginServer:loginServer, Status:provisioningState}" -o table

echo "=== APIM ==="
az apim show --name zd-apim-gateway-dev-sea -g zd-rg-avis-dev-sea --query "{Name:name, Gateway:gatewayUrl, State:provisioningState}" -o table
```

## Real Application Deployment

After the infrastructure is verified, application code is deployed via the **`deploy-apps.yml`** CI/CD workflow. Here's how it works:

### Flow

```
Code push to src/{service}/ on master
  → deploy-apps.yml triggers
  → Build Docker image (context = repo root)
  → Push to ACR (zdacravisdevsea.azurecr.io/{service}:{sha})
  → Update Container App with new image + config:
      - imageReference → ACR image (not MCR placeholder)
      - targetPort → 8000 (FastAPI default)
      - minReplicas → 0 (scale-to-zero for dev)
      - enableLivenessProbe → true  (path: /healthz)
      - enableReadinessProbe → true (path: /readyz)
      - environmentVariables → real config (Cosmos endpoint, KV URI, etc.)
```

### What changes from placeholder → real deployment

| Setting | Placeholder (infra deploy) | Real App (CI/CD deploy) |
|---------|---------------------------|------------------------|
| Image | `mcr.microsoft.com/...helloworld:latest` | `zdacravisdevsea.azurecr.io/orchestrator:{sha}` |
| Target port | 80 | 8000 |
| Min replicas | 1 (verification) | 0 (scale-to-zero) |
| Health probes | Disabled | Enabled (`/healthz`, `/readyz`) |
| Env vars | None | Cosmos endpoint, KV URI, AI Foundry endpoint, App Insights |

### Manual deployment (single service)

```bash
# Build and push
az acr build \
  --registry zdacravisdevsea \
  --image orchestrator-agent:latest \
  --file src/orchestrator-agent/Dockerfile \
  .

# Update Container App
az containerapp update \
  --name zd-ca-orchestrator-dev-sea \
  --resource-group zd-rg-avis-dev-sea \
  --image zdacravisdevsea.azurecr.io/orchestrator-agent:latest \
  --set-env-vars \
    COSMOS_ENDPOINT=https://zd-cosmos-avis-dev-sea.documents.azure.com:443/ \
    KEY_VAULT_URI=https://zd-kv-avis-dev-sea.vault.azure.net/ \
    AI_FOUNDRY_ENDPOINT=https://zd-ais-avis-dev-sea.cognitiveservices.azure.com/ \
  --min-replicas 0 \
  --max-replicas 1
```
