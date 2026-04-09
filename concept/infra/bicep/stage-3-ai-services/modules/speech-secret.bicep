// ============================================================================
// Module: Key Vault Secret for AI Speech Subscription Key
// Stores the AI Speech subscription key in Key Vault for secure access
// by Container Apps using managed identity authentication
// ============================================================================

@description('Name of the Key Vault')
param keyVaultName string

@description('Name of the Azure AI Speech account')
param speechAccountName string

@description('Resource group name where the Azure AI Speech account is deployed')
param speechResourceGroupName string

// ---------------------------------------------------------------------------
// Existing Resources
// ---------------------------------------------------------------------------

resource keyVault 'Microsoft.KeyVault/vaults@2025-05-01' existing = {
  name: keyVaultName
}

resource speechAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' existing = {
  name: speechAccountName
  scope: resourceGroup(speechResourceGroupName)
}

// ---------------------------------------------------------------------------
// Key Vault Secret
// ---------------------------------------------------------------------------

resource speechKeySecret 'Microsoft.KeyVault/vaults/secrets@2025-05-01' = {
  parent: keyVault
  name: 'speech-subscription-key'
  properties: {
    value: speechAccount.listKeys().key1
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
  tags: {
    Purpose: 'AI Speech SDK authentication'
    Service: 'Azure AI Speech'
    Note: 'Required by Speaker Verification SDK which does not support AAD'
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Name of the Key Vault secret')
output secretName string = speechKeySecret.name

@description('URI of the Key Vault secret')
output secretUri string = speechKeySecret.properties.secretUri
