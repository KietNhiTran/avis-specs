// ============================================================================
// Module: RBAC Role Assignment
// Creates an Azure RBAC role assignment scoped to a specific resource
// ============================================================================

@description('Principal ID of the identity to assign the role to')
param principalId string

@description('Role definition ID (GUID) from Azure built-in roles')
param roleDefinitionId string

@description('Resource ID to scope the role assignment to')
param scope string

@description('Type of principal')
@allowed(['ServicePrincipal', 'User', 'Group', 'ForeignGroup'])
param principalType string = 'ServicePrincipal'

@description('Description of the role assignment')
param description string = ''

// ============================================================================
// Reference the target resource by its ID for scoping
// ============================================================================

// We use a subscription-level role definition reference
// and scope the assignment using the resource ID passed in

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(scope, principalId, roleDefinitionId)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
    principalId: principalId
    principalType: principalType
    description: description
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Role assignment resource ID')
output roleAssignmentId string = roleAssignment.id

@description('Role assignment name (GUID)')
output roleAssignmentName string = roleAssignment.name