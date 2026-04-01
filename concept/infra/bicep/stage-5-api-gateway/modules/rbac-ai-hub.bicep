// ============================================================================
// Module: RBAC Role Assignment scoped to AI Foundry Hub
// (MachineLearningServices workspace with kind=hub)
// ASSUMPTION: AI Foundry Hub exists in the SAME resource group as this
//             deployment (both are in zd-rg-avis-dev-ase).
// ============================================================================

@description('Principal ID of the identity to assign the role to')
param principalId string

@description('Name of the AI Foundry Hub resource to scope the assignment to')
param aiHubName string

@description('Role definition ID (GUID only, e.g., Cognitive Services OpenAI User)')
param roleDefinitionId string

@description('Principal type')
@allowed(['ServicePrincipal', 'User', 'Group', 'ForeignGroup'])
param principalType string = 'ServicePrincipal'

// Reference existing AI Foundry Hub from Stage 3 (same resource group)
resource aiHub 'Microsoft.MachineLearningServices/workspaces@2025-06-01' existing = {
  name: aiHubName
}

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(aiHub.id, principalId, roleDefinitionId)
  scope: aiHub
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
    principalId: principalId
    principalType: principalType
  }
}

@description('Role assignment resource ID')
output id string = roleAssignment.id