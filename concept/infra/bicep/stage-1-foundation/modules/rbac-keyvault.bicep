// ============================================================================
// Module: RBAC Role Assignment — Key Vault
// ============================================================================
// Reusable module for creating a single role assignment scoped to a Key Vault.
// Called multiple times from main.bicep for different principal/role combos.
//
// Uses a deterministic GUID based on Key Vault ID + principal ID + role ID
// to ensure idempotent deployments.
// ============================================================================

@description('Name of the Key Vault to scope the role assignment to')
param keyVaultName string

@description('Principal ID to assign the role to')
param principalId string

@description('Role definition ID (GUID only, not full resource ID)')
param roleDefinitionId string

@description('Principal type')
@allowed(['User', 'Group', 'ServicePrincipal'])
param principalType string

@description('Human-readable description of the role assignment')
param assignmentDescription string = ''

// ============================================================================
// Resources
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, principalId, roleDefinitionId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
    principalId: principalId
    principalType: principalType
    description: assignmentDescription
  }
}