// ============================================================================
// Module: Monitoring RBAC
// Assigns Monitoring Metrics Publisher to agent identity on App Insights
// Per policy MON-003: managed identity emits telemetry via RBAC
// ============================================================================

@description('Application Insights resource name')
param appInsightsName string

@description('Agent managed identity principal ID')
param agentIdentityPrincipalId string

// ============================================================================
// Variables
// ============================================================================

// Monitoring Metrics Publisher — allows pushing custom metrics and telemetry
var monitoringMetricsPublisherRoleId = '3913510d-42f4-4e42-8a64-420c390055eb'

// ============================================================================
// Reference existing Application Insights
// Note: Microsoft.Insights/components has no 2025-06-01 API version.
// Using 2020-02-02 which is the latest stable version for this resource type.
// ============================================================================

resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

// ============================================================================
// Agent Identity → Monitoring Metrics Publisher on App Insights
// ============================================================================

@description('Agent identity: Monitoring Metrics Publisher on Application Insights')
resource agentMonitoringPublisher 'Microsoft.Authorization/roleAssignments@2025-06-01' = {
  name: guid(appInsights.id, agentIdentityPrincipalId, monitoringMetricsPublisherRoleId)
  scope: appInsights
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', monitoringMetricsPublisherRoleId)
    principalId: agentIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}