// ============================================================================
// AVIS Asia Prototype — Stamp Infrastructure Orchestrator
// ============================================================================
//
// Single entry point for deploying the entire stamp infrastructure.
// Orchestrates three stages in dependency order:
//   1. Foundation  — Resource Groups, Identities, Key Vault, Monitoring
//   2. Data        — Cosmos DB, AI Search, Storage, RBAC, Diagnostics
//   3. AI Services — Azure AI Foundry V2, Speech, RBAC
//
// Deployment:
//   az deployment sub create --location southeastasia \
//     --template-file infra/main.bicep \
//     --parameters infra/main.bicepparam
// ============================================================================

targetScope = 'subscription'

// ============================================================================
// Common Parameters
// ============================================================================

@description('Project identifier used in resource naming')
param project string = 'avis'

@description('Deployment environment')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Primary Azure region for all resources')
param location string = 'southeastasia'

@description('Short region code for naming convention')
param regionShort string = 'sea'

// ============================================================================
// Foundation Parameters
// ============================================================================

@description('Principal ID of the deployer (user or service principal) for Key Vault Secrets Officer role')
@minLength(36)
@maxLength(36)
param deployerPrincipalId string

@description('Principal type of the deployer')
@allowed(['User', 'ServicePrincipal'])
param deployerPrincipalType string = 'User'

@description('Log Analytics retention in days')
@minValue(30)
@maxValue(730)
param logRetentionDays int = 30

@description('Log Analytics daily ingestion quota in GB (prototype cost control)')
@minValue(1)
@maxValue(10)
param logDailyQuotaGb int = 1

@description('Key Vault soft delete retention in days')
@minValue(7)
@maxValue(90)
param kvSoftDeleteRetentionDays int = 90

// ============================================================================
// Data Layer Parameters
// ============================================================================

@description('Cosmos DB account name')
param cosmosAccountName string = 'zd-cosmos-${project}-${environment}-${regionShort}'

@description('Cosmos DB database name')
param cosmosDatabaseName string = '${project}-db'

@description('Storage account name (3-24 lowercase alphanumeric)')
param storageAccountName string = 'zdst${project}${environment}${regionShort}'

@description('Storage account SKU')
@allowed(['Standard_LRS', 'Standard_GRS', 'Standard_ZRS'])
param storageSku string = 'Standard_LRS'

@description('Blob containers to create')
param blobContainers array = [
  'rag-documents'
  'seed-data'
]

@description('Azure AI Search service name')
param searchServiceName string = 'zd-srch-${project}-${environment}-${regionShort}'

@description('Azure AI Search SKU')
@allowed(['free', 'basic', 'standard', 'standard2', 'standard3'])
param searchSku string = 'basic'

@description('Search service replica count')
@minValue(1)
@maxValue(3)
param searchReplicaCount int = 1

@description('Search service partition count')
@minValue(1)
@maxValue(1)
param searchPartitionCount int = 1

// ============================================================================
// Optional — Container App / APIM Principal IDs (populated in later stages)
// ============================================================================

@description('Principal ID of the Orchestrator Container App managed identity')
param orchestratorPrincipalId string = ''

@description('Principal ID of the Climate Agent Container App managed identity')
param climatePrincipalId string = ''

@description('Principal ID of the Market Agent Container App managed identity')
param marketPrincipalId string = ''

@description('Principal ID of the Dashboard Container App managed identity')
param dashboardPrincipalId string = ''

@description('Principal ID of the Voice Gateway Container App managed identity')
param voiceGatewayPrincipalId string = ''

@description('Principal ID of the APIM managed identity')
param apimPrincipalId string = ''

@description('Principal ID of the AI Search managed identity (for Foundry RBAC)')
param searchPrincipalId string = ''

@description('Azure OpenAI account name (for AI Search vectorization RBAC)')
param openAiAccountName string = ''

// ============================================================================
// Tags
// ============================================================================

var commonTags = {
  Environment: environment
  Purpose: 'prototype'
  Project: '${project}-prototype'
  ManagedBy: 'bicep'
}

// Resource group names — must match foundation.bicep naming convention.
// Computed here so Bicep can resolve scope at deployment start (BCP120).
var zdResourceGroupName = 'zd-rg-${project}-${environment}-${regionShort}'
var pmResourceGroupName = 'pm-rg-${project}-${environment}-${regionShort}'

// ============================================================================
// Stage 1: Foundation — Resource Groups, Identities, Key Vault, Monitoring
// ============================================================================

