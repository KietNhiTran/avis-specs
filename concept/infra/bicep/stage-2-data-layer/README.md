# Stage 2: Data Layer — AVIS Asia Prototype

## Overview

Stage 2 deploys the foundational data layer for the AVIS Asia platform, including:

- **Azure Cosmos DB** (serverless, NoSQL API) with 6 containers
- **Azure Storage Account** with blob containers for RAG document ingestion
- **Azure AI Search** (Basic SKU) for rice knowledge retrieval
- **RBAC role assignments** for all data layer resources
- **Diagnostic settings** forwarding logs to Log Analytics

All resources have local authentication disabled and enforce Entra ID RBAC-only access.

## Prerequisites

Before deploying Stage 2, ensure:

1. **Stage 1 (Foundation)** has been successfully deployed
2. You have Owner or Contributor + User Access Administrator role on the subscription
3. Azure CLI is installed and you're logged in (`az login`)

## Resources Deployed

### Cosmos DB Account

**Resource Name:** `zd-cosmos-avis-dev-sea`

**Configuration:**
- Serverless capacity mode (no provisioned throughput)
- NoSQL API (SQL)
- Local authentication disabled (Entra RBAC only)
- Single-region deployment (Southeast Asia)
- Continuous backup (7-day point-in-time restore)

**Database:** `avis-db`

**Containers:**

| Container Name      | Partition Key | TTL       | Purpose                                      |
|---------------------|---------------|-----------|----------------------------------------------|
| farmer-profiles     | /farmerId     | None      | Farmer profiles, crop history, location data |
| buyer-profiles      | /buyerId      | None      | Buyer profiles, purchase requirements        |
| conversations       | /farmerId     | 30 days   | Chat history between farmers and agents      |
| matching-records    | /matchId      | None      | Farmer-buyer matching results                |
| alert-records       | /regionId     | 7 days    | Climate and market alerts by region          |
| agent-registry      | /agentId      | None      | Agent-to-Agent (A2A) capability registry     |

### Storage Account

**Resource Name:** `zdstavisdevsea`

**Configuration:**
- Standard_LRS (locally redundant storage)
- Shared key access disabled (RBAC only)
- Public blob access disabled
- Minimum TLS 1.2
- Infrastructure encryption enabled
- Blob soft delete: 7 days
- Container soft delete: 7 days
- Blob versioning: enabled

**Containers:**
- `rag-documents` — FAO/IRRI PDF documents for AI Search indexing
- `seed-data` — Initial data for farmer/buyer profiles

### Azure AI Search

**Resource Name:** `zd-srch-avis-dev-sea`

**Configuration:**
- Basic SKU
- 1 replica, 1 partition
- Local authentication (API key) disabled
- RBAC-only authentication model
- System-assigned managed identity enabled

**Planned Index:** `rice-knowledge` (to be created in Stage 3 during AI Search indexer setup)

## RBAC Role Assignments

### Cosmos DB

| Principal                     | Role                              | Purpose                              |
|-------------------------------|-----------------------------------|--------------------------------------|
| Orchestrator Agent MI         | Cosmos DB Built-in Data Contributor | Write farmer/buyer profiles, matches |
| Climate Agent MI              | Cosmos DB Built-in Data Contributor | Write alert records                  |
| Market Agent MI               | Cosmos DB Built-in Data Contributor | Write market alerts                  |
| Dashboard MI                  | Cosmos DB Built-in Data Reader      | Read-only access for visualization   |
| App Identity (zd-id-avis...)  | Cosmos DB Built-in Data Contributor | Seed initial data during deployment  |

### Storage Account

| Principal                     | Role                              | Purpose                              |
|-------------------------------|-----------------------------------|--------------------------------------|
| App Identity (zd-id-avis...)  | Storage Blob Data Reader          | Read RAG documents, seed data        |
| Deployer (current user/SP)    | Storage Blob Data Contributor     | Upload RAG documents during Stage 5  |
| AI Search MI                  | Storage Blob Data Reader          | Indexer reads RAG documents          |

