// ============================================================================
// Module: RBAC Role Assignment for ACR Pull Identity → ACR (AcrPull)
// ============================================================================
// Uses the shared user-assigned managed identity from Stage 1 (Foundation).
// A single AcrPull role assignment covers all Container Apps that reference
// this identity for image pulls.
// ============================================================================

@description('ACR name')
param acrName string

@description('User-assigned managed identity principal ID for ACR pull')
param principalId string

// RBAC Role Definition ID: AcrPull
var acrPullRoleId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'

// Reference existing ACR
resource acr 'Microsoft.ContainerRegistry/registries@2023-11-01-preview' existing = {
  name: acrName
}

// Single role assignment for the shared ACR pull identity
resource acrPullAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(acr.id, principalId, acrPullRoleId)
  scope: acr
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleId)
    principalId: principalId
    principalType: 'ServicePrincipal'
    description: 'User-assigned MI: AcrPull on ACR for all Container Apps'
  }
}

output roleAssignmentId string = acrPullAssignment.id
