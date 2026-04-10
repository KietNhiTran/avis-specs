// ============================================================================
// Module: Azure AI Foundry Hub and Project
// Creates Azure AI Foundry resources with:
//   - AI Foundry Hub (workspace)
//   - AI Foundry Project
//   - Model deployments handled through the project
//   - System-assigned managed identity
//   - Diagnostic settings to Log Analytics
// ============================================================================

@description('Name of the Azure AI Foundry Hub')
param hubName string

@description('Name of the Azure AI Foundry Project')
param projectName string

@description('Azure region for the resources')
param location string

@description('Tags to apply to the resources')
param tags object

@description('Log Analytics workspace ID for diagnostic settings')
param logAnalyticsWorkspaceId string

// ---------------------------------------------------------------------------
// Azure AI Foundry Hub (Workspace)
// ---------------------------------------------------------------------------

resource foundryHub 'Microsoft.MachineLearningServices/workspaces@2024-10-01' = {
  name: hubName
  location: location
  tags: tags
  kind: 'Hub'
  identity: {
    type: 'SystemAssigned'
  }
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
  properties: {
    friendlyName: hubName
    description: 'AVIS Azure AI Foundry Hub for model deployments'

    // Public network access enabled for prototype
    // TODO [P1 backlog]: Add private endpoints for production
    publicNetworkAccess: 'Enabled'
  }
}

// ---------------------------------------------------------------------------
// Azure AI Foundry Project
// ---------------------------------------------------------------------------

resource foundryProject 'Microsoft.MachineLearningServices/workspaces@2024-10-01' = {
  name: projectName
  location: location
  tags: tags
  kind: 'Project'
  identity: {
    type: 'SystemAssigned'
  }
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
  properties: {
    friendlyName: projectName
    description: 'AVIS Azure AI Foundry Project for AVIS agents'
    hubResourceId: foundryHub.id
    publicNetworkAccess: 'Enabled'
  }
}

// ---------------------------------------------------------------------------
// Model Deployments
// Note: Model deployments are created through the Azure AI Foundry portal
// or via Azure CLI/SDKs after the project is provisioned.
// The Model Router model and text-embedding-ada-002 should be deployed
// with the specified capacities through the Foundry UI or deployment API.
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Diagnostic Settings
// ---------------------------------------------------------------------------

resource hubDiagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${hubName}'
  scope: foundryHub
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'AmlComputeClusterEvent'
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

resource projectDiagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${projectName}'
  scope: foundryProject
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'AmlComputeClusterEvent'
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

@description('Azure AI Foundry Hub name')
output hubName string = foundryHub.name

@description('Azure AI Foundry Hub resource ID')
output hubId string = foundryHub.id

@description('Azure AI Foundry Project name')
output projectName string = foundryProject.name

@description('Azure AI Foundry Project resource ID')
output projectId string = foundryProject.id

@description('Azure AI Foundry Hub endpoint URL')
output endpoint string = foundryHub.properties.discoveryUrl

@description('Azure AI Foundry Hub system-assigned managed identity principal ID')
output hubPrincipalId string = foundryHub.identity.principalId

@description('Azure AI Foundry Project system-assigned managed identity principal ID')
output projectPrincipalId string = foundryProject.identity.principalId

@description('Model Router deployment name (to be created post-deployment)')
output modelRouterDeploymentName string = 'model-router'

@description('Text embedding deployment name (to be created post-deployment)')
output embeddingDeploymentName string = 'text-embedding-ada-002'
