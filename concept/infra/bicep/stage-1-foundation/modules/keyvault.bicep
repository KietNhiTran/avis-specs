// ============================================================================
// Module: Key Vault
// ============================================================================
// Creates Azure Key Vault with:
//   - RBAC authorization model (not access policies) [KV-002]
//   - Soft-delete with configurable retention [KV-001]
//   - Purge protection enabled [KV-001]
//   - Diagnostic logging to Log Analytics [KV-004]
//   - TLS 1.2 minimum
//
// API Version Notes:
//   - Microsoft.KeyVault/vaults: 2025-06-01
//   - Microsoft.Insights/diagnosticSettings: 2021-05-01-preview (latest stable
//     for diagnostic settings; no GA version newer than this exists)
//
// RBAC role assignments are created separately via rbac-keyvault.bicep
// module to keep this module focused on the Key Vault resource itself.
// ============================================================================

@description('Azure region for Key Vault')
param location string

@description('Key Vault resource name')
param keyVaultName string

@description('Soft delete retention in days')
@minValue(7)
@maxValue(90)
param softDeleteRetentionDays int = 90

@description('Log Analytics workspace resource ID for diagnostic settings')
param logAnalyticsWorkspaceId string

@description('Tags to apply to all resources')
param tags object = {}

// ============================================================================
// Resources
// ============================================================================

@description('Key Vault — RBAC mode, soft-delete, purge protection, diagnostics')
resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: subscription().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: softDeleteRetentionDays
    enablePurgeProtection: true
    enabledForDeployment: false
    enabledForDiskEncryption: false
    enabledForTemplateDeployment: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }
  }
}

@description('Key Vault diagnostic settings — audit logs and metrics to Log Analytics')
resource keyVaultDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${keyVaultName}'
  scope: keyVault
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        categoryGroup: 'audit'
        enabled: true
      }
      {
        categoryGroup: 'allLogs'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Key Vault name')
output keyVaultName string = keyVault.name

@description('Key Vault resource ID')
output keyVaultId string = keyVault.id

@description('Key Vault URI')
output keyVaultUri string = keyVault.properties.vaultUri