// ============================================================================
// APIM Backend Definitions
// Defines named backends pointing to Container Apps and AI Foundry
// ============================================================================

@description('APIM resource name')
@minLength(1)
param apimName string

@description('FQDN of the Voice Gateway Container App')
@minLength(1)
param voiceGatewayFqdn string

@description('FQDN of the Orchestrator Container App')
@minLength(1)
param orchestratorFqdn string

@description('FQDN of the Dashboard Container App')
@minLength(1)
param dashboardFqdn string

@description('FQDN of the Market Intelligence Agent Container App')
@minLength(1)
param marketAgentFqdn string

@description('AI Foundry Hub endpoint URL for Model Router')
@minLength(1)
param aiFoundryEndpoint string

// ============================================================================
// Reference existing APIM
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2025-06-01' existing = {
  name: apimName
}

// ============================================================================
// Backend: AI Foundry Model Router
// APIM system MI authenticates via Cognitive Services OpenAI User role
// ============================================================================

resource aiFoundryBackend 'Microsoft.ApiManagement/service/backends@2025-06-01' = {
  parent: apim
  name: 'ai-foundry-backend'
  properties: {
    title: 'AI Foundry Model Router'
    description: 'Azure AI Foundry V2 Model Router endpoint for LLM reasoning'
    protocol: 'http'
    url: aiFoundryEndpoint
  }
}

// ============================================================================
// Backend: Voice Gateway Container App (internal ingress)
// ============================================================================

resource voiceGatewayBackend 'Microsoft.ApiManagement/service/backends@2025-06-01' = {
  parent: apim
  name: 'voice-gateway-backend'
  properties: {
    title: 'Voice Gateway API'
    description: 'Voice Gateway Container App for speech pipeline processing'
    protocol: 'http'
    url: 'https://${voiceGatewayFqdn}'
  }
}

// ============================================================================
// Backend: Orchestrator Container App (internal ingress)
// ============================================================================

resource orchestratorBackend 'Microsoft.ApiManagement/service/backends@2025-06-01' = {
  parent: apim
  name: 'orchestrator-backend'
  properties: {
    title: 'Orchestrator Agent'
    description: 'Central Orchestrator Agent Container App for request routing'
    protocol: 'http'
    url: 'https://${orchestratorFqdn}'
  }
}

// ============================================================================
// Backend: Dashboard Container App (external ingress)
// ============================================================================

resource dashboardBackend 'Microsoft.ApiManagement/service/backends@2025-06-01' = {
  parent: apim
  name: 'dashboard-backend'
  properties: {
    title: 'Operations Dashboard'
    description: 'Operations Dashboard Container App for ops team portal'
    protocol: 'http'
    url: 'https://${dashboardFqdn}'
  }
}

// ============================================================================
// Backend: Market Intelligence Agent Container App (internal ingress)
// ============================================================================

resource marketAgentBackend 'Microsoft.ApiManagement/service/backends@2025-06-01' = {
  parent: apim
  name: 'market-agent-backend'
  properties: {
    title: 'Market Intelligence Agent'
    description: 'Market Intelligence Agent Container App for buyer-seller matching'
    protocol: 'http'
    url: 'https://${marketAgentFqdn}'
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('AI Foundry backend name')
output aiFoundryBackendName string = aiFoundryBackend.name

@description('Voice Gateway backend name')
output voiceGatewayBackendName string = voiceGatewayBackend.name

@description('Orchestrator backend name')
output orchestratorBackendName string = orchestratorBackend.name

@description('Dashboard backend name')
output dashboardBackendName string = dashboardBackend.name

@description('Market Agent backend name')
output marketAgentBackendName string = marketAgentBackend.name