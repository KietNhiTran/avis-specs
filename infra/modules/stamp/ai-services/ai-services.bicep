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

// --- Placeholder managed identity principal IDs (will be replaced with actual values in Stage 4+) ---
// These are for Container Apps that will be created in later stages
// For now, we'll skip the Container App RBAC assignments and add them later

@description('Principal ID for Orchestrator Container App managed identity (optional, for future RBAC)')
param orchestratorPrincipalId string = ''

@description('Principal ID for Climate Agent Container App managed identity (optional, for future RBAC)')
param climatePrincipalId string = ''

@description('Principal ID for Market Agent Container App managed identity (optional, for future RBAC)')
param marketPrincipalId string = ''

@description('Principal ID for Voice Gateway Container App managed identity (optional, for future RBAC)')
param voiceGatewayPrincipalId string = ''

@description('Principal ID for APIM managed identity (optional, for future RBAC)')
param apimPrincipalId string = ''

@description('Principal ID for AI Search managed identity (optional, for future RBAC)')
param searchPrincipalId string = ''

// ---------------------------------------------------------------------------
// Variables — Resource Names
// ---------------------------------------------------------------------------

var foundryAccountName = 'zd-ais-${project}-${environment}-${regionShort}'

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
    location: location
    tags: tags
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// RBAC role assignments for Cognitive Services User on Azure AI Foundry V2
// Only create if principal IDs are provided (Container Apps created in later stages)

@description('RBAC: Orchestrator CA MI → Cognitive Services User on Azure AI Foundry V2')
module rbacOrchestratorFoundry 'rbac-foundry.bicep' = if (!empty(orchestratorPrincipalId)) {
  name: 'rbac-orchestrator-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundry.outputs.accountName
    principalId: orchestratorPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Orchestrator CA: Cognitive Services User for LLM reasoning and Voice Live API'
  }
}

@description('RBAC: Climate Agent CA MI → Cognitive Services User on Azure AI Foundry V2')
module rbacClimateFoundry 'rbac-foundry.bicep' = if (!empty(climatePrincipalId)) {
  name: 'rbac-climate-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundry.outputs.accountName
    principalId: climatePrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Climate Agent CA: Cognitive Services User for risk assessment'
  }
}

@description('RBAC: Market Agent CA MI → Cognitive Services User on Azure AI Foundry V2')
module rbacMarketFoundry 'rbac-foundry.bicep' = if (!empty(marketPrincipalId)) {
  name: 'rbac-market-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundry.outputs.accountName
    principalId: marketPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Market Agent CA: Cognitive Services User for market intelligence'
  }
}

@description('RBAC: APIM MI → Cognitive Services User on Azure AI Foundry V2')
module rbacApimFoundry 'rbac-foundry.bicep' = if (!empty(apimPrincipalId)) {
  name: 'rbac-apim-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundry.outputs.accountName
    principalId: apimPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'APIM MI: Cognitive Services User for AI Gateway pass-through'
  }
}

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

@description('RBAC: Voice Gateway CA MI → Cognitive Services User on Azure AI Foundry V2 (for Voice Live API)')
module rbacVoiceGatewayFoundry 'rbac-foundry.bicep' = if (!empty(voiceGatewayPrincipalId)) {
  name: 'rbac-voicegw-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundry.outputs.accountName
    principalId: voiceGatewayPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Voice Gateway CA: Cognitive Services User for Voice Live API STT/TTS'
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
output foundryEndpoint string = foundry.outputs.endpoint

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
