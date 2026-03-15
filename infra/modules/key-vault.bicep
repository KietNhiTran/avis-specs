// ──────────────────────────────────────────────────────────────────────────────
// Module:  Azure Key Vault
// Purpose: Secure secret storage with RBAC access (no shared-key policies)
//          (FR-021a – Key Vault with RBAC)
// Task:    T011a (Phase 2)
// ──────────────────────────────────────────────────────────────────────────────

@description('Name of the Key Vault resource.')
param name string

@description('Azure region for the resource.')
param location string

@description('Resource tags.')
param tags object = {}

@description('Principal ID to assign Key Vault Secrets User role.')
param secretsUserPrincipalId string = ''

@description('Azure AD tenant ID.')
param tenantId string = subscription().tenantId

// ── Key Vault ────────────────────────────────────────────────────────────────

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    tenantId: tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true // FR-021a: RBAC only, no access policies
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled' // Restricted via Private Endpoints in production
  }
}

// ── RBAC: Key Vault Secrets User ─────────────────────────────────────────────
// Role definition ID: 4633458b-17de-408a-b874-0445c86b69e6

resource secretsUserAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (secretsUserPrincipalId != '') {
  name: guid(keyVault.id, secretsUserPrincipalId, '4633458b-17de-408a-b874-0445c86b69e6')
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      '4633458b-17de-408a-b874-0445c86b69e6'
    )
    principalId: secretsUserPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('Resource ID of the Key Vault.')
output id string = keyVault.id

@description('Name of the Key Vault.')
output name string = keyVault.name

@description('URI of the Key Vault.')
output vaultUri string = keyVault.properties.vaultUri
