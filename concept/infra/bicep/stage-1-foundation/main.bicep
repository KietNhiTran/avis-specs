// ============================================================================
// Stage 1: Foundation — Orchestrator
// Creates: Resource Groups, Managed Identity, Log Analytics, App Insights,
//          Key Vault, RBAC assignments, Key Vault diagnostic settings,
//          and seeds App Insights connection string into Key Vault.
//
// Deployment scope: subscription (creates resource groups)
// ============================================================================
targetScope = 'subscription'

// ============================================================================
// Parameters
// ============================================================================

@description('Azure region for all resources')
param location string = 'southeastasia'

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project identifier used in resource naming')
param project string = 'avis'

@description('Deployer principal ID — receives Key Vault Secrets Officer for CI/CD secret writes')
param deployerPrincipalId string

// ============================================================================
// Variables — Resource Names (Microsoft ALZ naming convention)
// Pattern: {zoneid}-{type}-{service}-{env}-{region_short}
// ============================================================================

var regionShort = 'ase'

var appResourceGroupName = 'zd-rg-${project}-${environment}-${regionShort}'
var monitoringResourceGroupName = 'pm-rg-${project}-${environment}-${regionShort}'

var commonTags = {
  Environment: environment
  Purpose: 'prototype'
  Project: '${project}-prototype'
  ManagedBy: 'bicep'
}

var foundationTags = union(commonTags, {
  Stage: 'foundation'
})

var monitoringTags = union(commonTags, {
  Stage: 'foundation'
  Purpose: 'monitoring'
})

// ============================================================================
// Resource Groups
// ============================================================================

resource appResourceGroup 'Microsoft.Resources/resourceGroups@2025-06-01' = {
  name: appResourceGroupName
  location: location
  tags: foundationTags
}

resource monitoringResourceGroup 'Microsoft.Resources/resourceGroups@2025-06-01' = {
  name: monitoringResourceGroupName
  location: location
  tags: monitoringTags
}

// ============================================================================
// Module: User-Assigned Managed Identity (app resource group)
// ============================================================================

module identity 'modules/identity.bicep' = {
  scope: appResourceGroup
  name: 'identity-deployment'
  params: {
    location: location
    project: project
    environment: environment
    regionShort: regionShort
    tags: foundationTags
  }
}

// ============================================================================
// Module: Monitoring — Log Analytics + Application Insights (monitoring RG)
// ============================================================================

module monitoring 'modules/monitoring.bicep' = {
  scope: monitoringResourceGroup
  name: 'monitoring-deployment'
  params: {
    location: location
    project: project
    environment: environment
    regionShort: regionShort
    tags: monitoringTags
  }
}

// ============================================================================
// Module: Key Vault (app resource group)
// ============================================================================

module keyVault 'modules/keyvault.bicep' = {
  scope: appResourceGroup
  name: 'keyvault-deployment'
  params: {
    location: location
    project: project
    environment: environment
    regionShort: regionShort
    tags: union(foundationTags, {
      Purpose: 'secrets-management'
    })
  }
}

// ============================================================================
// RBAC: Agent Identity → Key Vault (Key Vault Secrets User)
// Policy: KV-003 access via managed identity; MI-004 least privilege
// ============================================================================

module kvRbacAgent 'modules/rbac-keyvault.bicep' = {
  scope: appResourceGroup
  name: 'rbac-kv-agent-deployment'
  params: {
    keyVaultName: keyVault.outputs.keyVaultName
    principalId: identity.outputs.principalId
    roleDefinitionId: '4633458b-17de-408a-b874-0445c86b69e6'
    principalType: 'ServicePrincipal'
    description: 'Shared agent identity (zd-id-avis) reads secrets from Key Vault'
  }
}

// ============================================================================
// RBAC: Deployer → Key Vault (Key Vault Secrets Officer)
// Needed so deploy.sh / CI/CD can write secrets (e.g. App Insights conn string)
// ============================================================================

module kvRbacDeployer 'modules/rbac-keyvault.bicep' = {
  scope: appResourceGroup
  name: 'rbac-kv-deployer-deployment'
  params: {
    keyVaultName: keyVault.outputs.keyVaultName
    principalId: deployerPrincipalId
    roleDefinitionId: 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7'
    principalType: 'User'
    description: 'Deployer writes secrets to Key Vault during CI/CD'
  }
}

