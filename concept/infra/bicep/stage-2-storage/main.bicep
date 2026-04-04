// ============================================================================
// Stage 2: Storage — AVIS Asia Prototype
// Deploys: Azure Storage Account (zdstavisdevsea) with RBAC, diagnostics
// Shared key access disabled — companion RBAC assignments included [BCP-008]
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
  Stage: 'data'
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
// Modules
// ---------------------------------------------------------------------------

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

module rbac 'modules/rbac.bicep' = {
  name: 'storage-rbac-${uniqueString(deployment().name)}'
  params: {
    storageAccountName: storage.outputs.storageAccountName
    appIdentityPrincipalId: appIdentity.properties.principalId
    deployerPrincipalId: deployerPrincipalId
    deployerPrincipalType: deployerPrincipalType
  }
}

module diagnostics 'modules/diagnostics.bicep' = {
  name: 'storage-diagnostics-${uniqueString(deployment().name)}'
  params: {
    storageAccountName: storage.outputs.storageAccountName
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// ---------------------------------------------------------------------------
// Outputs — all values downstream stages need
// ---------------------------------------------------------------------------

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

@description('Application managed identity principal ID (pass-through for downstream stages)')
output appIdentityPrincipalId string = appIdentity.properties.principalId

@description('Application managed identity client ID (pass-through for downstream stages)')
output appIdentityClientId string = appIdentity.properties.clientId

@description('Application managed identity resource ID (pass-through for downstream stages)')
output appIdentityResourceId string = appIdentity.id

@description('Blob container names created in this stage')
output blobContainerNames array = blobContainers

@description('Resource group name (pass-through)')
output resourceGroupName string = appResourceGroupName

@description('Monitoring resource group name (pass-through)')
output monitoringResourceGroupName string = monitoringResourceGroupName

@description('Log Analytics workspace ID (pass-through)')
output logAnalyticsWorkspaceId string = logAnalyticsWorkspace.id
