// ============================================================================
// Module: Monitoring Reference
// References Log Analytics and App Insights created in Stage 1.
// ============================================================================

@description('Name of the Log Analytics workspace from Stage 1')
param logAnalyticsWorkspaceName string

@description('Name of the Application Insights resource from Stage 1')
param appInsightsName string

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2025-06-01' existing = {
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