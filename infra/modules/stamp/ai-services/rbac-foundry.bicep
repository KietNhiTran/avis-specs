// ============================================================================
// Module: RBAC Role Assignment — Azure AI Foundry V2 Account
// ============================================================================
// Reusable module for assigning 'Cognitive Services User' role
// to a principal on an Azure AI Foundry V2 account.
//
// Cognitive Services User grants access to all capabilities of the AIServices
// resource including LLM inference (GPT-4.1), embeddings, and Voice Live API.
//
// Uses a deterministic GUID based on Foundry account ID + principal ID + role ID
// to ensure idempotent deployments.
// ============================================================================

@description('Name of the Azure AI Foundry account to scope the role assignment to')
param foundryAccountName string

@description('Principal ID to assign the role to')
param principalId string

@description('Principal type')
@allowed(['User', 'Group', 'ServicePrincipal'])
param principalType string

@description('Human-readable description of the role assignment')
param assignmentDescription string = ''

// Cognitive Services User role definition ID
// Replaces separate OpenAI User + Speech User roles — single role for AIServices kind
var cognitiveServicesUserRoleId = 'a97b65f3-24c7-4388-baec-2e87135dc908'

// ============================================================================
// Resources
// ============================================================================

resource foundryAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' existing = {
  name: foundryAccountName
}

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundryAccount.id, principalId, cognitiveServicesUserRoleId)
  scope: foundryAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', cognitiveServicesUserRoleId)
    principalId: principalId
    principalType: principalType
    description: assignmentDescription
  }
}
