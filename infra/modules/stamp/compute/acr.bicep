// ============================================================================
// Module: Azure Container Registry (ACR)
// ============================================================================
// Deploys Azure Container Registry with Basic SKU, system-assigned managed
// identity, admin access disabled (MI-only pull), and diagnostic logging.
//
// Security: Admin credentials disabled [SEC-001], RBAC-only access
// ============================================================================

@description('Name of the Azure Container Registry')
param acrName string

@description('Azure region for the ACR')
param location string

@description('Tags to apply to the ACR')
param tags object

@description('Log Analytics workspace resource ID for diagnostic logs')
param logAnalyticsWorkspaceId string

// ============================================================================
// Azure Container Registry
// ============================================================================

resource containerRegistry 'Microsoft.ContainerRegistry/registries@2023-11-01-preview' = {
  name: acrName
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    adminUserEnabled: false  // [SEC-001] Admin credentials disabled — use MI for pull
    publicNetworkAccess: 'Enabled'
    networkRuleBypassOptions: 'AzureServices'
    zoneRedundancy: 'Disabled'  // Basic SKU does not support zone redundancy
  }
}

// ============================================================================
// Diagnostic Settings — send logs to Log Analytics
// ============================================================================

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: containerRegistry
  name: 'acr-diagnostics'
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

@description('ACR resource ID')
output acrId string = containerRegistry.id

@description('ACR name')
output acrName string = containerRegistry.name

@description('ACR login server (FQDN)')
output acrLoginServer string = containerRegistry.properties.loginServer

@description('ACR system-assigned managed identity principal ID')
output acrPrincipalId string = containerRegistry.identity.principalId
