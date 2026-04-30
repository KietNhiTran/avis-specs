// ============================================================================
// Module: RBAC Role Assignments for Container Apps → Application Insights
// ============================================================================
// Note: This module must be deployed with targetScope matching the App Insights RG
// ============================================================================

targetScope = 'resourceGroup'

@description('Application Insights name')
param appInsightsName string

@description('Container App principal IDs (array)')
param principalIds array

// RBAC Role Definition ID: Monitoring Metrics Publisher
var monitoringMetricsPublisherRoleId = '3913510d-42f4-4e42-8a64-420c390055eb'

// RBAC Role Definition ID: Monitoring Reader (for Dashboard App Insights queries)
var monitoringReaderRoleId = '43d0d8ad-25c7-4714-9337-8ba259a9fe05'

// RBAC Role Definition ID: Log Analytics Reader (for Dashboard KQL queries via workspace)
var logAnalyticsReaderRoleId = '73c42c96-874c-492b-b04d-ab87d138a893'

@description('Dashboard Container App principal ID (needs Monitoring Reader + Log Analytics Reader)')
param dashboardPrincipalId string = ''

@description('Log Analytics workspace name (in same RG as App Insights)')
param logAnalyticsWorkspaceName string = ''

// Reference existing Application Insights (in current RG)
resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

// Create role assignments for each principal
resource metricsPublisherAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (principalId, i) in principalIds: {
  name: guid(appInsights.id, principalId, monitoringMetricsPublisherRoleId)
  scope: appInsights
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', monitoringMetricsPublisherRoleId)
    principalId: principalId
    principalType: 'ServicePrincipal'
    description: 'Container App: Monitoring Metrics Publisher'
  }
}]

output roleAssignmentIds array = [for i in range(0, length(principalIds)): metricsPublisherAssignments[i].id]

// --- Monitoring Reader for Dashboard (App Insights KQL queries) ---

resource dashboardMonitoringReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(dashboardPrincipalId)) {
  name: guid(appInsights.id, dashboardPrincipalId, monitoringReaderRoleId)
  scope: appInsights
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', monitoringReaderRoleId)
    principalId: dashboardPrincipalId
    principalType: 'ServicePrincipal'
    description: 'Dashboard: Monitoring Reader for App Insights queries'
  }
}

// --- Log Analytics Reader for Dashboard (KQL queries via workspace ID) ---

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = if (!empty(logAnalyticsWorkspaceName)) {
  name: logAnalyticsWorkspaceName
}

resource dashboardLogAnalyticsReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(dashboardPrincipalId) && !empty(logAnalyticsWorkspaceName)) {
  name: guid(logAnalyticsWorkspace.id, dashboardPrincipalId, logAnalyticsReaderRoleId)
  scope: logAnalyticsWorkspace
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', logAnalyticsReaderRoleId)
    principalId: dashboardPrincipalId
    principalType: 'ServicePrincipal'
    description: 'Dashboard: Log Analytics Reader for KQL queries'
  }
}
