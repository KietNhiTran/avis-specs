// ──────────────────────────────────────────────────────────────────────────────
// Module:  Azure Monitor (Log Analytics + Application Insights)
// Purpose: Centralised observability for AVIS platform and agents
//          (FR-013 – platform health, FR-014 – agent health dashboard,
//           FR-015 – structured logging, FR-016 – alert rules)
// Tasks:   T010 (Phase 2), T044 (Phase 5 — US3)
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

@description('Email address for alert notifications.')
param alertEmail string = ''

@description('Webhook URL for alert notifications.')
param alertWebhookUrl string = ''

@description('Service Bus namespace resource ID for alert scoping.')
param serviceBusNamespaceId string = ''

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

// ── Alert Rules (T044 — Phase 5 — US3) ──────────────────────────────────────

// Action Group for alert notifications (FR-034)
resource actionGroup 'Microsoft.Insights/actionGroups@2023-01-01' = if (!empty(alertEmail) || !empty(alertWebhookUrl)) {
  name: '${name}-ag'
  location: 'global'
  tags: tags
  properties: {
    groupShortName: 'AvisAlerts'
    enabled: true
    emailReceivers: !empty(alertEmail) ? [
      {
        name: 'ops-email'
        emailAddress: alertEmail
        useCommonAlertSchema: true
      }
    ] : []
    webhookReceivers: !empty(alertWebhookUrl) ? [
      {
        name: 'ops-webhook'
        serviceUri: alertWebhookUrl
        useCommonAlertSchema: true
      }
    ] : []
  }
}

// Agent error state alert — fires when any agent enters error state
resource agentErrorAlert 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: '${name}-agent-error-alert'
  location: location
  tags: tags
  properties: {
    displayName: 'AVIS Agent Error State'
    description: 'An agent has entered error state — investigate heartbeat failure or runtime exception.'
    severity: 2
    enabled: true
    scopes: [
      logAnalytics.id
    ]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT5M'
    criteria: {
      allOf: [
        {
          query: 'customMetrics | where name == "avis.agent.status" and valueSum <= 0 | summarize count() by tostring(customDimensions["agent.id"]), bin(timestamp, 5m)'
          timeAggregation: 'Count'
          operator: 'GreaterThan'
          threshold: 0
        }
      ]
    }
    actions: {
      actionGroups: (!empty(alertEmail) || !empty(alertWebhookUrl)) ? [
        actionGroup.id
      ] : []
    }
  }
}

// Service Bus queue depth >80% threshold alert (FR-009a)
resource queueDepthAlert 'Microsoft.Insights/metricAlerts@2018-03-01' = if (!empty(serviceBusNamespaceId)) {
  name: '${name}-queue-depth-alert'
  location: 'global'
  tags: tags
  properties: {
    description: 'Service Bus topic queue depth exceeds 80% of capacity.'
    severity: 2
    enabled: true
    scopes: [
      serviceBusNamespaceId
    ]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT15M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'QueueDepthHigh'
          metricName: 'ActiveMessages'
          operator: 'GreaterThan'
          threshold: 1000
          timeAggregation: 'Average'
          criterionType: 'StaticThresholdCriterion'
        }
      ]
    }
    actions: (!empty(alertEmail) || !empty(alertWebhookUrl)) ? [
      {
        actionGroupId: actionGroup.id
      }
    ] : []
  }
}

// Dead-letter queue growth alert (FR-028)
resource deadLetterAlert 'Microsoft.Insights/metricAlerts@2018-03-01' = if (!empty(serviceBusNamespaceId)) {
  name: '${name}-dead-letter-alert'
  location: 'global'
  tags: tags
  properties: {
    description: 'Dead-letter queue is growing — messages are failing to be processed.'
    severity: 1
    enabled: true
    scopes: [
      serviceBusNamespaceId
    ]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT15M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'DeadLetterGrowth'
          metricName: 'DeadletteredMessages'
          operator: 'GreaterThan'
          threshold: 10
          timeAggregation: 'Total'
          criterionType: 'StaticThresholdCriterion'
        }
      ]
    }
    actions: (!empty(alertEmail) || !empty(alertWebhookUrl)) ? [
      {
        actionGroupId: actionGroup.id
      }
    ] : []
  }
}

// Delivery failure rate alert
resource deliveryFailureAlert 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: '${name}-delivery-failure-alert'
  location: location
  tags: tags
  properties: {
    displayName: 'AVIS Message Delivery Failures'
    description: 'Message delivery failure rate is elevated.'
    severity: 2
    enabled: true
    scopes: [
      logAnalytics.id
    ]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT15M'
    criteria: {
      allOf: [
        {
          query: 'customEvents | where name == "MessageDeliveryFailure" | summarize count() by bin(timestamp, 5m)'
          timeAggregation: 'Count'
          operator: 'GreaterThan'
          threshold: 5
        }
      ]
    }
    actions: {
      actionGroups: (!empty(alertEmail) || !empty(alertWebhookUrl)) ? [
        actionGroup.id
      ] : []
    }
  }
}
