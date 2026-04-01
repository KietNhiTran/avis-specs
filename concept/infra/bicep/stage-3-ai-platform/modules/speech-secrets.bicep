// ============================================================================
// Module: Speech Secrets
// Stores Azure AI Speech key, endpoint, and region in Key Vault.
//
// Auth Note: Speech keys are required for Speaker Verification APIs
// (platform limitation). Keys are stored in Key Vault and accessed via
// Key Vault references only — never as plaintext environment variables.
// ============================================================================

@description('Name of the Key Vault')
param keyVaultName string

@description('Name of the Speech service')
param speechServiceName string

@description('Speech service endpoint URL')
param speechServiceEndpoint string

@description('Speech service region')
param speechServiceRegion string

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: speechServiceName
}

resource speechKeySecret 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'speech-service-key'
  properties: {
    value: speechService.listKeys().key1
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource speechEndpointSecret 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'speech-service-endpoint'
  properties: {
    value: speechServiceEndpoint
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource speechRegionSecret 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'speech-service-region'
  properties: {
    value: speechServiceRegion
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}