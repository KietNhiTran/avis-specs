// ============================================================================
// Module: Key Vault Secret
// Writes a single secret to an existing Key Vault.
// Requires the deployer to have Key Vault Secrets Officer role.
// ============================================================================

@description('Name of the existing Key Vault')
param keyVaultName string

@description('Name of the secret to create or update')
param secretName string

@secure()
@description('Secret value')
param secretValue string

// ============================================================================
// Reference existing Key Vault
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

// ============================================================================
// Secret
// ============================================================================

resource secret 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: secretName
  properties: {
    value: secretValue
    contentType: 'text/plain'
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Secret URI (versionless — always resolves to latest version)')
output secretUri string = secret.properties.secretUri

@description('Secret URI with specific version')
output secretUriWithVersion string = secret.properties.secretUriWithVersion