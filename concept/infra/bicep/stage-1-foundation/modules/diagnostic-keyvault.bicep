// ============================================================================
// Module: Diagnostic Settings for Key Vault
// Routes audit logs and metrics to Log Analytics workspace.
// Policy: KV-004, MON-003.
//
// API version note: Microsoft.Insights/diagnosticSettings latest stable is
// 2021-05-01-preview. No 2025-06-01 version exists for this resource type.
// ============================================================================

@description('Name of the existing Key Vault')
param keyVaultName string

@description('Name for the diagnostic setting resource')
param diagnosticSettingName string

@description('Full resource ID of the Log Analytics workspace')
param logAnalyticsWorkspaceId string

// ============================================================================
// Reference existing Key Vault
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

// ============================================================================
// Diagnostic Setting — extension resource scoped to Key Vault
// ============================================================================

resource diagnosticSetting 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: diagnosticSettingName
  scope: keyVault
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'AuditEvent'
        enabled: true
      }
      {
        category: 'AzurePolicyEvaluationDetails'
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