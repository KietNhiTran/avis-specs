// ============================================================================
// Module: Azure Container Registry (Basic)
//
// Deploys ACR with:
//   - Admin user disabled (MI + AcrPull only)
//   - AcrPull RBAC for the shared managed identity
//   - Diagnostic settings to Log Analytics
//   - Governance-compliant tags
// ============================================================================

@description('Name of the Container Registry (alphanumeric only)')
param name string

@description('Azure region for the registry')
param location string

@description('Tags to apply to all resources')
param tags object = {}

@description('Principal ID of the managed identity for AcrPull role assignment (empty to skip)')
param principalId string = ''

@description('Log Analytics workspace resource ID for diagnostic settings (empty to skip)')
param logAnalyticsWorkspaceId string = ''

// ============================================================================
// Container Registry
// ============================================================================

resource containerRegistry 'Microsoft.ContainerRegistry/registries@2025-06-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
    publicNetworkAccess: 'Enabled' // POC — production: Disabled + private endpoint
    policies: {
      retentionPolicy: {
        status: 'disabled' // Basic tier does not support retention policy
      }
      exportPolicy: {
        status: 'enabled'
      }
    }
    anonymousPullEnabled: false
    dataEndpointEnabled: false
    encryption: {
      status: 'disabled' // Basic tier: platform-managed encryption (always on)
    }
  }
}

// ============================================================================
// RBAC: AcrPull for Shared Managed Identity
//
// Enables Container Apps to pull images using the user-assigned managed
// identity without admin credentials or access keys.
// ============================================================================

// AcrPull built-in role definition ID
var acrPullRoleDefinitionId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'

resource acrPullAssignment 'Microsoft.Authorization/roleAssignments@2025-06-01' = if (!empty(principalId)) {
  name: guid(containerRegistry.id, principalId, acrPullRoleDefinitionId)
  scope: containerRegistry
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleDefinitionId)
    principalId: principalId
    principalType: 'ServicePrincipal'
  }
}

// ============================================================================
// Diagnostic Settings
//
// Routes repository and login audit events to Log Analytics for
// compliance and incident investigation. [MON-003]
// ============================================================================

resource diagnosticSettings 'Microsoft.Insights/diagnosticSettings@2025-06-01' = if (!empty(logAnalyticsWorkspaceId)) {
  name: 'diag-${name}'
  scope: containerRegistry
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        categoryGroup: 'audit'
        enabled: true
      }
      {
        categoryGroup: 'allLogs'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Container Registry resource ID')
output id string = containerRegistry.id

@description('Container Registry name')
output name string = containerRegistry.name

@description('Container Registry login server FQDN')
output loginServer string = containerRegistry.properties.loginServer