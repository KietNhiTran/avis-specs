using './main.bicep'

// ============================================================================
// Stamp Parameters — AVIS Asia Prototype (dev / southeastasia)
// ============================================================================

// --- Common ---
param project = 'avis'
param environment = 'dev'
param location = 'southeastasia'
param regionShort = 'sea'

// --- Foundation ---
// Override with: az deployment sub create --parameters deployerPrincipalId=<your-object-id>
// Or set via environment variable:
//   For users:              export DEPLOYER_PRINCIPAL_ID=$(az ad signed-in-user show --query id -o tsv)
//   For service principals: export DEPLOYER_PRINCIPAL_ID=$(az ad sp show --id <CLIENT_ID> --query id -o tsv)
// IMPORTANT: For SPs, use `az ad sp show`, NOT `az ad app show` — Application
//            object IDs cause "PrincipalTypeNotSupported" on role assignments.
param deployerPrincipalId = readEnvironmentVariable('DEPLOYER_PRINCIPAL_ID')
param deployerPrincipalType = readEnvironmentVariable('DEPLOYER_PRINCIPAL_TYPE', 'User')
param logRetentionDays = 30
param logDailyQuotaGb = 1
param kvSoftDeleteRetentionDays = 90

// --- Data Layer ---
param cosmosAccountName = 'zd-cosmos-avis-dev-sea'
param cosmosDatabaseName = 'avis-db'
param storageAccountName = 'zdstavisdevsea'
param storageSku = 'Standard_LRS'
param blobContainers = [
  'rag-documents'
  'seed-data'
]
param searchServiceName = 'zd-srch-avis-dev-sea'
param searchSku = 'basic'
param searchReplicaCount = 1
param searchPartitionCount = 1

// --- Entra ID (Dashboard Authentication) ---
// Created via: az ad app create --display-name "AVIS Dashboard (dev)" ...
// Set via environment variable or override on deploy:
//   export ENTRA_TENANT_ID=$(az account show --query tenantId -o tsv)
//   export ENTRA_CLIENT_ID=<app-registration-client-id>
param entraTenantId = readEnvironmentVariable('ENTRA_TENANT_ID', '')
param entraClientId = readEnvironmentVariable('ENTRA_CLIENT_ID', '')

// --- Entra ID (Orchestrator Authentication — APIM + EasyAuth) ---
// Created via: scripts/setup-orchestrator-entra.ps1
// Set via environment variable or override on deploy:
//   export ORCHESTRATOR_ENTRA_TENANT_ID=$(az account show --query tenantId -o tsv)
//   export ORCHESTRATOR_ENTRA_CLIENT_ID=<app-registration-client-id>
param orchestratorEntraTenantId = readEnvironmentVariable('ORCHESTRATOR_ENTRA_TENANT_ID', '')
param orchestratorEntraClientId = readEnvironmentVariable('ORCHESTRATOR_ENTRA_CLIENT_ID', '')
