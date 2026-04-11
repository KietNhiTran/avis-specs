// ============================================================================
// Module: Azure API Management (APIM)
// ============================================================================
// Deploys Azure API Management with Developer SKU (1 unit), system-assigned
// managed identity, HTTPS-only protocol, and diagnostic logging.
//
// APIM acts as the AI Gateway for Azure AI Foundry V2 pass-through scenarios.
// ============================================================================

@description('Name of the API Management instance')
param apimName string

@description('Azure region for APIM')
param location string

@description('Tags to apply to APIM')
param tags object

@description('Publisher name (organization)')
param publisherName string

@description('Publisher email address')
param publisherEmail string

@description('Log Analytics workspace resource ID for diagnostic logs')
param logAnalyticsWorkspaceId string

// ============================================================================
// Azure API Management
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2023-09-01-preview' = {
  name: apimName
  location: location
  tags: tags
  sku: {
    name: 'Developer'
    capacity: 1
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publisherName: publisherName
    publisherEmail: publisherEmail
    customProperties: {
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Tls10': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Tls11': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Ssl30': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Backend.Protocols.Tls10': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Backend.Protocols.Tls11': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Backend.Protocols.Ssl30': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Protocols.Server.Http2': 'True'
    }
    virtualNetworkType: 'None'  // External VNET integration deferred (architectural decision)
  }
}

// ============================================================================
// Diagnostic Settings — send APIM metrics/logs to Log Analytics
// ============================================================================

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: apim
  name: 'apim-diagnostics'
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        categoryGroup: 'allLogs'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('APIM resource ID')
output apimId string = apim.id

@description('APIM name')
output apimName string = apim.name

@description('APIM gateway URL (https://<name>.azure-api.net)')
output apimGatewayUrl string = apim.properties.gatewayUrl

@description('APIM management API URL')
output apimManagementApiUrl string = apim.properties.managementApiUrl

@description('APIM system-assigned managed identity principal ID')
output apimPrincipalId string = apim.identity.principalId
