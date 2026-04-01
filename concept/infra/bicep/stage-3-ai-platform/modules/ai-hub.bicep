// ============================================================================
// Module: Azure AI Foundry Hub
// Creates the AI Foundry Hub (kind: Hub) with system-assigned managed identity.
// The hub provides connection management, identity, and linked services
// (Key Vault, Storage, Application Insights).
//
// The hub's system MI receives RBAC grants in modules/rbac.bicep:
//   - Storage Blob Data Contributor on AI Hub Storage
//   - Key Vault Secrets User on Key Vault
// ============================================================================

@description('AI Hub name')
param name string

@description('Azure region')
param location string

@description('Tags to apply')
param tags object = {}

@description('AI Hub backing storage account resource ID')
param storageAccountId string

@description('Key Vault name for hub connection')
param keyVaultName string

@description('Application Insights resource ID')
param appInsightsId string

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

resource aiHub 'Microsoft.MachineLearningServices/workspaces@2025-06-01' = {
  name: name
  location: location
  tags: tags
  kind: 'Hub'
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    friendlyName: 'AVIS Asia AI Hub'
    description: 'AI Foundry hub for AVIS Asia prototype - provides connection management and linked services'
    storageAccount: storageAccountId
    keyVault: keyVault.id
    applicationInsights: appInsightsId
    publicNetworkAccess: 'Enabled'
    managedNetwork: {
      isolationMode: 'Disabled'
    }
  }
}

@description('AI Hub name')
output aiHubName string = aiHub.name

@description('AI Hub resource ID')
output aiHubId string = aiHub.id

@description('AI Hub system-assigned identity principal ID')
output aiHubPrincipalId string = aiHub.identity.principalId

@description('AI Hub endpoint URL')
output aiHubEndpoint string = 'https://${name}.${location}.api.azureml.ms'