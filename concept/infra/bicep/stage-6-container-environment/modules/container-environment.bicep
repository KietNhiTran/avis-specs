// ============================================================================
// Module: Container Apps Managed Environment
// Creates a Consumption-plan Container Apps Environment with Log Analytics
// ============================================================================

@description('Name of the Container Apps Environment')
param name string

@description('Azure region for the resource')
param location string

@description('Tags to apply to the resource')
param tags object = {}

@description('Log Analytics workspace customer ID (workspace GUID)')
param logAnalyticsCustomerId string

@description('Log Analytics workspace shared key for log ingestion')
@secure()
param logAnalyticsSharedKey string

@description('Log Analytics workspace resource ID for diagnostic settings')
param logAnalyticsWorkspaceId string

// ============================================================================
// Container Apps Environment
// ============================================================================
// NOTE: Microsoft.App/managedEnvironments@2025-06-01 does not exist.
// Nearest GA version is 2025-01-01. Using that instead.
// See: https://learn.microsoft.com/en-us/azure/templates/microsoft.app/managedenvironments

resource containerAppsEnvironment 'Microsoft.App/managedEnvironments@2025-01-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalyticsCustomerId
        sharedKey: logAnalyticsSharedKey
      }
    }
    zoneRedundant: false
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}

// ============================================================================
// Diagnostic Settings
// ============================================================================
// NOTE: Microsoft.Insights/diagnosticSettings@2025-06-01 does not exist.
// Using 2021-05-01-preview which is the latest available version for this
// extension resource type.

resource diagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${name}'
  scope: containerAppsEnvironment
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'ContainerAppConsoleLogs'
        enabled: true
      }
      {
        category: 'ContainerAppSystemLogs'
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

// ============================================================================
// Outputs
// ============================================================================

@description('Container Apps Environment resource ID')
output id string = containerAppsEnvironment.id

@description('Container Apps Environment name')
output name string = containerAppsEnvironment.name

@description('Default domain for Container Apps in this environment')
output defaultDomain string = containerAppsEnvironment.properties.defaultDomain

@description('Static IP address of the Container Apps Environment')
output staticIp string = containerAppsEnvironment.properties.staticIp