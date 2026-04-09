// ============================================================================
// Module: Azure OpenAI Account
// Creates Azure OpenAI account with:
//   - Model Router deployment (gpt-4o, 30K TPM)
//   - text-embedding-ada-002 deployment (120K TPM)
//   - Local auth disabled (Entra RBAC only)
//   - System-assigned managed identity
//   - Diagnostic settings to Log Analytics
// ============================================================================

@description('Name of the Azure OpenAI account')
param accountName string

@description('Azure region for the Azure OpenAI account')
param location string

@description('Tags to apply to the resource')
param tags object

@description('Log Analytics workspace ID for diagnostic settings')
param logAnalyticsWorkspaceId string

@description('Model Router SKU name')
param modelRouterSku string = 'S0'

@description('Model Router deployment capacity (TPM in thousands)')
param modelRouterCapacity int = 30

@description('Text embedding deployment capacity (TPM in thousands)')
param embeddingCapacity int = 120

// ---------------------------------------------------------------------------
// Azure OpenAI Account
// ---------------------------------------------------------------------------

resource openaiAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: accountName
  location: location
  tags: tags
  kind: 'OpenAI'
  sku: {
    name: modelRouterSku
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    // Disable local authentication — all access via Entra RBAC
    disableLocalAuth: true

    // Public network access enabled for prototype
    // TODO [P1 backlog]: Add private endpoints for production
    publicNetworkAccess: 'Enabled'

    // Custom subdomain required for AAD authentication
    customSubDomainName: accountName

    // Network ACLs — Allow for prototype
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

// ---------------------------------------------------------------------------
// Model Deployments
// ---------------------------------------------------------------------------

@description('Model Router deployment (gpt-4o with dynamic model selection)')
resource modelRouterDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = {
  parent: openaiAccount
  name: 'model-router'
  sku: {
    name: 'Standard'
    capacity: modelRouterCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4o'
      version: '2024-08-06'  // Latest stable version
    }
    versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    raiPolicyName: 'Microsoft.Default'
  }
}

@description('Text embedding deployment (text-embedding-ada-002)')
resource embeddingDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = {
  parent: openaiAccount
  name: 'text-embedding-ada-002'
  sku: {
    name: 'Standard'
    capacity: embeddingCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'text-embedding-ada-002'
      version: '2'
    }
    versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
    raiPolicyName: 'Microsoft.Default'
  }
  dependsOn: [
    modelRouterDeployment
  ]
}

// ---------------------------------------------------------------------------
// Diagnostic Settings
// ---------------------------------------------------------------------------

resource diagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${accountName}'
  scope: openaiAccount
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

@description('Azure OpenAI account name')
output accountName string = openaiAccount.name

@description('Azure OpenAI account resource ID')
output accountId string = openaiAccount.id

@description('Azure OpenAI endpoint URL')
output endpoint string = openaiAccount.properties.endpoint

@description('Azure OpenAI system-assigned managed identity principal ID')
output principalId string = openaiAccount.identity.principalId

@description('Model Router deployment name')
output modelRouterDeploymentName string = modelRouterDeployment.name

@description('Text embedding deployment name')
output embeddingDeploymentName string = embeddingDeployment.name
