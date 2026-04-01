// ============================================================================
// Stage 17: APIM API Configuration
// Configures APIs, backends, policies, and diagnostics on the APIM gateway
// ============================================================================

@description('Azure region for all resources')
param location string = resourceGroup().location

@description('APIM resource name from Stage 5')
@minLength(1)
param apimName string

@description('APIM Logger name created in Stage 5 for Application Insights diagnostics')
@minLength(1)
param apimLoggerName string

@description('FQDN of the Voice Gateway Container App (from Stage 14)')
@minLength(1)
param voiceGatewayFqdn string

@description('FQDN of the Orchestrator Container App (from Stage 13)')
@minLength(1)
param orchestratorFqdn string

@description('FQDN of the Dashboard Container App (from Stage 15)')
@minLength(1)
param dashboardFqdn string

@description('FQDN of the Market Intelligence Agent Container App (from Stage 12)')
@minLength(1)
param marketAgentFqdn string

@description('AI Foundry Hub endpoint URL for Model Router (from Stage 3)')
@minLength(1)
param aiFoundryEndpoint string

@description('Microsoft Entra ID tenant ID for JWT validation on dashboard API')
@minLength(1)
param entraIdTenantId string

@description('Entra ID application (client) ID for the dashboard app registration')
@minLength(1)
param dashboardAppClientId string

@description('Allowed CORS origin for the operations dashboard')
@minLength(1)
param dashboardCorsOrigin string

@description('Tags to apply to all resources')
param tags object = {
  Environment: 'dev'
  Purpose: 'prototype'
  Project: 'avis-prototype'
  Stage: 'integration'
  ManagedBy: 'bicep'
}

// ============================================================================
// Reference existing APIM instance from Stage 5
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2025-06-01' existing = {
  name: apimName
}

// ============================================================================
// Backends — define backend services for APIM to route traffic to
// ============================================================================

module backends 'modules/backends.bicep' = {
  name: 'backends-deployment'
  params: {
    apimName: apimName
    voiceGatewayFqdn: voiceGatewayFqdn
    orchestratorFqdn: orchestratorFqdn
    dashboardFqdn: dashboardFqdn
    marketAgentFqdn: marketAgentFqdn
    aiFoundryEndpoint: aiFoundryEndpoint
  }
}

// ============================================================================
// API Definitions — one module per API surface
// ============================================================================

module aiApi 'modules/ai-api.bicep' = {
  name: 'ai-api-deployment'
  params: {
    apimName: apimName
    apimLoggerName: apimLoggerName
    aiFoundryEndpoint: aiFoundryEndpoint
    backendName: backends.outputs.aiFoundryBackendName
  }
}

module voiceApi 'modules/voice-api.bicep' = {
  name: 'voice-api-deployment'
  params: {
    apimName: apimName
    apimLoggerName: apimLoggerName
    backendName: backends.outputs.voiceGatewayBackendName
  }
}

module dashboardApi 'modules/dashboard-api.bicep' = {
  name: 'dashboard-api-deployment'
  params: {
    apimName: apimName
    apimLoggerName: apimLoggerName
    backendName: backends.outputs.dashboardBackendName
    entraIdTenantId: entraIdTenantId
    dashboardAppClientId: dashboardAppClientId
    dashboardCorsOrigin: dashboardCorsOrigin
  }
}

module marketApi 'modules/market-api.bicep' = {
  name: 'market-api-deployment'
  params: {
    apimName: apimName
    apimLoggerName: apimLoggerName
    backendName: backends.outputs.marketAgentBackendName
    dashboardCorsOrigin: dashboardCorsOrigin
  }
}

// ============================================================================
// Outputs — all resource IDs, names, and paths for downstream stages
// ============================================================================

@description('AI API resource ID')
output aiApiId string = aiApi.outputs.apiId

@description('AI API name')
output aiApiName string = aiApi.outputs.apiName

@description('AI API path')
output aiApiPath string = aiApi.outputs.apiPath

@description('Voice API resource ID')
output voiceApiId string = voiceApi.outputs.apiId

@description('Voice API name')
output voiceApiName string = voiceApi.outputs.apiName

@description('Voice API path')
output voiceApiPath string = voiceApi.outputs.apiPath

@description('Dashboard API resource ID')
output dashboardApiId string = dashboardApi.outputs.apiId

@description('Dashboard API name')
output dashboardApiName string = dashboardApi.outputs.apiName

@description('Dashboard API path')
output dashboardApiPath string = dashboardApi.outputs.apiPath

@description('Market API resource ID')
output marketApiId string = marketApi.outputs.apiId

@description('Market API name')
output marketApiName string = marketApi.outputs.apiName

@description('Market API path')
output marketApiPath string = marketApi.outputs.apiPath

@description('APIM gateway URL')
output apimGatewayUrl string = apim.properties.gatewayUrl

@description('AI Foundry backend name')
output aiFoundryBackendName string = backends.outputs.aiFoundryBackendName

@description('Voice Gateway backend name')
output voiceGatewayBackendName string = backends.outputs.voiceGatewayBackendName

@description('Dashboard backend name')
output dashboardBackendName string = backends.outputs.dashboardBackendName

@description('Market Agent backend name')
output marketAgentBackendName string = backends.outputs.marketAgentBackendName