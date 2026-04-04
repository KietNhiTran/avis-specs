// ============================================================================
// Stage 1: Foundation — Orchestrator
// ============================================================================
// AVIS Asia Prototype — Foundation Infrastructure
//
// Creates:
//   - Resource Groups (zd + pm zones in Southeast Asia, auxiliary in Australia East)
//   - User-Assigned Managed Identities (deployment + ACR pull)
//   - Log Analytics Workspace + Application Insights
//   - Key Vault (RBAC mode, soft-delete, purge protection)
//   - Storage Account for RAG document ingestion (with diagnostic logging)
//   - RBAC role assignments for deployer identity on Key Vault
//
// Deployment Scope: Subscription
// Downstream Stages: 2 (Data), 3 (AI Services), 4 (Compute)
// ============================================================================

targetScope = 'subscription'

// ============================================================================
// Parameters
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

@description('Secondary Azure region (Australia East) for resources requiring that region')
param secondaryLocation string = 'australiaeast'

@description('Short region code for secondary region naming convention')
param secondaryRegionShort string = 'aue'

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
// Variables — Resource Names (Microsoft ALZ naming convention)
// ============================================================================

// Resource Groups
var zdResourceGroupName = 'zd-rg-${project}-${environment}-${regionShort}'
var pmResourceGroupName = 'pm-rg-${project}-${environment}-${regionShort}'
var aueResourceGroupName = 'zd-rg-${project}-${environment}-${secondaryRegionShort}'

// Managed Identities (zd zone)
var deploymentIdentityName = 'zd-id-${project}-${environment}-${regionShort}'
var acrPullIdentityName = 'zd-id-acrpull-${environment}-${regionShort}'

// Monitoring (pm zone)
var logAnalyticsName = 'pm-log-${project}-${environment}-${regionShort}'
var appInsightsName = 'pm-appi-${project}-${environment}-${regionShort}'

// Key Vault (zd zone)
var keyVaultName = 'zd-kv-${project}-${environment}-${regionShort}'

// Storage Account (zd zone — RAG document ingestion)
var storageAccountName = 'zdst${project}${environment}${regionShort}'

// Tags
var commonTags = {
  Environment: environment
  Purpose: 'prototype'
  Project: '${project}-prototype'
  Stage: 'foundation'
  ManagedBy: 'bicep'
}

// RBAC Role Definition IDs
var keyVaultSecretsOfficerRoleId = 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7'
var keyVaultSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6'

// ============================================================================
// Resource Groups
// ============================================================================

@description('Development zone resource group — application and data services')
resource zdResourceGroup 'Microsoft.Resources/resourceGroups@2025-04-01' = {
  name: zdResourceGroupName
  location: location
  tags: commonTags
}

@description('Management platform resource group — monitoring and observability')
resource pmResourceGroup 'Microsoft.Resources/resourceGroups@2025-04-01' = {
  name: pmResourceGroupName
  location: location
  tags: union(commonTags, {
    Purpose: 'monitoring'
  })
}

@description('Australia East resource group — resources requiring that region (e.g., Azure OpenAI fallback, IaC state)')
resource aueResourceGroup 'Microsoft.Resources/resourceGroups@2025-04-01' = {
  name: aueResourceGroupName
  location: secondaryLocation
  tags: union(commonTags, {
    Region: secondaryLocation
  })
}

// ============================================================================
// Module Deployments
// ============================================================================

@description('User-assigned managed identities for deployment and ACR pull')
module identity 'modules/identity.bicep' = {
  scope: zdResourceGroup
  name: 'identity-${uniqueString(deployment().name)}'
  params: {
    location: location
    deploymentIdentityName: deploymentIdentityName
    acrPullIdentityName: acrPullIdentityName
    tags: commonTags
  }
}

@description('Log Analytics workspace and Application Insights')
module monitoring 'modules/monitoring.bicep' = {
  scope: pmResourceGroup
  name: 'monitoring-${uniqueString(deployment().name)}'
  params: {
    location: location
    logAnalyticsName: logAnalyticsName
    appInsightsName: appInsightsName
    retentionDays: logRetentionDays
    dailyQuotaGb: logDailyQuotaGb
    tags: union(commonTags, {
      Purpose: 'monitoring'
    })
  }
}

@description('Key Vault with RBAC authorization and diagnostic logging')
module keyVault 'modules/keyvault.bicep' = {
  scope: zdResourceGroup
  name: 'keyvault-${uniqueString(deployment().name)}'
  params: {
    location: location
    keyVaultName: keyVaultName
    softDeleteRetentionDays: kvSoftDeleteRetentionDays
    logAnalyticsWorkspaceId: monitoring.outputs.logAnalyticsWorkspaceId
    tags: commonTags
  }
}

@description('Storage Account for RAG document ingestion with diagnostic logging')
module storage 'modules/storage.bicep' = {
  scope: zdResourceGroup
  name: 'storage-${uniqueString(deployment().name)}'
  params: {
    location: location
    storageAccountName: storageAccountName
    logAnalyticsWorkspaceId: monitoring.outputs.logAnalyticsWorkspaceId
    tags: commonTags
  }
}

