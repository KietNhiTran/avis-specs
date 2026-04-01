// ============================================================================
// Module: RBAC Role Assignment scoped to Key Vault
// Assigns a built-in role to a principal on a specific Key Vault resource.
// ============================================================================

@description('Name of the existing Key Vault to scope the assignment to')
param keyVaultName string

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
// Reference existing Key Vault
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

// ============================================================================
// Role Assignment — scoped to Key Vault
// ============================================================================

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(keyVault.id, principalId, roleDefinitionId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
    principalId: principalId
    principalType: principalType
    description: description
  }
}