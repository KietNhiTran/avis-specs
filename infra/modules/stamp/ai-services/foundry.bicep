// ============================================================================
// Module: Azure AI Foundry V2 Resource
// Creates Azure AI Foundry V2 resource (AIServices kind) with:
//   - Foundry project for agent services (project endpoint)
//   - GPT-4.1 model deployment for LLM reasoning
//   - Text embedding 3 large model deployment for RAG (3072 dimensions)
//   - Voice Live API capabilities (STT/TTS via WebSocket)
//   - System-assigned managed identity
//   - disableLocalAuth: true (zero-key architecture)
//   - Diagnostic settings to Log Analytics
//
// Voice Live API absorbs standalone Speech resource — see ADR:
// docs/decisions/2026-04-10-voice-live-replace-speech-service.md
// ============================================================================

@description('Name of the Azure AI Foundry account')
param foundryAccountName string

@description('Name of the Foundry project (child of account)')
param foundryProjectName string

@description('Azure region for the resource')
param location string

@description('Tags to apply to the resource')
param tags object

@description('Log Analytics workspace ID for diagnostic settings')
param logAnalyticsWorkspaceId string

// ---------------------------------------------------------------------------
// Azure AI Foundry V2 Account
// ---------------------------------------------------------------------------

resource foundryAccount 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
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
    // Custom subdomain is immutable once set — must be declared explicitly
    // on every re-deployment or ARM will attempt to null it (UpdatingCustomDomainNotAllowed)
    customSubDomainName: foundryAccountName

    // Enable Foundry V2 project management (required for child projects)
    allowProjectManagement: true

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

// GPT-4.1 deployment - primary LLM for agent reasoning and orchestration
// GlobalStandard SKU — gpt-4o/GlobalStandard not available in southeastasia; gpt-4.1 is the GA successor
resource gpt41Deployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundryAccount
  name: 'gpt-4.1'
  sku: {
    name: 'GlobalStandard'
    capacity: 100
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4.1'
      version: '2025-04-14'
    }
    raiPolicyName: 'Microsoft.Default'
    versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
  }
}

// Text embedding model deployment for RAG and semantic search
// text-embedding-3-large: latest embedding model with 3072 dimensions, better multilingual performance
// Standard (regional) SKU — embedding models are NOT available via GlobalStandard in southeastasia
resource textEmbeddingDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundryAccount
  name: 'text-embedding-3-large'
  sku: {
    name: 'Standard'
    capacity: 120
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'text-embedding-3-large'
      version: '1'
    }
    raiPolicyName: 'Microsoft.Default'
    versionUpgradeOption: 'OnceNewDefaultVersionAvailable'
  }
  dependsOn: [
    gpt41Deployment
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
// Foundry V2 Project (child of account)
// The project provides the project endpoint required by FoundryChatClient.
// Resource type: Microsoft.CognitiveServices/accounts/projects
// ---------------------------------------------------------------------------

resource foundryProject 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: foundryAccount
  name: foundryProjectName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    description: 'AVIS prototype project — multi-agent platform for smallholder farmers'
    displayName: 'AVIS Prototype'
  }
  dependsOn: [
    gpt41Deployment
    textEmbeddingDeployment
  ]
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Azure AI Foundry account name')
output accountName string = foundryAccount.name

@description('Azure AI Foundry account resource ID')
output accountId string = foundryAccount.id

@description('Azure AI Foundry account endpoint URL')
output accountEndpoint string = foundryAccount.properties.endpoint

@description('Azure AI Foundry project endpoint URL (account endpoint + /api/projects/{projectName})')
output projectEndpoint string = '${foundryAccount.properties.endpoint}api/projects/${foundryProject.name}'

@description('Azure AI Foundry project name')
output projectName string = foundryProject.name

@description('Azure AI Foundry account system-assigned managed identity principal ID')
output principalId string = foundryAccount.identity.principalId

@description('Azure AI Foundry project system-assigned managed identity principal ID')
output projectPrincipalId string = foundryProject.identity.principalId

@description('GPT-4.1 deployment name')
output modelRouterDeploymentName string = gpt41Deployment.name

@description('Text embedding deployment name')
output embeddingDeploymentName string = textEmbeddingDeployment.name
