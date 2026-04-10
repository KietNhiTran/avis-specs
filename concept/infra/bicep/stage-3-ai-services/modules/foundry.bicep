// ============================================================================
// Module: Azure AI Foundry V2 Resource
// Creates Azure AI Foundry resource with:
//   - Foundry V2 account (Microsoft.CognitiveServices/accounts, kind: AIServices)
//   - GPT-4o model deployment for LLM reasoning
//   - Text embedding model deployment for RAG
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
// ---------------------------------------------------------------------------

// GPT-4o deployment - primary LLM for agent reasoning and orchestration
// GlobalStandard SKU required — Standard SKU is not available for gpt-4o in southeastasia
resource gpt4oDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = {
  parent: foundryAccount
  name: 'gpt-4o'
  sku: {
    name: 'GlobalStandard'
    capacity: 10
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4o'
      version: '2024-08-06'
    }
    raiPolicyName: 'Microsoft.Default'
    versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
  }
}

// Text embedding model deployment for RAG and semantic search
// GlobalStandard SKU required — Standard SKU is not available for text-embedding-ada-002 in southeastasia
resource textEmbeddingDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = {
  parent: foundryAccount
  name: 'text-embedding-ada-002'
  sku: {
    name: 'GlobalStandard'
    capacity: 120
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'text-embedding-ada-002'
      version: '2'
    }
    raiPolicyName: 'Microsoft.Default'
    versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
  }
  dependsOn: [
    gpt4oDeployment
  ]
}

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

@description('GPT-4o deployment name')
output modelRouterDeploymentName string = gpt4oDeployment.name

@description('Text embedding deployment name')
output embeddingDeploymentName string = textEmbeddingDeployment.name
