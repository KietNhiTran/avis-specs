// ============================================================================
// Module: RBAC Role Assignment scoped to Key Vault
// ASSUMPTION: Key Vault exists in the SAME resource group as this deployment
//             (both are in zd-rg-avis-dev-ase, confirmed by architecture).
// ============================================================================

@description('Principal ID of the identity to assign the role to')
param principalId string

@description('Name of the Key Vault resource to scope the assignment to')
param keyVaultName string

@description('Role definition ID (GUID only, e.g., Key Vault Secrets User)')
param roleDefinitionId string

@description('Principal type')
@allowed(['ServicePrincipal', 'User', 'Group', 'ForeignGroup'])
param principalType string = 'ServicePrincipal'

// Reference existing Key Vault from Stage 1 (same resource group)
resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(keyVault.id, principalId, roleDefinitionId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
    principalId: principalId
    principalType: principalType
  }
}

@description('Role assignment resource ID')
output id string = roleAssignment.id