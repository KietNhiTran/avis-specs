// ============================================================================
// Stage 2: Data Layer — AVIS Asia Prototype
// Deploys: Azure Cosmos DB, Azure Storage Account, Azure AI Search with RBAC + diagnostics
// All resources have local authentication disabled — Entra RBAC only [BCP-008]
// ============================================================================

// ---------------------------------------------------------------------------
// Parameters
// ---------------------------------------------------------------------------

@description('Azure region for all resources')
param location string = 'southeastasia'

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project name used in resource naming')
param project string = 'avis-prototype'

@description('Tags to apply to all resources')
param tags object = {
  Environment: 'dev'
  Project: 'avis-prototype'
  Stage: 'data-layer'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}

// --- Cross-stage references from Stage 1: Foundation ---

@description('Name of the application resource group from Stage 1')
param appResourceGroupName string

@description('Name of the monitoring resource group from Stage 1')
param monitoringResourceGroupName string

@description('Name of the application user-assigned managed identity from Stage 1')
param appIdentityName string

@description('Name of the Log Analytics workspace from Stage 1 (in monitoring RG)')
param logAnalyticsWorkspaceName string

// --- Cosmos DB configuration ---

@description('Name of the Cosmos DB account (must be globally unique, 3-44 lowercase alphanumeric/hyphens)')
param cosmosAccountName string = 'zd-cosmos-avis-dev-sea'

@description('Name of the Cosmos DB database')
param cosmosDatabaseName string = 'avis-db'

// --- Storage configuration ---

@description('Name of the storage account (must be globally unique, 3-24 lowercase alphanumeric)')
param storageAccountName string = 'zdstavisdevsea'

@description('Storage account SKU')
@allowed(['Standard_LRS', 'Standard_GRS', 'Standard_ZRS'])
param storageSku string = 'Standard_LRS'

@description('Blob containers to create')
param blobContainers array = [
  'rag-documents'
  'seed-data'
]

// --- Azure AI Search configuration ---

@description('Name of the Azure AI Search service (must be globally unique, 2-60 lowercase alphanumeric/hyphens)')
param searchServiceName string = 'zd-srch-avis-dev-sea'

@description('Azure AI Search SKU')
@allowed(['free', 'basic', 'standard', 'standard2', 'standard3'])
param searchSku string = 'basic'

@description('Number of search service replicas (Basic SKU: 1-3)')
@minValue(1)
@maxValue(3)
param searchReplicaCount int = 1

@description('Number of search service partitions (Basic SKU: 1 only)')
@minValue(1)
@maxValue(1)
param searchPartitionCount int = 1

// --- RBAC configuration for Container Apps (optional — empty if Container Apps not yet deployed) ---

@description('Principal ID of the Orchestrator Container App managed identity')
param orchestratorPrincipalId string = ''

@description('Principal ID of the Climate Agent Container App managed identity')
param climatePrincipalId string = ''

@description('Principal ID of the Market Agent Container App managed identity')
param marketPrincipalId string = ''

@description('Principal ID of the Dashboard Container App managed identity')
param dashboardPrincipalId string = ''

// --- Azure OpenAI configuration (optional — empty if not yet deployed) ---

@description('Name of the Azure OpenAI resource (for AI Search vectorization)')
param openAiAccountName string = ''

// --- Deployer identity configuration ---

@description('Deployer principal ID for Storage Blob Data Contributor role assignment (e.g., current user or service principal objectId)')
param deployerPrincipalId string = ''

@description('Deployer principal type')
@allowed(['User', 'ServicePrincipal', 'Group'])
param deployerPrincipalType string = 'User'

// ---------------------------------------------------------------------------
// Existing resources from Stage 1
// ---------------------------------------------------------------------------

resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: appIdentityName
  scope: resourceGroup(appResourceGroupName)
}

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
  scope: resourceGroup(monitoringResourceGroupName)
}

// ---------------------------------------------------------------------------
// Modules — Data Layer Resources
// ---------------------------------------------------------------------------

// 1. Cosmos DB Account + Containers
module cosmosDb 'modules/cosmosdb.bicep' = {
  name: 'cosmosdb-${uniqueString(deployment().name)}'
  params: {
    cosmosAccountName: cosmosAccountName
    location: location
    tags: tags
    databaseName: cosmosDatabaseName
  }
}

// 2. Storage Account + Blob Containers
module storage 'modules/storage.bicep' = {
  name: 'storage-account-${uniqueString(deployment().name)}'
  params: {
    storageAccountName: storageAccountName
    location: location
    tags: tags
    storageSku: storageSku
    blobContainers: blobContainers
  }
}

// 3. Azure AI Search Service
module search 'modules/search.bicep' = {
  name: 'search-service-${uniqueString(deployment().name)}'
  params: {
    searchServiceName: searchServiceName
    location: location
    tags: tags
    searchSku: searchSku
    replicaCount: searchReplicaCount
    partitionCount: searchPartitionCount
  }
}

// ---------------------------------------------------------------------------
// Modules — RBAC Role Assignments
// ---------------------------------------------------------------------------

