// ============================================================================
// Module: Azure Cosmos DB Account with NoSQL API
// Creates Cosmos DB serverless account with 6 containers for AVIS platform
// [DB-001] Serverless capacity mode — no provisioned throughput for prototype
// [DB-002] Local authentication disabled — Entra RBAC only
// [DB-003] All six containers with correct partition keys
// ============================================================================

@description('Name of the Cosmos DB account')
param cosmosAccountName string

@description('Azure region for the Cosmos DB account')
param location string

@description('Tags to apply to the Cosmos DB account')
param tags object

@description('Name of the Cosmos DB database')
param databaseName string = 'avis-db'

// ---------------------------------------------------------------------------
// Cosmos DB Account — Serverless, NoSQL API, Local Auth Disabled
// ---------------------------------------------------------------------------

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' = {
  name: cosmosAccountName
  location: location
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    // [DB-001] Serverless capacity mode
    capabilities: [
      {
        name: 'EnableServerless'
      }
    ]

    // [DB-002] Disable local (key-based) authentication — Entra RBAC only
    disableLocalAuth: true

    // NoSQL API (default)
    databaseAccountOfferType: 'Standard'

    // Single region for prototype
    locations: [
      {
        locationName: location
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]

    // Consistency level — Session is default and appropriate for AVIS
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }

    // Public network access — enabled for prototype
    publicNetworkAccess: 'Enabled'

    // Network ACL bypass for Azure services
    networkAclBypass: 'AzureServices'

    // Backup — Continuous for prototype (enables point-in-time restore)
    backupPolicy: {
      type: 'Continuous'
      continuousModeProperties: {
        tier: 'Continuous7Days'
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Cosmos DB Database
// ---------------------------------------------------------------------------

resource database 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2024-11-15' = {
  parent: cosmosAccount
  name: databaseName
  properties: {
    resource: {
      id: databaseName
    }
  }
}

// ---------------------------------------------------------------------------
// Container 1: farmer-profiles
// Partition key: /farmerId
// Purpose: Farmer profiles, crop history, location data
// ---------------------------------------------------------------------------

resource farmerProfilesContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'farmer-profiles'
  properties: {
    resource: {
      id: 'farmer-profiles'
      partitionKey: {
        paths: [
          '/farmerId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Container 2: buyer-profiles
// Partition key: /buyerId
// Purpose: Buyer profiles, purchase requirements, preferences
// ---------------------------------------------------------------------------

resource buyerProfilesContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'buyer-profiles'
  properties: {
    resource: {
      id: 'buyer-profiles'
      partitionKey: {
        paths: [
          '/buyerId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Container 3: conversations
// Partition key: /farmerId
// Purpose: Chat history between farmers and agents/buyers
// ---------------------------------------------------------------------------

resource conversationsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'conversations'
  properties: {
    resource: {
      id: 'conversations'
      partitionKey: {
        paths: [
          '/farmerId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
      // TTL enabled for conversation pruning (30 days)
      defaultTtl: 2592000
    }
  }
}

// ---------------------------------------------------------------------------
// Container 4: matching-records
// Partition key: /matchId
// Purpose: Farmer-buyer matching results from orchestrator
// ---------------------------------------------------------------------------

resource matchingRecordsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'matching-records'
  properties: {
    resource: {
      id: 'matching-records'
      partitionKey: {
        paths: [
          '/matchId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Container 5: alert-records
// Partition key: /regionId
// Purpose: Climate and market alerts by region
// ---------------------------------------------------------------------------

resource alertRecordsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'alert-records'
  properties: {
    resource: {
      id: 'alert-records'
      partitionKey: {
        paths: [
          '/regionId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
      // TTL enabled for alert expiry (90 days)
      defaultTtl: 7776000
    }
  }
}

// ---------------------------------------------------------------------------
// Container 6: conversation-history
// Partition key: /session_id
// Purpose: Agent Framework conversation history (per-message storage)
// ---------------------------------------------------------------------------

resource conversationHistoryContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'conversation-history'
  properties: {
    resource: {
      id: 'conversation-history'
      partitionKey: {
        paths: [
          '/session_id'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Container 7: weather-observations
// Partition key: /regionId
// Purpose: Simulated daily weather data consumed by Climate Risk Alert Agent
// ---------------------------------------------------------------------------

resource weatherObservationsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'weather-observations'
  properties: {
    resource: {
      id: 'weather-observations'
      partitionKey: {
        paths: [
          '/regionId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Container 8: agent-registry
// Partition key: /agentId
// Purpose: Agent-to-Agent (A2A) capability registry
// ---------------------------------------------------------------------------

resource agentRegistryContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'agent-registry'
  properties: {
    resource: {
      id: 'agent-registry'
      partitionKey: {
        paths: [
          '/agentId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Container 9: market-prices
// Partition key: /regionId
// Purpose: Daily commodity price data per region consumed by Market Intelligence Agent
// ---------------------------------------------------------------------------

resource marketPricesContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
  parent: database
  name: 'market-prices'
  properties: {
    resource: {
      id: 'market-prices'
      partitionKey: {
        paths: [
          '/regionId'
        ]
        kind: 'Hash'
      }
      indexingPolicy: {
        indexingMode: 'consistent'
        automatic: true
        includedPaths: [
          {
            path: '/*'
          }
        ]
        excludedPaths: [
          {
            path: '/"_etag"/?'
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Cosmos DB account resource ID')
output cosmosAccountId string = cosmosAccount.id

@description('Cosmos DB account name')
output cosmosAccountName string = cosmosAccount.name

@description('Cosmos DB account endpoint')
output cosmosAccountEndpoint string = cosmosAccount.properties.documentEndpoint

@description('Cosmos DB database name')
output databaseName string = database.name

@description('List of all container names created')
output containerNames array = [
  farmerProfilesContainer.name
  buyerProfilesContainer.name
  conversationsContainer.name
  matchingRecordsContainer.name
  alertRecordsContainer.name
  weatherObservationsContainer.name
  agentRegistryContainer.name
  marketPricesContainer.name
]
