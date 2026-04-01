// ============================================================================
// Module: Azure Cosmos DB Account (Serverless, NoSQL API)
//
// Security posture:
//   - disableLocalAuth: true — Entra RBAC only, no keys
//   - Cosmos DB SQL role assignment for managed identity (Data Contributor)
//   - TLS 1.2 minimum
//   - Diagnostic settings to Log Analytics
//
// BCP-008 compliance:
//   Because disableLocalAuth is true, this module MUST also create the
//   Cosmos DB SQL role assignment for the managed identity. Without this,
//   no application can authenticate to the database.
//
// Containers (6 total):
//   farmer-profiles  (/farmerId) — persistent
//   buyer-profiles   (/buyerId)  — persistent
//   conversations    (/farmerId) — 30-day TTL (2592000s)
//   matching-records (/farmerId) — 30-day TTL (2592000s)
//   alert-records    (/regionId) — 90-day TTL (7776000s)
//   agent-registry   (/agentId)  — persistent
// ============================================================================

@description('Cosmos DB account name')
param name string

@description('Database name')
param databaseName string

@description('Azure region')
param location string

@description('Tags to apply')
param tags object = {}

@description('Principal ID of the user-assigned managed identity for Cosmos DB SQL RBAC')
param managedIdentityPrincipalId string

@description('Log Analytics workspace resource ID for diagnostic settings')
param logAnalyticsWorkspaceId string

// ---------------------------------------------------------------------------
// Cosmos DB Account
// ---------------------------------------------------------------------------

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2025-06-01' = {
  name: name
  location: location
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    capabilities: [
      { name: 'EnableServerless' }
    ]
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    disableLocalAuth: true
    locations: [
      {
        locationName: location
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
    publicNetworkAccess: 'Enabled'
    enableFreeTier: false
    minimalTlsVersion: 'Tls12'
    disableKeyBasedMetadataWriteAccess: false
  }
}

// ---------------------------------------------------------------------------
// SQL Database
// ---------------------------------------------------------------------------

resource database 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2025-06-01' = {
  parent: cosmosAccount
  name: databaseName
  properties: {
    resource: {
      id: databaseName
    }
  }
}

// ---------------------------------------------------------------------------
// Containers
// ---------------------------------------------------------------------------

resource farmerProfiles 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: database
  name: 'farmer-profiles'
  properties: {
    resource: {
      id: 'farmer-profiles'
      partitionKey: {
        paths: ['/farmerId']
        kind: 'Hash'
        version: 2
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [{ path: '/*' }]
        excludedPaths: [{ path: '/"_etag"/?' }]
      }
    }
  }
}

resource buyerProfiles 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: database
  name: 'buyer-profiles'
  properties: {
    resource: {
      id: 'buyer-profiles'
      partitionKey: {
        paths: ['/buyerId']
        kind: 'Hash'
        version: 2
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [{ path: '/*' }]
        excludedPaths: [{ path: '/"_etag"/?' }]
      }
    }
  }
}

resource conversations 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: database
  name: 'conversations'
  properties: {
    resource: {
      id: 'conversations'
      partitionKey: {
        paths: ['/farmerId']
        kind: 'Hash'
        version: 2
      }
      defaultTtl: 2592000
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [{ path: '/*' }]
        excludedPaths: [{ path: '/"_etag"/?' }]
      }
    }
  }
}

resource matchingRecords 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: database
  name: 'matching-records'
  properties: {
    resource: {
      id: 'matching-records'
      partitionKey: {
        paths: ['/farmerId']
        kind: 'Hash'
        version: 2
      }
      defaultTtl: 2592000
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [{ path: '/*' }]
        excludedPaths: [{ path: '/"_etag"/?' }]
      }
    }
  }
}

resource alertRecords 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: database
  name: 'alert-records'
  properties: {
    resource: {
      id: 'alert-records'
      partitionKey: {
        paths: ['/regionId']
        kind: 'Hash'
        version: 2
      }
      defaultTtl: 7776000
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [{ path: '/*' }]
        excludedPaths: [{ path: '/"_etag"/?' }]
      }
    }
  }
}

resource agentRegistryContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2025-06-01' = {
  parent: database
  name: 'agent-registry'
  properties: {
    resource: {
      id: 'agent-registry'
      partitionKey: {
        paths: ['/agentId']
        kind: 'Hash'
        version: 2
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [{ path: '/*' }]
        excludedPaths: [{ path: '/"_etag"/?' }]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Cosmos DB SQL Role Assignment (BCP-008: MANDATORY with disableLocalAuth)
//
// Uses Cosmos DB's built-in SQL role definition for Data Contributor.
// This is NOT an Azure RBAC role — it is a Cosmos DB-specific data-plane role
// assigned via Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments.
//
// Built-in Role Definition IDs:
//   00000000-0000-0000-0000-000000000001 = Cosmos DB Built-in Data Reader
//   00000000-0000-0000-0000-000000000002 = Cosmos DB Built-in Data Contributor
//
// Scope: Account level (all databases and containers)
// ---------------------------------------------------------------------------

var cosmosDataContributorRoleId = '00000000-0000-0000-0000-000000000002'

resource cosmosRoleAssignment 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2025-06-01' = {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, managedIdentityPrincipalId, cosmosDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDataContributorRoleId}'
    principalId: managedIdentityPrincipalId
    scope: cosmosAccount.id
  }
}

// ---------------------------------------------------------------------------
// Diagnostic Settings
//
// NOTE: Microsoft.Insights/diagnosticSettings does not have a 2025-06-01
// API version. 2021-05-01-preview is the current widely-used stable version
// for this resource type. This is a known deviation from the project-wide
// API version pin and is documented as acceptable.
// ---------------------------------------------------------------------------

resource diagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${name}'
  scope: cosmosAccount
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'DataPlaneRequests'
        enabled: true
      }
      {
        category: 'QueryRuntimeStatistics'
        enabled: true
      }
      {
        category: 'PartitionKeyStatistics'
        enabled: true
      }
      {
        category: 'PartitionKeyRUConsumption'
        enabled: true
      }
      {
        category: 'ControlPlaneRequests'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'Requests'
        enabled: true
      }
    ]
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Cosmos DB account resource ID')
output accountId string = cosmosAccount.id

@description('Cosmos DB account name')
output accountName string = cosmosAccount.name

@description('Cosmos DB account endpoint (HTTPS)')
output endpoint string = cosmosAccount.properties.documentEndpoint

@description('Cosmos DB database name')
output databaseName string = database.name