@description('Foundation infrastructure: RGs, managed identities, Key Vault, Log Analytics, App Insights')
module foundation 'modules/stamp/foundation/foundation.bicep' = {
  name: 'foundation-${uniqueString(deployment().name)}'
  params: {
    project: project
    environment: environment
    location: location
    regionShort: regionShort
    deployerPrincipalId: deployerPrincipalId
    deployerPrincipalType: deployerPrincipalType
    logRetentionDays: logRetentionDays
    logDailyQuotaGb: logDailyQuotaGb
    kvSoftDeleteRetentionDays: kvSoftDeleteRetentionDays
  }
}

// ============================================================================
// Stage 2: Data Layer — Cosmos DB, AI Search, Storage, RBAC, Diagnostics
// ============================================================================

@description('Data layer: Cosmos DB, Storage Account, AI Search with RBAC and diagnostics')
module data 'modules/stamp/data/data.bicep' = {
  scope: resourceGroup(zdResourceGroupName)
  name: 'data-${uniqueString(deployment().name)}'
  params: {
    location: location
    environment: environment
    project: '${project}-prototype'
    tags: union(commonTags, { Stage: 'data-layer', Zone: 'zd' })
    appResourceGroupName: zdResourceGroupName
    monitoringResourceGroupName: pmResourceGroupName
    appIdentityName: foundation.outputs.deploymentIdentityName
    logAnalyticsWorkspaceName: foundation.outputs.logAnalyticsWorkspaceName
    cosmosAccountName: cosmosAccountName
    cosmosDatabaseName: cosmosDatabaseName
    storageAccountName: storageAccountName
    storageSku: storageSku
    blobContainers: blobContainers
    searchServiceName: searchServiceName
    searchSku: searchSku
    searchReplicaCount: searchReplicaCount
    searchPartitionCount: searchPartitionCount
    orchestratorPrincipalId: orchestratorPrincipalId
    climatePrincipalId: climatePrincipalId
    marketPrincipalId: marketPrincipalId
    dashboardPrincipalId: dashboardPrincipalId
    openAiAccountName: openAiAccountName
    deployerPrincipalId: deployerPrincipalId
    deployerPrincipalType: deployerPrincipalType
  }
}

// ============================================================================
// Stage 3: AI Services — Azure AI Foundry V2, Speech, RBAC
// ============================================================================

@description('AI services: Azure AI Foundry V2 with GPT-4o + embeddings, Speech with Vietnamese STT/TTS')
module aiServices 'modules/stamp/ai-services/ai-services.bicep' = {
  scope: resourceGroup(zdResourceGroupName)
  name: 'ai-services-${uniqueString(deployment().name)}'
  params: {
    location: location
    environment: environment
    project: project
    regionShort: regionShort
    tags: union(commonTags, { Stage: 'ai-services', Zone: 'zd' })
    appResourceGroupName: zdResourceGroupName
    monitoringResourceGroupName: pmResourceGroupName
    logAnalyticsWorkspaceName: foundation.outputs.logAnalyticsWorkspaceName
    keyVaultName: foundation.outputs.keyVaultName
    orchestratorPrincipalId: orchestratorPrincipalId
    climatePrincipalId: climatePrincipalId
    marketPrincipalId: marketPrincipalId
    voiceGatewayPrincipalId: voiceGatewayPrincipalId
    apimPrincipalId: apimPrincipalId
    searchPrincipalId: searchPrincipalId
  }
}

// ============================================================================
// Outputs — key values for downstream use (compute stage, app config, CI/CD)
// ============================================================================

// --- Resource Groups ---
output zdResourceGroupName string = zdResourceGroupName
output pmResourceGroupName string = pmResourceGroupName

// --- Managed Identities ---
output deploymentIdentityPrincipalId string = foundation.outputs.deploymentIdentityPrincipalId
output deploymentIdentityClientId string = foundation.outputs.deploymentIdentityClientId
output acrPullIdentityPrincipalId string = foundation.outputs.acrPullIdentityPrincipalId
output acrPullIdentityClientId string = foundation.outputs.acrPullIdentityClientId

// --- Monitoring ---
output logAnalyticsWorkspaceId string = foundation.outputs.logAnalyticsWorkspaceId
output appInsightsConnectionString string = foundation.outputs.appInsightsConnectionString

// --- Key Vault ---
output keyVaultName string = foundation.outputs.keyVaultName
output keyVaultUri string = foundation.outputs.keyVaultUri

// --- Cosmos DB ---
output cosmosAccountEndpoint string = data.outputs.cosmosAccountEndpoint
output cosmosDatabaseName string = data.outputs.cosmosDatabaseName

// --- Storage ---
output storageBlobEndpoint string = data.outputs.storageBlobEndpoint

// --- AI Search ---
output searchServiceEndpoint string = data.outputs.searchServiceEndpoint

// --- AI Services ---
output foundryEndpoint string = aiServices.outputs.foundryEndpoint
output speechEndpoint string = aiServices.outputs.speechEndpoint
output speechRegion string = aiServices.outputs.speechRegion
