// ============================================================================
// Module: Monitoring — Log Analytics + Application Insights
// ============================================================================
// Creates the centralised observability stack:
//   - Log Analytics Workspace (PerGB2018 with daily cap)
//   - Application Insights (workspace-based, OpenTelemetry ingestion)
//
// API Version Notes:
//   - Microsoft.OperationalInsights/workspaces: 2023-09-01 (latest stable GA)
//   - Microsoft.Insights/components: 2020-02-02 (latest stable GA — no newer
//     version exists; confirmed via Microsoft Learn documentation)
//
// All downstream stages route diagnostic settings to this workspace.
// Container Apps emit OpenTelemetry traces to Application Insights.
// ============================================================================

@description('Azure region for monitoring resources')
param location string

@description('Log Analytics workspace name')
param logAnalyticsName string

@description('Application Insights resource name')
param appInsightsName string

@description('Log Analytics retention in days')
@minValue(30)
@maxValue(730)
param retentionDays int = 30

@description('Log Analytics daily ingestion quota in GB')
@minValue(1)
@maxValue(10)
param dailyQuotaGb int = 1

@description('Tags to apply to all resources')
param tags object = {}

// ============================================================================
// Resources
// ============================================================================

@description('Central Log Analytics workspace — all PaaS diagnostic logs route here')
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logAnalyticsName
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: retentionDays
    workspaceCapping: {
      dailyQuotaGb: dailyQuotaGb
    }
    features: {
      enableLogAccessUsingOnlyResourcePermissions: true
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

@description('Application Insights — workspace-based, OpenTelemetry ingestion for all Container Apps')
resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    IngestionMode: 'LogAnalytics'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
    RetentionInDays: retentionDays
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Log Analytics workspace name')
output logAnalyticsWorkspaceName string = logAnalytics.name

@description('Log Analytics workspace resource ID')
output logAnalyticsWorkspaceId string = logAnalytics.id

@description('Log Analytics workspace customer ID (for KQL queries via SDK)')
output logAnalyticsCustomerId string = logAnalytics.properties.customerId

@description('Log Analytics workspace shared key (for Container Apps Environment)')
@secure()
output logAnalyticsSharedKey string = logAnalytics.listKeys().primarySharedKey

@description('Application Insights resource name')
output appInsightsName string = appInsights.name

@description('Application Insights resource ID')
output appInsightsId string = appInsights.id

@description('Application Insights connection string')
output appInsightsConnectionString string = appInsights.properties.ConnectionString

@description('Application Insights instrumentation key (legacy)')
output appInsightsInstrumentationKey string = appInsights.properties.InstrumentationKey