// ============================================================================
// Stage 3: AI Services — AVIS Asia Prototype
// Deploys: Azure OpenAI (Model Router + text-embedding), Azure AI Speech,
// AI Foundry V2/Project, Key Vault secrets, and RBAC assignments
// ============================================================================

// ---------------------------------------------------------------------------
// Parameters
// ---------------------------------------------------------------------------

@description('Azure region for all resources')
param location string = 'southeastasia'

@description('Azure region for Azure OpenAI resource (regional availability)')
param openaiLocation string = 'australiaeast'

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

var openaiAccountName = 'zd-oai-${project}-${environment}-${regionShort}'
var speechAccountName = 'zd-spch-${project}-${environment}-${regionShort}'
// AI Foundry will be added in a future update
// var aiFoundryName = 'zd-aif-${project}-${environment}-${regionShort}'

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

@description('Azure OpenAI account with Model Router and text-embedding deployments')
module openai 'modules/openai.bicep' = {
  name: 'openai-${uniqueString(deployment().name)}'
  params: {
    accountName: openaiAccountName
    location: openaiLocation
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

// RBAC role assignments for Cognitive Services OpenAI User on Azure OpenAI
// Only create if principal IDs are provided (Container Apps created in later stages)

@description('RBAC: Orchestrator CA MI → Cognitive Services OpenAI User on Azure OpenAI')
module rbacOrchestratorOpenAI 'modules/rbac-openai.bicep' = if (!empty(orchestratorPrincipalId)) {
  name: 'rbac-orchestrator-openai-${uniqueString(deployment().name)}'
  params: {
    openaiAccountName: openai.outputs.accountName
    principalId: orchestratorPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Orchestrator CA: Cognitive Services OpenAI User for LLM reasoning'
  }
}

@description('RBAC: Climate Agent CA MI → Cognitive Services OpenAI User on Azure OpenAI')
module rbacClimateOpenAI 'modules/rbac-openai.bicep' = if (!empty(climatePrincipalId)) {
  name: 'rbac-climate-openai-${uniqueString(deployment().name)}'
  params: {
    openaiAccountName: openai.outputs.accountName
    principalId: climatePrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Climate Agent CA: Cognitive Services OpenAI User for risk assessment'
  }
}

@description('RBAC: Market Agent CA MI → Cognitive Services OpenAI User on Azure OpenAI')
module rbacMarketOpenAI 'modules/rbac-openai.bicep' = if (!empty(marketPrincipalId)) {
  name: 'rbac-market-openai-${uniqueString(deployment().name)}'
  params: {
    openaiAccountName: openai.outputs.accountName
    principalId: marketPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'Market Agent CA: Cognitive Services OpenAI User for market intelligence'
  }
}

@description('RBAC: APIM MI → Cognitive Services OpenAI User on Azure OpenAI')
module rbacApimOpenAI 'modules/rbac-openai.bicep' = if (!empty(apimPrincipalId)) {
  name: 'rbac-apim-openai-${uniqueString(deployment().name)}'
  params: {
    openaiAccountName: openai.outputs.accountName
    principalId: apimPrincipalId
    principalType: 'ServicePrincipal'
    assignmentDescription: 'APIM MI: Cognitive Services OpenAI User for AI Gateway pass-through'
  }
}

@description('RBAC: AI Search MI → Cognitive Services OpenAI User on Azure OpenAI (for embedding generation)')
module rbacSearchOpenAI 'modules/rbac-openai.bicep' = if (!empty(searchPrincipalId)) {
  name: 'rbac-search-openai-${uniqueString(deployment().name)}'
  params: {
    openaiAccountName: openai.outputs.accountName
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

@description('Azure OpenAI account name')
output openaiAccountName string = openai.outputs.accountName

@description('Azure OpenAI account resource ID')
output openaiAccountId string = openai.outputs.accountId

@description('Azure OpenAI endpoint URL')
output openaiEndpoint string = openai.outputs.endpoint

@description('Model Router deployment name')
output modelRouterDeploymentName string = openai.outputs.modelRouterDeploymentName

@description('Text embedding deployment name')
output embeddingDeploymentName string = openai.outputs.embeddingDeploymentName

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
