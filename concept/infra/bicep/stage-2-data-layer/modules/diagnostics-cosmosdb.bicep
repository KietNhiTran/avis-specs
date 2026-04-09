// ============================================================================
// Module: Diagnostic Settings for Cosmos DB
// [MON-003] Enable diagnostic settings on all PaaS resources
// Captures: DataPlaneRequests, QueryRuntimeStatistics, PartitionKeyStatistics, PartitionKeyRUConsumption
// ============================================================================

@description('Name of the Cosmos DB account to configure diagnostics on')
param cosmosAccountName string

@description('Resource ID of the Log Analytics workspace to send logs to')
param logAnalyticsWorkspaceId string

// ---------------------------------------------------------------------------
// Reference existing Cosmos DB account
// ---------------------------------------------------------------------------

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' existing = {
  name: cosmosAccountName
}

// ---------------------------------------------------------------------------
// Diagnostic Settings — Cosmos DB Account
// ---------------------------------------------------------------------------

resource cosmosDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${cosmosAccountName}'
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

@description('Diagnostic setting resource ID')
output diagnosticSettingId string = cosmosDiag.id
