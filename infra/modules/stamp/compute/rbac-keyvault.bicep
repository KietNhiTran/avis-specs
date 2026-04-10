// ============================================================================
// Module: RBAC Role Assignments for Container Apps → Key Vault
// ============================================================================

@description('Key Vault name')
param keyVaultName string

@description('Container App principal IDs (array)')
param principalIds array

// RBAC Role Definition ID: Key Vault Secrets User
var keyVaultSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6'

// Reference existing Key Vault
resource keyVault 'Microsoft.KeyVault/vaults@2025-05-01' existing = {
  name: keyVaultName
}

// Create role assignments for each principal
resource kvSecretsUserAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (principalId, i) in principalIds: {
  name: guid(keyVault.id, principalId, keyVaultSecretsUserRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsUserRoleId)
    principalId: principalId
    principalType: 'ServicePrincipal'
    description: 'Container App: Key Vault Secrets User'
  }
}]

output roleAssignmentIds array = [for i in range(0, length(principalIds)): kvSecretsUserAssignments[i].id]