// ============================================================================
// RBAC: Agent Identity → Application Insights (Monitoring Metrics Publisher)
// Policy: MON-002 enable App Insights for all web apps and functions
// ============================================================================

module appInsightsRbacAgent 'modules/rbac-appinsights.bicep' = {
  scope: monitoringResourceGroup
  name: 'rbac-appinsights-agent-deployment'
  params: {
    appInsightsName: monitoring.outputs.appInsightsName
    principalId: identity.outputs.principalId
    roleDefinitionId: '3913510d-42f4-4e42-8a64-420c390055eb'
    principalType: 'ServicePrincipal'
    description: 'Shared agent identity publishes OpenTelemetry metrics to App Insights'
  }
}

// ============================================================================
// Key Vault Secret: App Insights Connection String
// Stored in KV so Container Apps reference it via Key Vault secret URI,
// never as a plaintext environment variable. Policy: DP-004, AUTH-001.
// ============================================================================

module kvSecretAppInsights 'modules/kv-secret.bicep' = {
  scope: appResourceGroup
  name: 'kv-secret-appinsights-deployment'
  params: {
    keyVaultName: keyVault.outputs.keyVaultName
    secretName: 'appinsights-connection-string'
    secretValue: monitoring.outputs.appInsightsConnectionString
  }
  dependsOn: [
    kvRbacDeployer
  ]
}

// ============================================================================
// Diagnostic Settings: Key Vault → Log Analytics
// Policy: KV-004, MON-003 enable diagnostic settings on all PaaS resources
// ============================================================================

module kvDiagnostics 'modules/diagnostic-keyvault.bicep' = {
  scope: appResourceGroup
  name: 'kv-diagnostics-deployment'
  params: {
    keyVaultName: keyVault.outputs.keyVaultName
    diagnosticSettingName: 'diag-kv-to-loganalytics'
    logAnalyticsWorkspaceId: monitoring.outputs.logAnalyticsWorkspaceId
  }
}

// ============================================================================
// Outputs — Every value downstream stages need
// ============================================================================

// --- Resource Groups ---
@description('Application resource group name')
output appResourceGroupName string = appResourceGroup.name

@description('Application resource group ID')
output appResourceGroupId string = appResourceGroup.id

@description('Monitoring resource group name')
output monitoringResourceGroupName string = monitoringResourceGroup.name

@description('Monitoring resource group ID')
output monitoringResourceGroupId string = monitoringResourceGroup.id

// --- Managed Identity ---
@description('User-assigned managed identity resource ID (for Container Apps identity assignment)')
output agentIdentityId string = identity.outputs.identityId

@description('User-assigned managed identity name')
output agentIdentityName string = identity.outputs.identityName

@description('User-assigned managed identity principal ID (for RBAC role assignments in later stages)')
output agentIdentityPrincipalId string = identity.outputs.principalId

@description('User-assigned managed identity client ID (for AZURE_CLIENT_ID env var in Container Apps)')
output agentIdentityClientId string = identity.outputs.clientId

// --- Log Analytics ---
@description('Log Analytics workspace resource ID (for diagnostic settings in later stages)')
output logAnalyticsWorkspaceId string = monitoring.outputs.logAnalyticsWorkspaceId

@description('Log Analytics workspace name')
output logAnalyticsWorkspaceName string = monitoring.outputs.logAnalyticsWorkspaceName

@description('Log Analytics workspace customer ID (for Container Apps Environment log config)')
output logAnalyticsCustomerId string = monitoring.outputs.logAnalyticsCustomerId

// --- Application Insights ---
@description('Application Insights resource ID')
output appInsightsId string = monitoring.outputs.appInsightsId

@description('Application Insights name')
output appInsightsName string = monitoring.outputs.appInsightsName

// --- Key Vault ---
@description('Key Vault resource ID')
output keyVaultId string = keyVault.outputs.keyVaultId

@description('Key Vault name')
output keyVaultName string = keyVault.outputs.keyVaultName

@description('Key Vault URI (e.g. https://zd-kv-avis-dev-ase.vault.azure.net/)')
output keyVaultUri string = keyVault.outputs.keyVaultUri

// --- Secret URIs (for Container Apps Key Vault references in later stages) ---
@description('App Insights connection string — Key Vault secret URI (versionless)')
output appInsightsConnectionStringSecretUri string = kvSecretAppInsights.outputs.secretUri