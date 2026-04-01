// ============================================================================
// Module: Monitoring — Log Analytics Workspace + Application Insights
//
// API version notes:
// - Microsoft.OperationalInsights/workspaces: 2025-06-01 per project standard
// - Microsoft.Insights/components: 2020-02-02 — this is the latest stable API
//   version for Application Insights components. No 2025-06-01 exists for this
//   resource type. Using the only supported version.
// ============================================================================

@description('Azure region')
param location string

@description('Project identifier')
param project string

@description('Environment name')
param environment string

@description('Region short code')
param regionShort string

@description('Tags to apply')
param tags object

// ============================================================================
// Variables
// ============================================================================

var logAnalyticsName = 'pm-log-${project}-${environment}-${regionShort}'
var appInsightsName = 'pm-appi-${project}-${environment}-${regionShort}'

// ============================================================================
// Log Analytics Workspace
// ============================================================================

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2025-06-01' = {
  name: logAnalyticsName
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    workspaceCapping: {
      dailyQuotaGb: 5
    }
    features: {
      enableLogAccessUsingOnlyResourcePermissions: true
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

// ============================================================================
// Application Insights (workspace-based)
// API version 2020-02-02 is the latest stable for Microsoft.Insights/components.
// ============================================================================

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    IngestionMode: 'LogAnalytics'
    RetentionInDays: 30
    DisableLocalAuth: false
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Log Analytics workspace resource ID')
output logAnalyticsWorkspaceId string = logAnalytics.id

@description('Log Analytics workspace name')
output logAnalyticsWorkspaceName string = logAnalytics.name

@description('Log Analytics workspace customer ID (GUID for Container Apps Environment)')
output logAnalyticsCustomerId string = logAnalytics.properties.customerId

@description('Application Insights resource ID')
output appInsightsId string = appInsights.id

@description('Application Insights name')
output appInsightsName string = appInsights.name

@description('Application Insights connection string — sensitive, stored in Key Vault by orchestrator')
output appInsightsConnectionString string = appInsights.properties.ConnectionString