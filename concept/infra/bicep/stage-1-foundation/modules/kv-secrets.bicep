// ============================================================================
// Module: Key Vault Secrets
// Stores operational secrets in Key Vault for runtime consumption
// Per policy KV-003: secrets are stored in Key Vault, never in app config
// Per policy DP-004: use Key Vault references instead of plaintext secrets
// ============================================================================

@description('Key Vault name to store secrets in')
param keyVaultName string

@description('Application Insights connection string to store')
@secure()
param appInsightsConnectionString string

// ============================================================================
// Reference existing Key Vault
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

// ============================================================================
// Secrets
// ============================================================================

@description('App Insights connection string stored for Container Apps to reference')
resource appInsightsConnStrSecret 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'appinsights-connection-string'
  properties: {
    value: appInsightsConnectionString
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Secret URI for App Insights connection string (versionless)')
output appInsightsConnStrSecretUri string = appInsightsConnStrSecret.properties.secretUri