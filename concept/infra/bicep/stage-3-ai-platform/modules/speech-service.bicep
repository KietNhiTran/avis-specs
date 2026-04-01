// ============================================================================
// Module: Azure AI Speech Service
// Provides STT (vi-VN), TTS (vi-VN-HoaiMyNeural), and Speaker Verification.
//
// Auth Note: Azure AI Speech SDK requires key-based auth for Speaker
// Verification APIs. This is a known platform limitation, not an
// architectural shortcut. The key is stored in Key Vault (see
// speech-secrets.bicep) and accessed only via Key Vault references.
// Managed identity is used for STT/TTS where supported.
//
// disableLocalAuth is set to false because Speaker Verification requires keys.
// ============================================================================

@description('Speech service name')
param name string

@description('Azure region')
param location string

@description('Tags to apply')
param tags object = {}

resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: name
  location: location
  tags: tags
  kind: 'SpeechServices'
  sku: {
    name: 'S0'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    customSubDomainName: name
    publicNetworkAccess: 'Enabled'
    disableLocalAuth: false
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

@description('Speech service name')
output speechName string = speechService.name

@description('Speech service resource ID')
output speechId string = speechService.id

@description('Speech service endpoint')
output speechEndpoint string = speechService.properties.endpoint