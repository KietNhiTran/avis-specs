// ============================================================================
// Module: Diagnostic Settings for APIM
// Routes GatewayLogs, WebSocketConnectionLogs, and AllMetrics to Log Analytics.
//
// NOTE: retentionPolicy is deprecated in newer diagnostic settings API versions.
//       Log retention is managed at the Log Analytics workspace level (30 days
//       configured in Stage 1 Foundation).
// ============================================================================

@description('Name of the APIM instance to attach diagnostics to')
param apimName string

@description('Log Analytics workspace resource ID')
param logAnalyticsWorkspaceId string

// Reference the APIM instance created in this stage
resource apim 'Microsoft.ApiManagement/service@2025-06-01' existing = {
  name: apimName
}

resource diagnosticSetting 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-apim-avis'
  scope: apim
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'GatewayLogs'
        enabled: true
      }
      {
        category: 'WebSocketConnectionLogs'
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

@description('Diagnostic setting resource ID')
output id string = diagnosticSetting.id