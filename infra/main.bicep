// ============================================================================
// AVIS Asia Prototype — Stamp Infrastructure Orchestrator
// ============================================================================
//
// Single entry point for deploying the entire stamp infrastructure.
// Orchestrates four stages in dependency order:
//   1. Foundation  — Resource Groups, Identities, Key Vault, Monitoring
//   2. Data        — Cosmos DB, AI Search, Storage, RBAC, Diagnostics
//   3. AI Services — Azure AI Foundry V2, Speech, RBAC
//   4. Compute     — Container Apps, ACR, APIM, RBAC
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
// Compute Layer Parameters
// ============================================================================

@description('Azure Container Registry name (must be globally unique, 5-50 alphanumeric)')
param acrName string = 'zdacr${project}${environment}${regionShort}'

@description('Container Apps Environment name')
param containerAppsEnvironmentName string = 'zd-cae-${project}-${environment}-${regionShort}'

@description('Default container image for initial deployment (before CI/CD pushes real images)')
param defaultImageTag string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

// Per-app image overrides — pass current images on infra re-deploy to avoid revert.
// Usage: az deployment sub create --parameters orchestratorImageTag=<current-image> ...

@description('Orchestrator container image (override on re-deploy)')
param orchestratorImageTag string = defaultImageTag

@description('Climate Agent container image (override on re-deploy)')
param climateImageTag string = defaultImageTag

@description('Market Agent container image (override on re-deploy)')
param marketImageTag string = defaultImageTag

@description('Dashboard container image (override on re-deploy)')
param dashboardImageTag string = defaultImageTag

@description('Azure API Management name (must be globally unique, 1-50 alphanumeric/hyphens)')
param apimName string = 'zd-apim-gateway-${environment}-${regionShort}'

@description('APIM publisher organization name')
param apimPublisherName string = 'AVIS Prototype Team'

@description('APIM publisher email address')
param apimPublisherEmail string = 'avis-admin@example.com'

// ============================================================================
// Entra ID Parameters (Dashboard Authentication)
// ============================================================================

@description('Entra ID tenant ID for dashboard SSO (empty = auth disabled)')
param entraTenantId string = ''

@description('Entra ID app registration client ID for dashboard (empty = auth disabled)')
param entraClientId string = ''

// ============================================================================
// Entra ID Parameters (Orchestrator Authentication — APIM + EasyAuth)
// ============================================================================

@description('Entra ID tenant ID for orchestrator auth (empty = auth disabled)')
param orchestratorEntraTenantId string = ''

@description('Entra ID app registration client ID for orchestrator (empty = auth disabled)')
param orchestratorEntraClientId string = ''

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
    deployerPrincipalId: deployerPrincipalId
    deployerPrincipalType: deployerPrincipalType
  }
}

// ============================================================================
// Stage 3: AI Services — Azure AI Foundry V2 (AIServices kind), RBAC
// Voice Live API absorbs STT/TTS — no standalone Speech resource
// See ADR: docs/decisions/2026-04-10-voice-live-replace-speech-service.md
// ============================================================================

@description('AI services: Azure AI Foundry V2 (AIServices kind) with GPT-4.1 + text-embedding-3-large + Voice Live API')
module aiServices 'modules/stamp/ai-services/ai-services.bicep' = {
  scope: resourceGroup(zdResourceGroupName)
  name: 'ai-services-${uniqueString(deployment().name)}'
  params: {
    location: location
    environment: environment
    project: project
    regionShort: regionShort
    tags: union(commonTags, { Stage: 'ai-services', Zone: 'zd' })
    monitoringResourceGroupName: pmResourceGroupName
    logAnalyticsWorkspaceName: foundation.outputs.logAnalyticsWorkspaceName
    searchPrincipalId: data.outputs.searchServicePrincipalId
  }
}

// ============================================================================
// Stage 4: Compute Layer — Container Apps, ACR, APIM, RBAC
// ============================================================================

@description('Compute layer: Container Apps, ACR, APIM with RBAC assignments')
module compute 'modules/stamp/compute/compute.bicep' = {
  scope: resourceGroup(zdResourceGroupName)
  name: 'compute-${uniqueString(deployment().name)}'
  params: {
    location: location
    environment: environment
    project: '${project}-prototype'
    regionShort: regionShort
    tags: union(commonTags, { Stage: 'compute', Zone: 'zd' })
    appResourceGroupName: zdResourceGroupName
    monitoringResourceGroupName: pmResourceGroupName
    logAnalyticsWorkspaceName: foundation.outputs.logAnalyticsWorkspaceName
    logAnalyticsCustomerId: foundation.outputs.logAnalyticsCustomerId
    logAnalyticsSharedKey: foundation.outputs.logAnalyticsSharedKey
    keyVaultName: foundation.outputs.keyVaultName
    appInsightsName: foundation.outputs.appInsightsName
    cosmosAccountName: cosmosAccountName
    searchServiceName: searchServiceName
    foundryAccountName: aiServices.outputs.foundryAccountName
    foundryProjectEndpoint: aiServices.outputs.foundryProjectEndpoint
    foundryAccountEndpoint: aiServices.outputs.foundryAccountEndpoint
    cosmosAccountEndpoint: data.outputs.cosmosAccountEndpoint
    searchServiceEndpoint: data.outputs.searchServiceEndpoint
    appInsightsConnectionString: foundation.outputs.appInsightsConnectionString
    acrName: acrName
    acrPullIdentityId: foundation.outputs.acrPullIdentityId
    acrPullIdentityPrincipalId: foundation.outputs.acrPullIdentityPrincipalId
    containerAppsEnvironmentName: containerAppsEnvironmentName
    defaultImageTag: defaultImageTag
    orchestratorImageTag: orchestratorImageTag
    climateImageTag: climateImageTag
    marketImageTag: marketImageTag
    dashboardImageTag: dashboardImageTag
    apimName: apimName
    apimPublisherName: apimPublisherName
    apimPublisherEmail: apimPublisherEmail
    entraTenantId: entraTenantId
    entraClientId: entraClientId
    orchestratorEntraTenantId: orchestratorEntraTenantId
    orchestratorEntraClientId: orchestratorEntraClientId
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
output foundryAccountEndpoint string = aiServices.outputs.foundryAccountEndpoint
output foundryProjectEndpoint string = aiServices.outputs.foundryProjectEndpoint

// --- Compute Layer ---
output acrLoginServer string = compute.outputs.acrLoginServer
output containerAppsEnvironmentId string = compute.outputs.environmentId
output orchestratorPrincipalIdOutput string = compute.outputs.orchestratorPrincipalId
output climatePrincipalIdOutput string = compute.outputs.climatePrincipalId
output marketPrincipalIdOutput string = compute.outputs.marketPrincipalId
output dashboardPrincipalIdOutput string = compute.outputs.dashboardPrincipalId
output orchestratorFqdn string = compute.outputs.orchestratorFqdn
output dashboardFqdn string = compute.outputs.dashboardFqdn
output apimGatewayUrl string = compute.outputs.apimGatewayUrl
output apimPrincipalIdOutput string = compute.outputs.apimPrincipalId
