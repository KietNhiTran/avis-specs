// ──────────────────────────────────────────────────────────────────────────────
// Module:  Azure Monitor (Log Analytics + Application Insights)
// Purpose: Centralised observability for AVIS platform and agents
//          (FR-013 – platform health, FR-014 – agent health dashboard,
//           FR-015 – structured logging, FR-016 – alert rules)
// Task:    T010 (Phase 2)
// ──────────────────────────────────────────────────────────────────────────────

@description('Base name for monitoring resources.')
param name string

@description('Azure region for the resource.')
param location string

@description('Resource tags.')
param tags object = {}

@description('Log Analytics workspace retention in days.')
@minValue(30)
@maxValue(730)
param retentionDays int = 90

// ── Log Analytics Workspace ──────────────────────────────────────────────────

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${name}-law'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: retentionDays
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

// ── Application Insights ─────────────────────────────────────────────────────

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${name}-ai'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    IngestionMode: 'LogAnalytics'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('Resource ID of the Log Analytics workspace.')
output logAnalyticsWorkspaceId string = logAnalytics.id

@description('Log Analytics workspace customer ID (for Container Apps binding).')
output logAnalyticsCustomerId string = logAnalytics.properties.customerId

@description('Log Analytics workspace shared key.')
output logAnalyticsSharedKey string = logAnalytics.listKeys().primarySharedKey

@description('Resource ID of Application Insights.')
output appInsightsId string = appInsights.id

@description('Application Insights instrumentation key.')
output appInsightsInstrumentationKey string = appInsights.properties.InstrumentationKey

@description('Application Insights connection string.')
output appInsightsConnectionString string = appInsights.properties.ConnectionString