### Azure AI Search

| Principal                     | Role                              | Purpose                              |
|-------------------------------|-----------------------------------|--------------------------------------|
| AI Search MI                  | Storage Blob Data Reader          | Indexer reads RAG documents          |
| AI Search MI                  | Cognitive Services OpenAI User    | Call Azure OpenAI for vectorization  |
| Climate Agent MI              | Search Index Data Reader          | Query rice-knowledge index for RAG   |
| Market Agent MI               | Search Index Data Reader          | Query rice-knowledge index for RAG   |

> **Note:** Container App managed identity principals will be empty during Stage 2 deployment (Container Apps created in Stage 4). Role assignments will be created but inactive until Container Apps are deployed.

## Deployment

### 1. Deploy Stage 2

```bash
cd concept/infra/bicep/stage-2-data-layer

# Deploy with current user as deployer
./deploy.sh

# Or override deployer principal ID
DEPLOYER_PRINCIPAL_ID=$(az ad signed-in-user show --query id -o tsv) ./deploy.sh

# Dry run (what-if analysis)
DRY_RUN=true ./deploy.sh
```

### 2. Verify Deployment

After successful deployment, verify:

```bash
# Cosmos DB account exists and local auth is disabled
az cosmosdb show \
  --resource-group zd-rg-avis-dev-sea \
  --name zd-cosmos-avis-dev-sea \
  --query '{name:name, disableLocalAuth:disableLocalAuth, endpoint:documentEndpoint}'

# List Cosmos DB containers
az cosmosdb sql container list \
  --resource-group zd-rg-avis-dev-sea \
  --account-name zd-cosmos-avis-dev-sea \
  --database-name avis-db \
  --query "[].{name:name, partitionKey:resource.partitionKey.paths[0]}" \
  --output table

# Storage account exists and shared key access is disabled
az storage account show \
  --resource-group zd-rg-avis-dev-sea \
  --name zdstavisdevsea \
  --query '{name:name, allowSharedKeyAccess:allowSharedKeyAccess}'

# AI Search service exists and local auth is disabled
az search service show \
  --resource-group zd-rg-avis-dev-sea \
  --name zd-srch-avis-dev-sea \
  --query '{name:name, disableLocalAuth:disableLocalAuth, sku:sku.name}'
```

### 3. Smoke Test (Cosmos DB Connectivity)

To verify Cosmos DB connectivity with managed identity authentication:

```bash
# Get Cosmos DB endpoint
COSMOS_ENDPOINT=$(az cosmosdb show \
  --resource-group zd-rg-avis-dev-sea \
  --name zd-cosmos-avis-dev-sea \
  --query documentEndpoint \
  --output tsv)

# Test connectivity using Azure CLI with managed identity
# (Requires Azure CLI 2.37+ with Cosmos DB data plane support)
az cosmosdb sql database show \
  --account-name zd-cosmos-avis-dev-sea \
  --name avis-db \
  --resource-group zd-rg-avis-dev-sea
```

## Outputs

Stage 2 deployment produces the following outputs (saved to `stage-2-outputs.json`):

```json
{
  "cosmosAccountId": { "value": "..." },
  "cosmosAccountName": { "value": "zd-cosmos-avis-dev-sea" },
  "cosmosAccountEndpoint": { "value": "https://zd-cosmos-avis-dev-sea.documents.azure.com:443/" },
  "cosmosDatabaseName": { "value": "avis-db" },
  "cosmosContainerNames": { "value": ["farmer-profiles", "buyer-profiles", ...] },
  "storageAccountId": { "value": "..." },
  "storageAccountName": { "value": "zdstavisdevsea" },
  "storageBlobEndpoint": { "value": "https://zdstavisdevsea.blob.core.windows.net/" },
  "searchServiceId": { "value": "..." },
  "searchServiceName": { "value": "zd-srch-avis-dev-sea" },
  "searchServiceEndpoint": { "value": "https://zd-srch-avis-dev-sea.search.windows.net" },
  "searchServicePrincipalId": { "value": "..." }
}
```

