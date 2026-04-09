using './main.bicep'

// ============================================================================
// Stage 3: AI Services — Parameter File
// ============================================================================

// --- Basic Configuration ---
param environment = 'dev'
param project = 'avis'
param regionShort = 'sea'
param location = 'southeastasia'

// Azure OpenAI regional availability — australiaeast has stable GPT-4o availability
// Fallback strategy: australiaeast → eastus2 → swedencentral
param openaiLocation = 'australiaeast'

// --- Cross-stage references (from Stage 1 outputs) ---
param appResourceGroupName = 'zd-rg-avis-dev-sea'
param monitoringResourceGroupName = 'pm-rg-avis-dev-sea'
param logAnalyticsWorkspaceName = 'pm-log-avis-dev-sea'
param keyVaultName = 'zd-kv-avis-dev-sea'

// --- Optional: Container App and APIM managed identity principal IDs ---
// These will be populated after Stage 4 (Compute Layer) is deployed
// Leave empty for initial Stage 3 deployment; update later via parameter override
param orchestratorPrincipalId = ''
param climatePrincipalId = ''
param marketPrincipalId = ''
param voiceGatewayPrincipalId = ''
param apimPrincipalId = ''
param searchPrincipalId = ''

// --- Tags ---
param tags = {
  Environment: 'dev'
  Project: 'avis-prototype'
  Stage: 'ai-services'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}
