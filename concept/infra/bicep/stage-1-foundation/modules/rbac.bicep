// ============================================================================
// Module: RBAC Assignments
// Assigns Key Vault roles for managed identity and deployer
// Per policies AUTH-002, MI-004: least-privilege RBAC
// ============================================================================

@description('Key Vault name to assign roles on')
param keyVaultName string

@description('Agent managed identity principal ID')
param agentIdentityPrincipalId string

@description('Deployer principal ID for Key Vault Secrets Officer')
param deployerPrincipalId string

@description('Deployer principal type')
@allowed(['User', 'ServicePrincipal', 'Group'])
param deployerPrincipalType string = 'User'

// ============================================================================
// Variables — Role Definition IDs (from service-registry)
// ============================================================================

// Key Vault Secrets User — read secrets at runtime
var keyVaultSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6'

// Key Vault Secrets Officer — read/write secrets during deployment
var keyVaultSecretsOfficerRoleId = 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7'

// ============================================================================
// Reference existing Key Vault
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

// ============================================================================
// Agent Identity → Key Vault Secrets User
// All Container Apps read secrets at runtime via managed identity
// ============================================================================

@description('Agent identity: Key Vault Secrets User on Key Vault')
resource agentKvSecretsUser 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(keyVault.id, agentIdentityPrincipalId, keyVaultSecretsUserRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsUserRoleId)
    principalId: agentIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// ============================================================================
// Deployer → Key Vault Secrets Officer
// CI/CD pipeline and developer write secrets during deployment
// ============================================================================

@description('Deployer: Key Vault Secrets Officer on Key Vault')
resource deployerKvSecretsOfficer 'Microsoft.Authorization/roleAssignments@2025-06-01' = if (!empty(deployerPrincipalId)) {
  name: guid(keyVault.id, deployerPrincipalId, keyVaultSecretsOfficerRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsOfficerRoleId)
    principalId: deployerPrincipalId
    principalType: deployerPrincipalType
  }
}