// 4. Storage Account RBAC (App Identity + Deployer)
module storageRbac 'modules/rbac.bicep' = {
  name: 'storage-rbac-${uniqueString(deployment().name)}'
  params: {
    storageAccountName: storage.outputs.storageAccountName
    appIdentityPrincipalId: appIdentity.properties.principalId
    deployerPrincipalId: deployerPrincipalId
    deployerPrincipalType: deployerPrincipalType
  }
}

// 5. Cosmos DB RBAC (Container Apps + App Identity)
module cosmosDbRbac 'modules/rbac-cosmosdb.bicep' = {
  name: 'cosmosdb-rbac-${uniqueString(deployment().name)}'
  params: {
    cosmosAccountName: cosmosDb.outputs.cosmosAccountName
    orchestratorPrincipalId: orchestratorPrincipalId
    climatePrincipalId: climatePrincipalId
    marketPrincipalId: marketPrincipalId
    dashboardPrincipalId: dashboardPrincipalId
    appIdentityPrincipalId: appIdentity.properties.principalId
  }
}

// 6. AI Search RBAC (Search MI → Storage + OpenAI, Container Apps → Search)
module searchRbac 'modules/rbac-search.bicep' = {
  name: 'search-rbac-${uniqueString(deployment().name)}'
  params: {
    searchServiceName: search.outputs.searchServiceName
    searchServicePrincipalId: search.outputs.searchServicePrincipalId
    storageAccountName: storage.outputs.storageAccountName
    openAiAccountName: openAiAccountName
    climatePrincipalId: climatePrincipalId
    marketPrincipalId: marketPrincipalId
  }
}

// ---------------------------------------------------------------------------
// Modules — Diagnostic Settings
// ---------------------------------------------------------------------------

// 7. Cosmos DB Diagnostics
module cosmosDbDiagnostics 'modules/diagnostics-cosmosdb.bicep' = {
  name: 'cosmosdb-diagnostics-${uniqueString(deployment().name)}'
  params: {
    cosmosAccountName: cosmosDb.outputs.cosmosAccountName
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// 8. Storage Account Diagnostics
module storageDiagnostics 'modules/diagnostics.bicep' = {
  name: 'storage-diagnostics-${uniqueString(deployment().name)}'
  params: {
    storageAccountName: storage.outputs.storageAccountName
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// ---------------------------------------------------------------------------
// Outputs — all values downstream stages need
// ---------------------------------------------------------------------------

// --- Cosmos DB Outputs ---

@description('Cosmos DB account resource ID')
output cosmosAccountId string = cosmosDb.outputs.cosmosAccountId

@description('Cosmos DB account name')
output cosmosAccountName string = cosmosDb.outputs.cosmosAccountName

@description('Cosmos DB account endpoint')
output cosmosAccountEndpoint string = cosmosDb.outputs.cosmosAccountEndpoint

@description('Cosmos DB database name')
output cosmosDatabaseName string = cosmosDb.outputs.databaseName

@description('List of Cosmos DB container names created')
output cosmosContainerNames array = cosmosDb.outputs.containerNames

// --- Storage Account Outputs ---

@description('Storage account resource ID')
output storageAccountId string = storage.outputs.storageAccountId

@description('Storage account name')
output storageAccountName string = storage.outputs.storageAccountName

@description('Primary blob service endpoint')
output storageBlobEndpoint string = storage.outputs.storageBlobEndpoint

@description('Primary table service endpoint')
output storageTableEndpoint string = storage.outputs.storageTableEndpoint

@description('Primary queue service endpoint')
output storageQueueEndpoint string = storage.outputs.storageQueueEndpoint

@description('Primary file service endpoint')
output storageFileEndpoint string = storage.outputs.storageFileEndpoint

@description('Blob container names created in this stage')
output blobContainerNames array = blobContainers

// --- Azure AI Search Outputs ---

@description('Search service resource ID')
output searchServiceId string = search.outputs.searchServiceId

@description('Search service name')
output searchServiceName string = search.outputs.searchServiceName

@description('Search service endpoint (https://<name>.search.windows.net)')
output searchServiceEndpoint string = search.outputs.searchServiceEndpoint

@description('Search service system-assigned managed identity principal ID')
output searchServicePrincipalId string = search.outputs.searchServicePrincipalId

// --- Pass-through Outputs for Downstream Stages ---

@description('Application managed identity principal ID (pass-through for downstream stages)')
output appIdentityPrincipalId string = appIdentity.properties.principalId

@description('Application managed identity client ID (pass-through for downstream stages)')
output appIdentityClientId string = appIdentity.properties.clientId

@description('Application managed identity resource ID (pass-through for downstream stages)')
output appIdentityResourceId string = appIdentity.id

@description('Resource group name (pass-through)')
output resourceGroupName string = appResourceGroupName

@description('Monitoring resource group name (pass-through)')
output monitoringResourceGroupName string = monitoringResourceGroupName

@description('Log Analytics workspace ID (pass-through)')
output logAnalyticsWorkspaceId string = logAnalyticsWorkspace.id
