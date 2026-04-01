// ============================================================================
// Module: Azure AI Foundry Project
// Creates a project (kind: Project) within the AI Foundry Hub for AVIS
// agent development, model deployments, and evaluation.
//
// Model deployments (gpt-4o, gpt-4o-mini, text-embedding-ada-002) are
// configured post-deployment via Azure CLI or the AI Foundry portal.
// ============================================================================

@description('AI Project name')
param name string

@description('Azure region')
param location string

@description('Tags to apply')
param tags object = {}

@description('AI Hub resource ID (parent hub)')
param hubResourceId string

resource aiProject 'Microsoft.MachineLearningServices/workspaces@2025-06-01' = {
  name: name
  location: location
  tags: tags
  kind: 'Project'
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    friendlyName: 'AVIS Asia Agent Project'
    description: 'Single project for all AVIS agents and model deployments'
    hubResourceId: hubResourceId
    publicNetworkAccess: 'Enabled'
  }
}

@description('AI Project name')
output aiProjectName string = aiProject.name

@description('AI Project resource ID')
output aiProjectId string = aiProject.id

@description('AI Project discovery URL')
output aiProjectDiscoveryUrl string = aiProject.properties.discoveryUrl