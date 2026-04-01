// ============================================================================
// Module: Azure Key Vault
// RBAC authorization mode (KV-002), soft-delete + purge protection (KV-001),
// managed identity access only (KV-003).
// ============================================================================

@description('Azure region')
param location string

@description('Project identifier')
param project string

@description('Environment name')
param environment string

@description('Region short code')
param regionShort string

@description('Tags to apply')
param tags object

// ============================================================================
// Variables
// ============================================================================

var keyVaultName = 'zd-kv-${project}-${environment}-${regionShort}'

// ============================================================================
// Resource
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled' // POC — production backlog: Disabled + private endpoint
    networkAcls: {
      defaultAction: 'Allow' // POC — production backlog: Deny + private endpoint
      bypass: 'AzureServices'
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Key Vault resource ID')
output keyVaultId string = keyVault.id

@description('Key Vault name')
output keyVaultName string = keyVault.name

@description('Key Vault URI')
output keyVaultUri string = keyVault.properties.vaultUri