These outputs are used as inputs for downstream stages (Stage 3: AI Services, Stage 4: Compute).

## Post-Deployment Tasks

After Stage 2 deployment:

1. **Document endpoints:** Note the Cosmos DB endpoint, Storage blob endpoint, and AI Search endpoint for application configuration in later stages.

2. **Container App RBAC:** When Container Apps are deployed in Stage 4, their managed identity principal IDs can be added to the deployment parameters to activate RBAC role assignments.

3. **Azure OpenAI RBAC:** When Azure OpenAI is deployed in Stage 3, its resource name can be added to the deployment parameters to activate the AI Search → OpenAI role assignment.

4. **Upload RAG documents (Stage 5):** FAO/IRRI rice knowledge PDF documents will be uploaded to the `rag-documents` blob container during Stage 5 data seeding.

5. **Create AI Search index (Stage 3):** The `rice-knowledge` index will be created and populated via AI Search indexer during Stage 3 AI services setup.

## Cost Estimate

**Monthly cost estimate (dev environment):**

- Cosmos DB serverless: ~$0-10 (low request volume)
- Storage Account (Standard_LRS): ~$0.50 (50 GB)
- Azure AI Search (Basic SKU): ~$75/month
- Data egress: Minimal (Azure-to-Azure traffic within region)

**Total: ~$75-85/month**

## Security Baselines Applied

- **[DB-001]** Cosmos DB serverless capacity mode (no provisioned throughput)
- **[DB-002]** Cosmos DB local authentication disabled (Entra RBAC only)
- **[ST-001]** Storage shared key access disabled (RBAC only)
- **[ST-002]** Storage public blob access disabled
- **[ST-003]** Storage minimum TLS 1.2
- **[ST-004]** Storage infrastructure encryption enabled
- **[ST-006]** Blob soft delete + versioning enabled
- **[SRCH-001]** AI Search Basic SKU with 1 replica, 1 partition
- **[SRCH-002]** AI Search local (API key) authentication disabled (RBAC only)
- **[SRCH-003]** AI Search system-assigned managed identity enabled
- **[MON-003]** Diagnostic settings enabled on all PaaS resources
- **[DES-004]** Least privilege RBAC assignments

## Troubleshooting

### Deployment Failures

**Issue:** Bicep compilation fails with "Resource type not found" error

**Solution:** Ensure Azure CLI is up-to-date (`az upgrade`) and Bicep CLI is installed (`az bicep install`).

**Issue:** Role assignment fails with "PrincipalTypeNotSupported" error

**Solution:** Ensure deployer principal ID is the Service Principal object ID (from `az ad sp show`), not the Application object ID (from `az ad app show`).

**Issue:** Cosmos DB container creation fails with quota exceeded error

**Solution:** Serverless Cosmos DB has a limit of 25 containers per account. Ensure no pre-existing containers exceed this limit.

### Post-Deployment Issues

**Issue:** Unable to connect to Cosmos DB with managed identity

**Solution:** Verify RBAC role assignment propagation (can take up to 5 minutes). Check that `disableLocalAuth` is `true` and role assignments exist.

**Issue:** AI Search indexer fails to read blob storage

**Solution:** Verify AI Search managed identity has "Storage Blob Data Reader" role on the storage account. Check firewall rules if storage account has network restrictions.

## Next Steps

After Stage 2 is successfully deployed, proceed to:

- **Stage 3: AI Services** — Deploy Azure OpenAI with GPT-4 and text-embedding-ada-002 models, create AI Search indexer to populate rice-knowledge index
- **Stage 4: Compute** — Deploy Container Apps Environment and 5 agent microservices (Orchestrator, Climate, Market, Dashboard, Registry)
- **Stage 5: Data Seeding** — Upload RAG documents to blob storage, seed initial farmer/buyer profiles to Cosmos DB
