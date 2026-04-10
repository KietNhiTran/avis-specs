// ============================================================================
// Module: Azure Container Apps Environment
// ============================================================================
// Deploys a Container Apps Environment on the Consumption workload profile,
// with diagnostic logging to Log Analytics.
//
// The Environment is a shared hosting boundary for all Container Apps in
// this stage (Orchestrator, Climate, Market, Dashboard).
// ============================================================================

@description('Name of the Container Apps Environment')
param environmentName string

@description('Azure region for the environment')
param location string

@description('Tags to apply to the environment')
param tags object

@description('Log Analytics workspace resource ID for environment logs and diagnostics')
param logAnalyticsWorkspaceId string

@description('Log Analytics workspace customer ID (for logs destination)')
param logAnalyticsCustomerId string

@description('Log Analytics workspace shared key (for logs destination)')
@secure()
param logAnalyticsSharedKey string

// ============================================================================
// Container Apps Environment
// ============================================================================

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: environmentName
  location: location
  tags: tags
  properties: {
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalyticsCustomerId
        sharedKey: logAnalyticsSharedKey
      }
    }
    zoneRedundant: false  // Consumption plan — zone redundancy not applicable
  }
}

// ============================================================================
// Diagnostic Settings — send environment metrics/logs to Log Analytics
// ============================================================================

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: environment
  name: 'cae-diagnostics'
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        categoryGroup: 'allLogs'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Container Apps Environment resource ID')
output environmentId string = environment.id

@description('Container Apps Environment name')
output environmentName string = environment.name

@description('Container Apps Environment default domain (for ingress)')
output defaultDomain string = environment.properties.defaultDomain
