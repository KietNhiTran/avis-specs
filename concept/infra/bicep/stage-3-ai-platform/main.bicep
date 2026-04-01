// ============================================================================
// Stage 3: AI Platform
// Deploys: AI Hub Storage, AI Foundry Hub, AI Foundry Project, AI Speech
// Plus: RBAC assignments, Speech secrets in Key Vault, Diagnostics
// ============================================================================
targetScope = 'subscription'

// =============================================================================
// Parameters — Cross-Stage References (from Stage 1)
// =============================================================================

@description('Application resource group name from Stage 1')
param appResourceGroupName string

@description('Monitoring resource group name from Stage 1')
param monitoringResourceGroupName string

@description('User-assigned managed identity name from Stage 1')
param managedIdentityName string

@description('Log Analytics workspace name from Stage 1')
param logAnalyticsWorkspaceName string

@description('Application Insights name from Stage 1')
param appInsightsName string

@description('Key Vault name from Stage 1')
param keyVaultName string

// =============================================================================
// Parameters — This Stage Configuration
// =============================================================================

@description('Azure region for all resources')
param location string = 'australiaeast'

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project name')
param projectName string = 'avis-prototype'

@description('AI Hub storage account name')
param aiHubStorageAccountName string = 'zdstaifdevase'

@description('AI Foundry Hub name')
param aiHubName string = 'zd-aifhub-avis-dev-ase'

@description('AI Foundry Project name')
param aiProjectName string = 'zd-aif-avis-dev-ase'

@description('AI Speech service name')
param speechServiceName string = 'zd-spch-avis-dev-ase'

// =============================================================================
// Variables
// =============================================================================

var commonTags = {
  Environment: environment
  Purpose: 'prototype'
  Project: projectName
  ManagedBy: 'bicep'
}

var aiPlatformTags = union(commonTags, { Stage: 'ai-platform' })

// =============================================================================
// Existing Resource Group References
// =============================================================================

resource appRg 'Microsoft.Resources/resourceGroups@2025-06-01' existing = {
  name: appResourceGroupName
}

resource monitoringRg 'Microsoft.Resources/resourceGroups@2025-06-01' existing = {
  name: monitoringResourceGroupName
}

// =============================================================================
// Module: Cross-Stage Identity Reference
// =============================================================================

module identityRef 'modules/identity-ref.bicep' = {
  scope: appRg
  name: 'identity-ref-deployment'
  params: {
    managedIdentityName: managedIdentityName
  }
}

// =============================================================================
// Module: Cross-Stage Monitoring References
// =============================================================================

module monitoringRef 'modules/monitoring-ref.bicep' = {
  scope: monitoringRg
  name: 'monitoring-ref-deployment'
  params: {
    logAnalyticsWorkspaceName: logAnalyticsWorkspaceName
    appInsightsName: appInsightsName
  }
}

// =============================================================================
// Module: AI Hub Storage Account
// =============================================================================

module aiHubStorage 'modules/ai-hub-storage.bicep' = {
  scope: appRg
  name: 'ai-hub-storage-deployment'
  params: {
    name: aiHubStorageAccountName
    location: location
    tags: aiPlatformTags
  }
}

// =============================================================================
// Module: AI Foundry Hub
// =============================================================================

module aiHub 'modules/ai-hub.bicep' = {
  scope: appRg
  name: 'ai-hub-deployment'
  params: {
    name: aiHubName
    location: location
    tags: aiPlatformTags
    storageAccountId: aiHubStorage.outputs.storageAccountId
    keyVaultName: keyVaultName
    appInsightsId: monitoringRef.outputs.appInsightsId
  }
}

// =============================================================================
// Module: AI Foundry Project
// =============================================================================

module aiProject 'modules/ai-project.bicep' = {
  scope: appRg
  name: 'ai-project-deployment'
  params: {
    name: aiProjectName
    location: location
    tags: aiPlatformTags
    hubResourceId: aiHub.outputs.aiHubId
  }
}

// =============================================================================
// Module: AI Speech Service
// =============================================================================

