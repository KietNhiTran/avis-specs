// ============================================================================
// Module: RBAC Role Assignments for Container Apps → ACR (AcrPull)
// ============================================================================

@description('ACR name')
param acrName string

@description('Container App principal IDs (array)')
param principalIds array

// RBAC Role Definition ID: AcrPull
var acrPullRoleId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'

// Reference existing ACR
resource acr 'Microsoft.ContainerRegistry/registries@2023-11-01-preview' existing = {
  name: acrName
}

// Create role assignments for each principal
resource acrPullAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (principalId, i) in principalIds: {
  name: guid(acr.id, principalId, acrPullRoleId)
  scope: acr
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleId)
    principalId: principalId
    principalType: 'ServicePrincipal'
    description: 'Container App: AcrPull on ACR'
  }
}]

output roleAssignmentIds array = [for i in range(0, length(principalIds)): acrPullAssignments[i].id]
