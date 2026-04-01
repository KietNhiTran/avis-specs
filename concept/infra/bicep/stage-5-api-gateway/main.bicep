// ============================================================================
// Stage 5: API Gateway — Azure API Management
// Deploys APIM Developer tier as unified AI + API gateway for AVIS Asia
// ============================================================================

@description('Azure region for all resources')
param location string = 'australiaeast'

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project identifier')
param project string = 'avis-prototype'

@description('Publisher email for APIM (required)')
param publisherEmail string

@description('Publisher name for APIM')
param publisherName string = 'AVIS Asia'

// ============================================================================
// Cross-stage dependency parameters (from prior stages)
// ============================================================================

@description('Resource group name from Stage 1 Foundation')
param resourceGroupName string

@description('Log Analytics workspace resource ID from Stage 1')
param logAnalyticsWorkspaceId string

@description('Application Insights resource ID from Stage 1')
param appInsightsId string

@description('Application Insights instrumentation key from Stage 1')
@secure()
param appInsightsInstrumentationKey string

@description('Key Vault name from Stage 1')
param keyVaultName string

@description('AI Foundry Hub name from Stage 3')
param aiFoundryHubName string

// ============================================================================
// Tags
// ============================================================================

var commonTags = {
  Environment: environment
  Purpose: 'api-ai-gateway'
  Project: project
  Stage: 'api-gateway'
  ManagedBy: 'bicep'
}

// ============================================================================
// Module: APIM Instance
// ============================================================================

module apim 'modules/apim.bicep' = {
  name: 'apim-deployment-${uniqueString(deployment().name)}'
  params: {
    name: 'zd-apim-gateway-dev-ase'
    location: location
    tags: commonTags
    publisherEmail: publisherEmail
    publisherName: publisherName
    appInsightsId: appInsightsId
    appInsightsInstrumentationKey: appInsightsInstrumentationKey
  }
}

// ============================================================================
// Module: RBAC — APIM system MI → Cognitive Services OpenAI User on AI Hub
// ============================================================================

module apimRbacAiFoundry 'modules/rbac-ai-hub.bicep' = {
  name: 'rbac-apim-aihub-${uniqueString(deployment().name)}'
  params: {
    principalId: apim.outputs.systemAssignedIdentityPrincipalId
    aiHubName: aiFoundryHubName
    roleDefinitionId: '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd' // Cognitive Services OpenAI User
    principalType: 'ServicePrincipal'
  }
}

// ============================================================================
// Module: RBAC — APIM system MI → Key Vault Secrets User on Key Vault
// ============================================================================

module apimRbacKeyVault 'modules/rbac-keyvault.bicep' = {
  name: 'rbac-apim-kv-${uniqueString(deployment().name)}'
  params: {
    principalId: apim.outputs.systemAssignedIdentityPrincipalId
    keyVaultName: keyVaultName
    roleDefinitionId: '4633458b-17de-408a-b874-0445c86b69e6' // Key Vault Secrets User
    principalType: 'ServicePrincipal'
  }
}

// ============================================================================
// Module: Diagnostic Settings — APIM logs to Log Analytics
// ============================================================================

module apimDiagnostics 'modules/diagnostics.bicep' = {
  name: 'apim-diag-${uniqueString(deployment().name)}'
  params: {
    apimName: apim.outputs.name
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
  }
}

// ============================================================================
// Outputs — all values downstream stages or applications need
// ============================================================================

@description('APIM resource ID')
output apimId string = apim.outputs.id

@description('APIM resource name')
output apimName string = apim.outputs.name

@description('APIM gateway URL (external endpoint for all API traffic)')
output apimGatewayUrl string = apim.outputs.gatewayUrl

@description('APIM management API URL')
output apimManagementApiUrl string = apim.outputs.managementApiUrl

@description('APIM developer portal URL')
output apimDeveloperPortalUrl string = apim.outputs.developerPortalUrl

@description('APIM system-assigned managed identity principal ID')
output apimSystemIdentityPrincipalId string = apim.outputs.systemAssignedIdentityPrincipalId

@description('APIM SKU name')
output apimSkuName string = 'Developer'

@description('Resource group name (pass-through for downstream stages)')
output resourceGroupName string = resourceGroupName