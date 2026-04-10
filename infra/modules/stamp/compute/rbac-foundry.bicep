// ============================================================================
// Module: RBAC Role Assignments for Container Apps + APIM → Azure AI Foundry V2
// ============================================================================
// Assigns 'Cognitive Services User' role on AI Foundry V2 resource
// ============================================================================

@description('Azure AI Foundry account name')
param foundryAccountName string

@description('Principal IDs to assign the role to (array)')
param principalIds array

// RBAC Role Definition ID: Cognitive Services User
var cognitiveServicesUserRoleId = 'a97b65f3-24c7-4388-baec-2e87135dc908'

// Reference existing Azure AI Foundry V2 account
resource foundryAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' existing = {
  name: foundryAccountName
}

// Create role assignments for each principal
resource foundryUserAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (principalId, i) in principalIds: {
  name: guid(foundryAccount.id, principalId, cognitiveServicesUserRoleId)
  scope: foundryAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', cognitiveServicesUserRoleId)
    principalId: principalId
    principalType: 'ServicePrincipal'
    description: 'Principal: Cognitive Services User on AI Foundry V2'
  }
}]

output roleAssignmentIds array = [for i in range(0, length(principalIds)): foundryUserAssignments[i].id]
