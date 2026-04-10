// ============================================================================
// Module: Azure Storage Account
// Creates storage account with full security baseline:
//   [ST-001] Shared key access disabled (RBAC only)
//   [ST-002] Public blob access disabled
//   [ST-003] TLS 1.2 minimum
//   [ST-004] Infrastructure encryption (double encryption)
//   [ST-006] Soft delete + versioning for data protection
//   [DP-002] HTTPS-only traffic
// ============================================================================

@description('Name of the storage account (3-24 lowercase alphanumeric)')
param storageAccountName string

@description('Azure region for the storage account')
param location string

@description('Tags to apply to the storage account')
param tags object

@description('Storage account SKU name')
@allowed(['Standard_LRS', 'Standard_GRS', 'Standard_ZRS'])
param storageSku string = 'Standard_LRS'

@description('List of blob container names to create')
param blobContainers array = []

// ---------------------------------------------------------------------------
// Storage Account
// ---------------------------------------------------------------------------

resource storageAccount 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: storageAccountName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: storageSku
  }
  properties: {
    // [ST-001] Disable shared key access — all access via Entra RBAC
    allowSharedKeyAccess: false

    // [ST-002] Disable anonymous/public blob access
    allowBlobPublicAccess: false

    // [ST-003] Enforce minimum TLS 1.2
    minimumTlsVersion: 'TLS1_2'

    // [DP-002] HTTPS traffic only
    supportsHttpsTrafficOnly: true

    // [ST-004] Infrastructure encryption (double encryption at rest)
    encryption: {
      services: {
        blob: {
          enabled: true
          keyType: 'Account'
        }
        file: {
          enabled: true
          keyType: 'Account'
        }
        table: {
          enabled: true
          keyType: 'Account'
        }
        queue: {
          enabled: true
          keyType: 'Account'
        }
      }
      keySource: 'Microsoft.Storage'
      requireInfrastructureEncryption: true
    }

    // Default access tier
    accessTier: 'Hot'

    // Network ACLs — Allow for prototype; production: Deny + private endpoints [P1 backlog]
    networkAcls: {
      defaultAction: 'Allow'
      bypass: 'AzureServices'
    }

    // Public network access — Enabled for prototype; production: Disabled [P1 backlog]
    publicNetworkAccess: 'Enabled'
  }
}

// ---------------------------------------------------------------------------
// Blob Service — soft delete, container delete, versioning [ST-006]
// ---------------------------------------------------------------------------

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' = {
  parent: storageAccount
  name: 'default'
  properties: {
    // [ST-006] Blob soft delete — 7-day retention for data protection
    deleteRetentionPolicy: {
      enabled: true
      days: 7
    }
    // [ST-006] Container soft delete — 7-day retention
    containerDeleteRetentionPolicy: {
      enabled: true
      days: 7
    }
    // [ST-006] Blob versioning for recovery from accidental overwrites
    isVersioningEnabled: true
  }
}

// ---------------------------------------------------------------------------
// Blob Containers
// ---------------------------------------------------------------------------

resource containers 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = [
  for containerName in blobContainers: {
    parent: blobService
    name: containerName
    properties: {
      publicAccess: 'None'
    }
  }
]

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Storage account resource ID')
output storageAccountId string = storageAccount.id

@description('Storage account name')
output storageAccountName string = storageAccount.name

@description('Primary blob service endpoint')
output storageBlobEndpoint string = storageAccount.properties.primaryEndpoints.blob

@description('Primary table service endpoint')
output storageTableEndpoint string = storageAccount.properties.primaryEndpoints.table

@description('Primary queue service endpoint')
output storageQueueEndpoint string = storageAccount.properties.primaryEndpoints.queue

@description('Primary file service endpoint')
output storageFileEndpoint string = storageAccount.properties.primaryEndpoints.file