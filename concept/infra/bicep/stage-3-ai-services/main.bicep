// ============================================================================
// Stage 3: AI Services — AVIS Asia Prototype
// Deploys: Azure AI Foundry (Hub + Project with Model Router + text-embedding),
// Azure AI Speech, Key Vault secrets, and RBAC assignments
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

@description('Name of the application resource group from Stage 1')
param appResourceGroupName string

@description('Name of the monitoring resource group from Stage 1')
param monitoringResourceGroupName string

@description('Name of the Log Analytics workspace from Stage 1 (in monitoring RG)')
param logAnalyticsWorkspaceName string

@description('Name of the Key Vault from Stage 1')
param keyVaultName string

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

var foundryHubName = 'zd-aih-${project}-${environment}-${regionShort}'
var foundryProjectName = 'zd-aip-${project}-${environment}-${regionShort}'
var speechAccountName = 'zd-spch-${project}-${environment}-${regionShort}'

// ---------------------------------------------------------------------------
// Existing resources from Stage 1
// ---------------------------------------------------------------------------

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
  scope: resourceGroup(monitoringResourceGroupName)
}

resource keyVault 'Microsoft.KeyVault/vaults@2025-05-01' existing = {
  name: keyVaultName
  scope: resourceGroup(appResourceGroupName)
}

// ---------------------------------------------------------------------------
// Modules
// ---------------------------------------------------------------------------

@description('Azure AI Foundry Hub and Project with Model Router and text-embedding deployments')
module foundry 'modules/foundry.bicep' = {
  name: 'foundry-${uniqueString(deployment().name)}'
  params: {
    hubName: foundryHubName
    projectName: foundryProjectName
    location: location
    tags: tags
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

@description('Azure AI Speech resource with Vietnamese STT/TTS support')
module speech 'modules/speech.bicep' = {
  name: 'speech-${uniqueString(deployment().name)}'
  params: {
    accountName: speechAccountName
    location: location
    tags: tags
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

@description('Key Vault secret for AI Speech subscription key')
module speechSecret 'modules/speech-secret.bicep' = {
  name: 'speech-secret-${uniqueString(deployment().name)}'
  scope: resourceGroup(appResourceGroupName)
  params: {
    keyVaultName: keyVault.name
    speechAccountName: speech.outputs.speechAccountName
    speechResourceGroupName: resourceGroup().name
  }
}

// RBAC role assignments for Cognitive Services OpenAI User on Azure AI Foundry
// Only create if principal IDs are provided (Container Apps created in later stages)

@description('RBAC: Orchestrator CA MI → Cognitive Services OpenAI User on Azure AI Foundry Hub')
module rbacOrchestratorFoundry 'modules/rbac-foundry.bicep' = if (!empty(orchestratorPrincipalId)) {
  name: 'rbac-orchestrator-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryHubName: foundry.outputs.hubName
    principalId: orchestratorPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Orchestrator CA: Cognitive Services OpenAI User for LLM reasoning'
  }
}

@description('RBAC: Climate Agent CA MI → Cognitive Services OpenAI User on Azure AI Foundry Hub')
module rbacClimateFoundry 'modules/rbac-foundry.bicep' = if (!empty(climatePrincipalId)) {
  name: 'rbac-climate-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryHubName: foundry.outputs.hubName
    principalId: climatePrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Climate Agent CA: Cognitive Services OpenAI User for risk assessment'
  }
}

@description('RBAC: Market Agent CA MI → Cognitive Services OpenAI User on Azure AI Foundry Hub')
module rbacMarketFoundry 'modules/rbac-foundry.bicep' = if (!empty(marketPrincipalId)) {
  name: 'rbac-market-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryHubName: foundry.outputs.hubName
    principalId: marketPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Market Agent CA: Cognitive Services OpenAI User for market intelligence'
  }
}

@description('RBAC: APIM MI → Cognitive Services OpenAI User on Azure AI Foundry Hub')
module rbacApimFoundry 'modules/rbac-foundry.bicep' = if (!empty(apimPrincipalId)) {
  name: 'rbac-apim-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryHubName: foundry.outputs.hubName
    principalId: apimPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'APIM MI: Cognitive Services OpenAI User for AI Gateway pass-through'
  }
}

@description('RBAC: AI Search MI → Cognitive Services OpenAI User on Azure AI Foundry Hub (for embedding generation)')
module rbacSearchFoundry 'modules/rbac-foundry.bicep' = if (!empty(searchPrincipalId)) {
  name: 'rbac-search-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryHubName: foundry.outputs.hubName
    principalId: searchPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'AI Search MI: Cognitive Services OpenAI User for RAG embedding generation'
  }
}

@description('RBAC: Voice Gateway CA MI → Cognitive Services User on AI Speech')
module rbacVoiceGatewaySpeech 'modules/rbac-speech.bicep' = if (!empty(voiceGatewayPrincipalId)) {
  name: 'rbac-voicegw-speech-${uniqueString(deployment().name)}'
  params: {
    speechAccountName: speech.outputs.speechAccountName
    principalId: voiceGatewayPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Voice Gateway CA: Cognitive Services User for STT/TTS/Speaker Verification'
  }
}

// ---------------------------------------------------------------------------
// Outputs — all values downstream stages need
// ---------------------------------------------------------------------------

@description('Azure AI Foundry Hub name')
output foundryHubName string = foundry.outputs.hubName

@description('Azure AI Foundry Hub resource ID')
output foundryHubId string = foundry.outputs.hubId

@description('Azure AI Foundry Project name')
output foundryProjectName string = foundry.outputs.projectName

@description('Azure AI Foundry Project resource ID')
output foundryProjectId string = foundry.outputs.projectId

@description('Azure AI Foundry Hub endpoint URL')
output foundryEndpoint string = foundry.outputs.endpoint

@description('Model Router deployment name')
output modelRouterDeploymentName string = foundry.outputs.modelRouterDeploymentName

@description('Text embedding deployment name')
output embeddingDeploymentName string = foundry.outputs.embeddingDeploymentName

@description('Azure AI Speech account name')
output speechAccountName string = speech.outputs.speechAccountName

@description('Azure AI Speech account resource ID')
output speechAccountId string = speech.outputs.speechAccountId

@description('Azure AI Speech endpoint URL')
output speechEndpoint string = speech.outputs.endpoint

@description('Azure AI Speech region')
output speechRegion string = speech.outputs.region

@description('Key Vault secret name for AI Speech subscription key')
output speechSecretName string = speechSecret.outputs.secretName

@description('Resource group name (pass-through)')
output resourceGroupName string = resourceGroup().name

@description('Monitoring resource group name (pass-through)')
output monitoringResourceGroupName string = monitoringResourceGroupName

@description('Log Analytics workspace ID (pass-through)')
output logAnalyticsWorkspaceId string = logAnalyticsWorkspace.id
