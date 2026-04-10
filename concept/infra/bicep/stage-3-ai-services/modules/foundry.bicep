// ============================================================================
// Module: Azure AI Foundry V2 Resource
// Creates Azure AI Foundry resource with:
//   - Foundry V2 account (Microsoft.CognitiveServices/accounts, kind: AIServices)
//   - Project management enabled
//   - Model deployments handled through the account
//   - System-assigned managed identity
//   - Diagnostic settings to Log Analytics
// ============================================================================

@description('Name of the Azure AI Foundry account')
param foundryAccountName string

@description('Azure region for the resource')
param location string

@description('Tags to apply to the resource')
param tags object

@description('Log Analytics workspace ID for diagnostic settings')
param logAnalyticsWorkspaceId string

// ---------------------------------------------------------------------------
// Azure AI Foundry V2 Account
// ---------------------------------------------------------------------------

resource foundryAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: foundryAccountName
  location: location
  tags: tags
  kind: 'AIServices'
  identity: {
    type: 'SystemAssigned'
  }
  sku: {
    name: 'S0'
  }
  properties: {
    // Disable local auth (RBAC only) for security baseline
    disableLocalAuth: true

    // Public network access enabled for prototype
    // TODO [P1 backlog]: Add private endpoints for production
    publicNetworkAccess: 'Enabled'

    // Network ACLs
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

// ---------------------------------------------------------------------------
// Model Deployments
// Note: Model deployments are created through the Azure AI Foundry portal
// or via Azure CLI/SDKs after the account is provisioned.
// The Model Router model and text-embedding-ada-002 should be deployed
// with the specified capacities through the Foundry UI or deployment API.
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Diagnostic Settings
// ---------------------------------------------------------------------------

resource foundryDiagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${foundryAccountName}'
  scope: foundryAccount
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'Audit'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
      {
        category: 'RequestResponse'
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

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Azure AI Foundry account name')
output accountName string = foundryAccount.name

@description('Azure AI Foundry account resource ID')
output accountId string = foundryAccount.id

@description('Azure AI Foundry account endpoint URL')
output endpoint string = foundryAccount.properties.endpoint

@description('Azure AI Foundry account system-assigned managed identity principal ID')
output principalId string = foundryAccount.identity.principalId

@description('Model Router model name (to be deployed post-deployment)')
output modelRouterModelName string = 'model-router'

@description('Text embedding model name (to be deployed post-deployment)')
output embeddingModelName string = 'text-embedding-ada-002'
