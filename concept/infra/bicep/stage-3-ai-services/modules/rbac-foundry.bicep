// ============================================================================
// Module: RBAC Role Assignment — Azure AI Foundry Hub
// ============================================================================
// Reusable module for assigning 'Cognitive Services OpenAI User' role
// to a principal on an Azure AI Foundry Hub.
//
// Uses a deterministic GUID based on Foundry Hub ID + principal ID + role ID
// to ensure idempotent deployments.
// ============================================================================

@description('Name of the Azure AI Foundry Hub to scope the role assignment to')
param foundryHubName string

@description('Principal ID to assign the role to')
param principalId string

@description('Principal type')
@allowed(['User', 'Group', 'ServicePrincipal'])
param principalType string

@description('Human-readable description of the role assignment')
param assignmentDescription string = ''

// Cognitive Services OpenAI User role definition ID
var cognitiveServicesOpenAIUserRoleId = '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'

// ============================================================================
// Resources
// ============================================================================

resource foundryHub 'Microsoft.MachineLearningServices/workspaces@2024-10-01' existing = {
  name: foundryHubName
}

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundryHub.id, principalId, cognitiveServicesOpenAIUserRoleId)
  scope: foundryHub
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', cognitiveServicesOpenAIUserRoleId)
    principalId: principalId
    principalType: principalType
    description: assignmentDescription
  }
}
