# CI/CD Deployer Identity — Required Role Assignments

When rotating or replacing the GitHub Actions deployer service principal (`avis-github-deploy`), the new identity needs the following role assignments to support all CI/CD workflows.

## Step 1: Resolve the new SP Object ID

```bash
# From the app registration client ID (stored in AZURE_CLIENT_ID secret)
NEW_SP_OBJECT_ID=$(az ad sp show --id <NEW_CLIENT_ID> --query id -o tsv)
```

> **Important:** Use `az ad sp show` (service principal), NOT `az ad app show` (app registration). Role assignments require the SP object ID, not the application object ID.

## Step 2: Role Assignments

### A. Subscription-scoped (ARM control plane)

The deployer needs **Contributor** + **User Access Administrator** at subscription scope to create resource groups, deploy Bicep, and assign RBAC roles.

```bash
SUBSCRIPTION_ID="d90c35ad-d632-47e3-8fe2-25b60b9fb93e"

# Contributor — deploy resources
az role assignment create \
  --assignee-object-id "$NEW_SP_OBJECT_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "Contributor" \
  --scope "/subscriptions/$SUBSCRIPTION_ID"

# User Access Administrator — assign RBAC roles during deployment
az role assignment create \
  --assignee-object-id "$NEW_SP_OBJECT_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "User Access Administrator" \
  --scope "/subscriptions/$SUBSCRIPTION_ID"
```

### B. Cosmos DB data plane (seed-data workflow)

Cosmos DB uses its own RBAC system (`disableLocalAuth: true`), separate from ARM. The deployer needs **Cosmos DB Built-in Data Contributor** to run `avis-seed`.

```bash
COSMOS_ACCOUNT="zd-cosmos-avis-dev-sea"
RESOURCE_GROUP="zd-rg-avis-dev-sea"

az cosmosdb sql role assignment create \
  --account-name "$COSMOS_ACCOUNT" \
  --resource-group "$RESOURCE_GROUP" \
  --role-definition-id "00000000-0000-0000-0000-000000000002" \
  --principal-id "$NEW_SP_OBJECT_ID" \
  --scope "/subscriptions/$SUBSCRIPTION_ID/resourceGroups/$RESOURCE_GROUP/providers/Microsoft.DocumentDB/databaseAccounts/$COSMOS_ACCOUNT"
```

### C. GitHub OIDC federation

Configure workload identity federation on the new app registration so GitHub Actions can authenticate without secrets.

```bash
# Create federated credential for the 'master' branch
az ad app federated-credential create \
  --id <NEW_APP_OBJECT_ID> \
  --parameters '{
    "name": "github-master",
    "issuer": "https://token.actions.githubusercontent.com",
    "subject": "repo:KietNhiTran/avis-prototype:ref:refs/heads/master",
    "audiences": ["api://AzureADTokenExchange"]
  }'

# Create federated credential for the 'dev' environment
az ad app federated-credential create \
  --id <NEW_APP_OBJECT_ID> \
  --parameters '{
    "name": "github-env-dev",
    "issuer": "https://token.actions.githubusercontent.com",
    "subject": "repo:KietNhiTran/avis-prototype:environment:dev",
    "audiences": ["api://AzureADTokenExchange"]
  }'
```

### D. Update GitHub secrets

In the repo settings (Settings → Secrets → Actions), update:

| Secret | Value |
|---|---|
| `AZURE_CLIENT_ID` | New app registration client (application) ID |
| `AZURE_TENANT_ID` | Entra tenant ID (unchanged if same tenant) |
| `AZURE_SUBSCRIPTION_ID` | Target subscription ID (unchanged if same sub) |

## Role Summary

| Workflow | Role | Scope | Type |
|---|---|---|---|
| `deploy-infra.yml` | Contributor | Subscription | ARM |
| `deploy-infra.yml` | User Access Administrator | Subscription | ARM |
| `deploy-apps.yml` | Contributor | Subscription | ARM |
| `seed-data.yml` | Cosmos DB Built-in Data Contributor | Cosmos DB account | Cosmos DB SQL RBAC |

## For Additional Stamps

Repeat **Step 2B** for each stamp's Cosmos DB account. The ARM-level roles (2A) cover all resource groups in the subscription.

```bash
# Example: staging stamp
az cosmosdb sql role assignment create \
  --account-name "zd-cosmos-avis-staging-sea" \
  --resource-group "zd-rg-avis-staging-sea" \
  --role-definition-id "00000000-0000-0000-0000-000000000002" \
  --principal-id "$NEW_SP_OBJECT_ID" \
  --scope "/subscriptions/$SUBSCRIPTION_ID/resourceGroups/zd-rg-avis-staging-sea/providers/Microsoft.DocumentDB/databaseAccounts/zd-cosmos-avis-staging-sea"
```

## Verification

```bash
# Verify ARM roles
az role assignment list --assignee "$NEW_SP_OBJECT_ID" --query "[].{role: roleDefinitionName, scope: scope}" -o table

# Verify Cosmos DB data plane role
az cosmosdb sql role assignment list \
  --account-name "$COSMOS_ACCOUNT" \
  --resource-group "$RESOURCE_GROUP" \
  --query "[?principalId=='$NEW_SP_OBJECT_ID']" -o table
```
