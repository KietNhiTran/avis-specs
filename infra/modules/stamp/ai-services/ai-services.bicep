// ============================================================================
// Stage 3: AI Services — AVIS Asia Prototype
// Deploys: Azure AI Foundry V2 (AIServices kind) with GPT-4.1 +
// text-embedding-3-large, Voice Live API (STT/TTS), and RBAC assignments.
//
// Architecture: Voice Live API on Foundry V2 absorbs standalone Speech
// resource — see ADR: docs/decisions/2026-04-10-voice-live-replace-speech-service.md
// ============================================================================

// ---------------------------------------------------------------------------
// Parameters
// ---------------------------------------------------------------------------

@description('Azure region for all resources')
param location string = 'southeastasia'

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project name used in resource naming')
param project string = 'avis'

@description('Short region code for naming convention')
param regionShort string = 'sea'

@description('Tags to apply to all resources')
param tags object = {
  Environment: 'dev'
  Project: '${project}-prototype'
  Stage: 'ai-services'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}

// --- Cross-stage references from Stage 1: Foundation ---

@description('Name of the monitoring resource group from Stage 1')
param monitoringResourceGroupName string

@description('Name of the Log Analytics workspace from Stage 1 (in monitoring RG)')
param logAnalyticsWorkspaceName string

// --- Cross-stage references from Stage 2: Data Layer ---

@description('Principal ID for AI Search managed identity (wired from data.outputs.searchServicePrincipalId)')
param searchPrincipalId string = ''

// ---------------------------------------------------------------------------
// Variables — Resource Names
// ---------------------------------------------------------------------------

var foundryAccountName = 'zd-ais-${project}-${environment}-${regionShort}'
var foundryProjectName = 'zd-aip-${project}-${environment}-${regionShort}'

// ---------------------------------------------------------------------------
// Existing resources from Stage 1
// ---------------------------------------------------------------------------

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
  scope: resourceGroup(monitoringResourceGroupName)
}

// ---------------------------------------------------------------------------
// Modules
// ---------------------------------------------------------------------------

@description('Azure AI Foundry V2 account (AIServices kind) with GPT-4.1 and text-embedding-3-large')
module foundry 'foundry.bicep' = {
  name: 'foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundryAccountName
    foundryProjectName: foundryProjectName
    location: location
    tags: tags
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// RBAC role assignments for Cognitive Services User on Azure AI Foundry V2
// Stage 3 only owns: Search MI → Foundry (wired from Stage 2 output)
// Container App MIs → Foundry are owned by Stage 4 (compute/rbac-foundry.bicep)


@description('RBAC: AI Search MI → Cognitive Services User on Azure AI Foundry V2 (for embedding generation)')
module rbacSearchFoundry 'rbac-foundry.bicep' = if (!empty(searchPrincipalId)) {
  name: 'rbac-search-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundry.outputs.accountName
    principalId: searchPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'AI Search MI: Cognitive Services User for RAG embedding generation'
  }
}

// ---------------------------------------------------------------------------
// Outputs — all values downstream stages need
// ---------------------------------------------------------------------------

@description('Azure AI Foundry account name')
output foundryAccountName string = foundry.outputs.accountName

@description('Azure AI Foundry account resource ID')
output foundryAccountId string = foundry.outputs.accountId

@description('Azure AI Foundry account endpoint URL')
output foundryAccountEndpoint string = foundry.outputs.accountEndpoint

@description('Azure AI Foundry project endpoint URL (for FoundryChatClient)')
output foundryProjectEndpoint string = foundry.outputs.projectEndpoint

@description('Azure AI Foundry project name')
output foundryProjectName string = foundry.outputs.projectName

@description('GPT-4.1 model deployment name')
output gpt41ModelName string = foundry.outputs.modelRouterDeploymentName

@description('Text embedding model deployment name')
output embeddingModelName string = foundry.outputs.embeddingDeploymentName

@description('Resource group name (pass-through)')
output resourceGroupName string = resourceGroup().name

@description('Monitoring resource group name (pass-through)')
output monitoringResourceGroupName string = monitoringResourceGroupName

@description('Log Analytics workspace ID (pass-through)')
output logAnalyticsWorkspaceId string = logAnalyticsWorkspace.id
