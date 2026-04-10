// ============================================================================
// Module: RBAC Role Assignment — Azure AI Speech
// ============================================================================
// Reusable module for assigning 'Cognitive Services User' role
// to a principal on an Azure AI Speech account.
//
// Uses a deterministic GUID based on Speech account ID + principal ID + role ID
// to ensure idempotent deployments.
// ============================================================================

@description('Name of the Azure AI Speech account to scope the role assignment to')
param speechAccountName string

@description('Principal ID to assign the role to')
param principalId string

@description('Principal type')
@allowed(['User', 'Group', 'ServicePrincipal'])
param principalType string

@description('Human-readable description of the role assignment')
param assignmentDescription string = ''

// Cognitive Services User role definition ID
var cognitiveServicesUserRoleId = 'a97b65f3-24c7-4388-baec-2e87135dc908'

// ============================================================================
// Resources
// ============================================================================

resource speechAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' existing = {
  name: speechAccountName
}

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(speechAccount.id, principalId, cognitiveServicesUserRoleId)
  scope: speechAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', cognitiveServicesUserRoleId)
    principalId: principalId
    principalType: principalType
    description: assignmentDescription
  }
}
