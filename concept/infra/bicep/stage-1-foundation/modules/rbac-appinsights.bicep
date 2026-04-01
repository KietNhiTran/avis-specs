// ============================================================================
// Module: RBAC Role Assignment scoped to Application Insights
// API version note: App Insights uses 2020-02-02 for the existing resource
// reference. The role assignment itself uses Microsoft.Authorization@2025-06-01.
// ============================================================================

@description('Name of the existing Application Insights resource')
param appInsightsName string

@description('Principal ID to assign the role to')
param principalId string

@description('Built-in role definition ID (GUID portion only)')
param roleDefinitionId string

@description('Type of the principal')
@allowed(['ServicePrincipal', 'User', 'Group'])
param principalType string = 'ServicePrincipal'

@description('Human-readable description of the role assignment')
param description string = ''

// ============================================================================
// Reference existing Application Insights
// ============================================================================

resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

// ============================================================================
// Role Assignment — scoped to Application Insights resource
// ============================================================================

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(appInsights.id, principalId, roleDefinitionId)
  scope: appInsights
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
    principalId: principalId
    principalType: principalType
    description: description
  }
}