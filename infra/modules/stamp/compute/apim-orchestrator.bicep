// ============================================================================
// Module: APIM Orchestrator API with Entra ID JWT + Managed Identity Auth
// ============================================================================
// Configures an APIM API that proxies requests to the Orchestrator Container
// App with:
//   - Inbound: Entra ID JWT validation (caller must present a valid token)
//   - Backend: APIM system-assigned MI authenticates to the orchestrator's
//     Entra app registration via authentication-managed-identity
//   - Rate limiting: 60 calls/minute per caller IP
//
// No APIM subscription keys are used — authentication is purely Entra ID RBAC.
// ============================================================================

@description('APIM resource name')
param apimName string

@description('Orchestrator Container App FQDN')
param orchestratorFqdn string

@description('Entra ID tenant ID')
param entraTenantId string

@description('Entra ID app registration client ID for the orchestrator (JWT audience)')
param entraClientId string

// ============================================================================
// Reference existing APIM
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2023-09-01-preview' existing = {
  name: apimName
}

// ============================================================================
// Backend — Orchestrator Container App
// ============================================================================

resource orchestratorBackend 'Microsoft.ApiManagement/service/backends@2023-09-01-preview' = {
  parent: apim
  name: 'orchestrator-backend'
  properties: {
    protocol: 'http'
    url: 'https://${orchestratorFqdn}'
    description: 'AVIS Orchestrator Agent Container App'
    tls: {
      validateCertificateChain: true
      validateCertificateName: true
    }
  }
}

// ============================================================================
// API — Orchestrator Conversation
// ============================================================================

resource orchestratorApi 'Microsoft.ApiManagement/service/apis@2023-09-01-preview' = {
  parent: apim
  name: 'orchestrator-api'
  properties: {
    displayName: 'AVIS Orchestrator'
    description: 'Orchestrator Agent Conversation API — Entra ID JWT + MI protected'
    path: 'orchestrator'
    protocols: ['https']
    subscriptionRequired: false
    serviceUrl: 'https://${orchestratorFqdn}'
  }
}

// ============================================================================
// API Policy — Entra ID JWT Validation (inbound) + MI Auth (backend)
// ============================================================================

// Entra ID OpenID configuration URL — v2.0 endpoint
#disable-next-line no-hardcoded-env-urls // Entra ID login URL is fixed for v2.0 endpoint
var openIdConfigUrl = 'https://login.microsoftonline.com/${entraTenantId}/v2.0/.well-known/openid-configuration'
#disable-next-line no-hardcoded-env-urls // Entra ID issuer URL is fixed for v2.0 endpoint
var issuerUrlV2 = 'https://login.microsoftonline.com/${entraTenantId}/v2.0'
// v1.0 issuer — DefaultAzureCredential / Azure CLI tokens use this format
#disable-next-line no-hardcoded-env-urls // Entra ID v1.0 issuer URL is fixed
var issuerUrlV1 = 'https://sts.windows.net/${entraTenantId}/'

// The orchestrator app registration's Application ID URI (audience for MI token)
var orchestratorResourceUri = 'api://${entraClientId}'

resource orchestratorApiPolicy 'Microsoft.ApiManagement/service/apis/policies@2023-09-01-preview' = {
  parent: orchestratorApi
  name: 'policy'
  properties: {
    format: 'xml'
    value: '<policies>\r\n  <inbound>\r\n    <base />\r\n    <validate-jwt header-name="Authorization" failed-validation-httpcode="401" failed-validation-error-message="Unauthorized — valid Entra ID token required">\r\n      <openid-config url="${openIdConfigUrl}" />\r\n      <audiences>\r\n        <audience>${entraClientId}</audience>\r\n        <audience>${orchestratorResourceUri}</audience>\r\n      </audiences>\r\n      <issuers>\r\n        <issuer>${issuerUrlV2}</issuer>\r\n        <issuer>${issuerUrlV1}</issuer>\r\n      </issuers>\r\n    </validate-jwt>\r\n    <rate-limit calls="60" renewal-period="60" />\r\n    <set-backend-service backend-id="${orchestratorBackend.name}" />\r\n  </inbound>\r\n  <backend>\r\n    <base />\r\n  </backend>\r\n  <outbound>\r\n    <base />\r\n  </outbound>\r\n  <on-error>\r\n    <base />\r\n  </on-error>\r\n</policies>'
  }
}

// ============================================================================
// Operations — Orchestrator API Routes
// ============================================================================

resource conversationPost 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: orchestratorApi
  name: 'conversation-post'
  properties: {
    displayName: 'Create Conversation'
    description: 'Send a farmer message to the orchestrator for intent classification and routing'
    method: 'POST'
    urlTemplate: '/api/v1/conversation'
  }
}

resource conversationGet 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: orchestratorApi
  name: 'conversation-get'
  properties: {
    displayName: 'Get Conversation History'
    description: 'Retrieve conversation history for a session'
    method: 'GET'
    urlTemplate: '/api/v1/conversation/{sessionId}'
    templateParameters: [
      {
        name: 'sessionId'
        required: true
        type: 'string'
        description: 'Conversation session ID'
      }
    ]
  }
}

resource agentsGet 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: orchestratorApi
  name: 'agents-get'
  properties: {
    displayName: 'List Agents'
    description: 'List registered agent services'
    method: 'GET'
    urlTemplate: '/api/v1/agents'
  }
}

resource healthGet 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: orchestratorApi
  name: 'health-get'
  properties: {
    displayName: 'Health Check'
    description: 'Liveness probe'
    method: 'GET'
    urlTemplate: '/healthz'
  }
}
