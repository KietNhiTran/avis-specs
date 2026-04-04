// ============================================================================
// Module: Storage Account — Foundation
// ============================================================================
// Creates Azure Storage Account for RAG document ingestion:
//   [ST-002] Public blob access disabled
//   [ST-003] TLS 1.2 minimum
//   [DP-002] HTTPS-only traffic
//   [MON-003] Diagnostic logging to Log Analytics
//
// API Version Notes:
//   - Microsoft.Storage/storageAccounts: 2023-05-01 (latest stable GA)
//   - Microsoft.Insights/diagnosticSettings: 2021-05-01-preview (latest stable
//     for diagnostic settings; no GA version newer than this exists)
//
// A 'rag-documents' blob container is created for the AI Search indexer
// to ingest agricultural knowledge documents.
// ============================================================================

@description('Name of the storage account (3-24 lowercase alphanumeric)')
param storageAccountName string

@description('Azure region for the storage account')
param location string

@description('Storage account SKU name')
@allowed(['Standard_LRS', 'Standard_GRS', 'Standard_ZRS'])
param storageSku string = 'Standard_LRS'

@description('List of blob container names to create')
param blobContainers array = [
  'rag-documents'
]

@description('Resource ID of the Log Analytics workspace for diagnostic settings')
param logAnalyticsWorkspaceId string

@description('Tags to apply to all resources')
param tags object = {}

// ============================================================================
// Resources
// ============================================================================

@description('Storage account for RAG document ingestion and foundation data')
resource storageAccount 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageAccountName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: storageSku
  }
  properties: {
    // [ST-002] Disable anonymous/public blob access
    allowBlobPublicAccess: false

    // [ST-003] Enforce minimum TLS 1.2
    minimumTlsVersion: 'TLS1_2'

    // [DP-002] HTTPS traffic only
    supportsHttpsTrafficOnly: true

    // Default access tier
    accessTier: 'Hot'

    // Network ACLs — Allow for prototype; production: Deny + private endpoints
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }

    // Public network access — Enabled for prototype
    publicNetworkAccess: 'Enabled'
  }
}

// ============================================================================
// Blob Service
// ============================================================================

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storageAccount
  name: 'default'
  properties: {
    deleteRetentionPolicy: {
      enabled: true
      days: 7
    }
    containerDeleteRetentionPolicy: {
      enabled: true
      days: 7
    }
  }
}

// ============================================================================
// Blob Containers
// ============================================================================

resource containers 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = [
  for containerName in blobContainers: {
    parent: blobService
    name: containerName
    properties: {
      publicAccess: 'None'
    }
  }
]

// ============================================================================
// Diagnostic Settings — Blob read/write logs to Log Analytics [MON-003]
// ============================================================================

resource storageDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${storageAccountName}'
  scope: storageAccount
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    metrics: [
      {
        category: 'Transaction'
        enabled: true
      }
    ]
  }
}

resource blobDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${storageAccountName}-blob'
  scope: blobService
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

// ============================================================================
// Outputs
// ============================================================================

@description('Storage account resource ID')
output storageAccountId string = storageAccount.id

@description('Storage account name')
output storageAccountName string = storageAccount.name

@description('Primary blob service endpoint')
output storageBlobEndpoint string = storageAccount.properties.primaryEndpoints.blob