module speechService 'modules/speech-service.bicep' = {
  scope: appRg
  name: 'speech-service-deployment'
  params: {
    name: speechServiceName
    location: location
    tags: union(aiPlatformTags, { Purpose: 'voice-interaction' })
  }
}

// =============================================================================
// Module: Speech Secrets → Key Vault
// =============================================================================

module speechSecrets 'modules/speech-secrets.bicep' = {
  scope: appRg
  name: 'speech-secrets-deployment'
  params: {
    keyVaultName: keyVaultName
    speechServiceName: speechServiceName
    speechServiceEndpoint: speechService.outputs.speechEndpoint
    speechServiceRegion: location
  }
  dependsOn: [
    speechService
  ]
}

// =============================================================================
// Module: RBAC Assignments
// =============================================================================

module rbac 'modules/rbac.bicep' = {
  scope: appRg
  name: 'rbac-deployment'
  params: {
    agentIdentityPrincipalId: identityRef.outputs.principalId
    aiHubPrincipalId: aiHub.outputs.aiHubPrincipalId
    aiHubStorageAccountName: aiHubStorageAccountName
    aiHubName: aiHubName
    speechServiceName: speechServiceName
    keyVaultName: keyVaultName
  }
  dependsOn: [
    aiHub
    aiHubStorage
    speechService
  ]
}

// =============================================================================
// Module: Diagnostic Settings
// =============================================================================

module diagnostics 'modules/diagnostics.bicep' = {
  scope: appRg
  name: 'diagnostics-deployment'
  params: {
    aiHubStorageAccountName: aiHubStorageAccountName
    speechServiceName: speechServiceName
    logAnalyticsWorkspaceId: monitoringRef.outputs.logAnalyticsWorkspaceId
  }
  dependsOn: [
    aiHubStorage
    speechService
  ]
}

// =============================================================================
// Outputs
// =============================================================================

@description('AI Hub storage account name')
output aiHubStorageAccountName string = aiHubStorage.outputs.storageAccountName

@description('AI Hub storage account ID')
output aiHubStorageAccountId string = aiHubStorage.outputs.storageAccountId

@description('AI Hub storage account blob endpoint')
output aiHubStorageBlobEndpoint string = aiHubStorage.outputs.blobEndpoint

@description('AI Foundry Hub name')
output aiHubName string = aiHub.outputs.aiHubName

@description('AI Foundry Hub ID')
output aiHubId string = aiHub.outputs.aiHubId

@description('AI Foundry Hub principal ID (system-assigned MI)')
output aiHubPrincipalId string = aiHub.outputs.aiHubPrincipalId

@description('AI Foundry Hub endpoint')
output aiHubEndpoint string = aiHub.outputs.aiHubEndpoint

@description('AI Foundry Project name')
output aiProjectName string = aiProject.outputs.aiProjectName

@description('AI Foundry Project ID')
output aiProjectId string = aiProject.outputs.aiProjectId

@description('AI Foundry Project discovery URL')
output aiProjectDiscoveryUrl string = aiProject.outputs.aiProjectDiscoveryUrl

@description('AI Speech service name')
output speechServiceName string = speechService.outputs.speechName

@description('AI Speech service ID')
output speechServiceId string = speechService.outputs.speechId

@description('AI Speech service endpoint')
output speechServiceEndpoint string = speechService.outputs.speechEndpoint

@description('User-assigned managed identity client ID')
output managedIdentityClientId string = identityRef.outputs.clientId

@description('User-assigned managed identity principal ID')
output managedIdentityPrincipalId string = identityRef.outputs.principalId

@description('User-assigned managed identity resource ID')
output managedIdentityId string = identityRef.outputs.identityId

@description('Application resource group name')
output resourceGroupName string = appResourceGroupName

@description('Monitoring resource group name')
output monitoringResourceGroupName string = monitoringResourceGroupName

@description('Key Vault name (passed through for downstream)')
output keyVaultName string = keyVaultName

@description('Log Analytics workspace ID (passed through)')
output logAnalyticsWorkspaceId string = monitoringRef.outputs.logAnalyticsWorkspaceId