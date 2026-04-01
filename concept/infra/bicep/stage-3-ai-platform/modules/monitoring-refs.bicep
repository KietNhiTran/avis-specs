// ============================================================================
// Module: Monitoring References
// Retrieves existing monitoring resources from the monitoring resource group.
//
// API Version Notes:
//   - Microsoft.Insights/components: latest stable is 2020-02-02
//   - Microsoft.OperationalInsights/workspaces: using 2023-09-01
//   These are 'existing' references only — API version mismatch is minimal risk.
// ============================================================================

@description('Name of the Log Analytics workspace')
param logAnalyticsWorkspaceName string

@description('Name of the Application Insights resource')
param appInsightsName string

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

@description('Log Analytics workspace resource ID')
output logAnalyticsWorkspaceId string = logAnalytics.id

@description('Application Insights resource ID')
output appInsightsId string = appInsights.id

@description('Application Insights connection string')
output appInsightsConnectionString string = appInsights.properties.ConnectionString