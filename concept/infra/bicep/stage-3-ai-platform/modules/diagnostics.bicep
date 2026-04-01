// ============================================================================
// Module: Diagnostic Settings for Stage 3 Resources
// Routes logs and metrics from AI Hub Storage and Speech Service to
// Log Analytics workspace for centralized monitoring.
// ============================================================================

@description('AI Hub storage account name')
param aiHubStorageAccountName string

@description('Speech service name')
param speechServiceName string

@description('Log Analytics workspace resource ID')
param logAnalyticsWorkspaceId string

resource aiHubStorage 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: aiHubStorageAccountName
}

resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: speechServiceName
}

// Diagnostic settings for AI Hub Storage blob service
resource storageBlobService 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' existing = {
  parent: aiHubStorage
  name: 'default'
}

resource storageBlobDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${aiHubStorageAccountName}-blob'
  scope: storageBlobService
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'StorageRead'
        enabled: true
      }
      {
        category: 'StorageWrite'
        enabled: true
      }
      {
        category: 'StorageDelete'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'Transaction'
        enabled: true
      }
    ]
  }
}

// Diagnostic settings for Speech Service
resource speechDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${speechServiceName}'
  scope: speechService
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'Audit'
        enabled: true
      }
      {
        category: 'RequestResponse'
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