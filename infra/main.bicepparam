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

// --- Optional: Container App / APIM Principal IDs ---
// Leave empty for initial deployment; populate after compute stage
param orchestratorPrincipalId = ''
param climatePrincipalId = ''
param marketPrincipalId = ''
param dashboardPrincipalId = ''
param voiceGatewayPrincipalId = ''
param apimPrincipalId = ''
param searchPrincipalId = ''
param openAiAccountName = ''