// ============================================================================
// RBAC Role Assignments — Key Vault
// ============================================================================

@description('Deployer identity: Key Vault Secrets Officer — write secrets during deployment')
module rbacDeployerKvOfficer 'modules/rbac-keyvault.bicep' = {
  scope: zdResourceGroup
  name: 'rbac-deployer-kv-officer-${uniqueString(deployment().name)}'
  params: {
    keyVaultName: keyVault.outputs.keyVaultName
    principalId: deployerPrincipalId
    roleDefinitionId: keyVaultSecretsOfficerRoleId
    principalType: deployerPrincipalType
    assignmentDescription: 'Deployer: Key Vault Secrets Officer for secret provisioning during deployment'
  }
}

@description('Deployment managed identity: Key Vault Secrets User — read secrets for app config')
module rbacDeployIdKvUser 'modules/rbac-keyvault.bicep' = {
  scope: zdResourceGroup
  name: 'rbac-deployid-kv-user-${uniqueString(deployment().name)}'
  params: {
    keyVaultName: keyVault.outputs.keyVaultName
    principalId: identity.outputs.deploymentIdentityPrincipalId
    roleDefinitionId: keyVaultSecretsUserRoleId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Deployment MI: Key Vault Secrets User for reading secrets during data seeding'
  }
}

// ============================================================================
// Outputs — ALL values needed by downstream stages
// ============================================================================

// --- Resource Group Names ---
@description('Development zone resource group name')
output zdResourceGroupName string = zdResourceGroup.name

@description('Management platform resource group name')
output pmResourceGroupName string = pmResourceGroup.name

@description('Australia East resource group name')
output aueResourceGroupName string = aueResourceGroup.name

// --- Resource Group IDs ---
@description('Development zone resource group ID')
output zdResourceGroupId string = zdResourceGroup.id

@description('Management platform resource group ID')
output pmResourceGroupId string = pmResourceGroup.id

@description('Australia East resource group ID')
output aueResourceGroupId string = aueResourceGroup.id

// --- Managed Identity: Deployment ---
@description('Deployment managed identity name')
output deploymentIdentityName string = identity.outputs.deploymentIdentityName

@description('Deployment managed identity resource ID')
output deploymentIdentityId string = identity.outputs.deploymentIdentityId

@description('Deployment managed identity principal ID (for RBAC assignments in stages 2/3)')
output deploymentIdentityPrincipalId string = identity.outputs.deploymentIdentityPrincipalId

@description('Deployment managed identity client ID (for application configuration)')
output deploymentIdentityClientId string = identity.outputs.deploymentIdentityClientId

// --- Managed Identity: ACR Pull ---
@description('ACR pull managed identity name')
output acrPullIdentityName string = identity.outputs.acrPullIdentityName

@description('ACR pull managed identity resource ID')
output acrPullIdentityId string = identity.outputs.acrPullIdentityId

@description('ACR pull managed identity principal ID (for AcrPull role assignment in stage 4)')
output acrPullIdentityPrincipalId string = identity.outputs.acrPullIdentityPrincipalId

@description('ACR pull managed identity client ID (for Container Apps image pull config)')
output acrPullIdentityClientId string = identity.outputs.acrPullIdentityClientId

// --- Monitoring ---
@description('Log Analytics workspace name')
output logAnalyticsWorkspaceName string = monitoring.outputs.logAnalyticsWorkspaceName

@description('Log Analytics workspace resource ID (for diagnostic settings in all stages)')
output logAnalyticsWorkspaceId string = monitoring.outputs.logAnalyticsWorkspaceId

@description('Log Analytics workspace customer ID (for SDK query configuration)')
output logAnalyticsCustomerId string = monitoring.outputs.logAnalyticsCustomerId

@description('Application Insights resource name')
output appInsightsName string = monitoring.outputs.appInsightsName

@description('Application Insights resource ID')
output appInsightsId string = monitoring.outputs.appInsightsId

@description('Application Insights connection string (for Azure Monitor OpenTelemetry distro)')
output appInsightsConnectionString string = monitoring.outputs.appInsightsConnectionString

@description('Application Insights instrumentation key (legacy — prefer connection string)')
output appInsightsInstrumentationKey string = monitoring.outputs.appInsightsInstrumentationKey

// --- Key Vault ---
@description('Key Vault name')
output keyVaultName string = keyVault.outputs.keyVaultName

@description('Key Vault resource ID')
output keyVaultId string = keyVault.outputs.keyVaultId

@description('Key Vault URI (https://<name>.vault.azure.net/)')
output keyVaultUri string = keyVault.outputs.keyVaultUri

// --- Storage Account ---
@description('Storage account name')
output storageAccountName string = storage.outputs.storageAccountName

@description('Storage account resource ID')
output storageAccountId string = storage.outputs.storageAccountId

@description('Primary blob service endpoint')
output storageBlobEndpoint string = storage.outputs.storageBlobEndpoint
