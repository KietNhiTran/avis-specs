// ============================================================================
// Module: APIM Dashboard API with Entra ID JWT Validation
// ============================================================================
// Configures an APIM API that proxies requests to the Dashboard Container App
// with inbound JWT validation against Entra ID.
// ============================================================================

@description('APIM resource name')
param apimName string

@description('Dashboard Container App internal FQDN')
param dashboardFqdn string

@description('Entra ID tenant ID')
param entraTenatId string

@description('Entra ID app registration client ID (JWT audience)')
param entraClientId string

// ============================================================================
// Reference existing APIM
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2023-09-01-preview' existing = {
  name: apimName
}

// ============================================================================
// Backend — Dashboard Container App
// ============================================================================

resource dashboardBackend 'Microsoft.ApiManagement/service/backends@2023-09-01-preview' = {
  parent: apim
  name: 'dashboard-backend'
  properties: {
    protocol: 'http'
    url: 'https://${dashboardFqdn}'
    description: 'AVIS Operations Dashboard Container App'
    tls: {
      validateCertificateChain: true
      validateCertificateName: true
    }
  }
}

// ============================================================================
// API — Dashboard
// ============================================================================

resource dashboardApi 'Microsoft.ApiManagement/service/apis@2023-09-01-preview' = {
  parent: apim
  name: 'dashboard-api'
  properties: {
    displayName: 'AVIS Dashboard'
    description: 'Operations Dashboard API — Entra ID JWT protected'
    path: 'dashboard'
    protocols: ['https']
    subscriptionRequired: false
    serviceUrl: 'https://${dashboardFqdn}'
  }
}

// ============================================================================
// API Policy — Entra ID JWT Validation (inbound)
// ============================================================================

// Entra ID OpenID configuration URL — v2.0 endpoint
// #disable-next-line no-hardcoded-env-urls // Entra ID login URL is fixed for v2.0 endpoint
var openIdConfigUrl = 'https://login.microsoftonline.com/${entraTenatId}/v2.0/.well-known/openid-configuration'
var issuerUrl = 'https://login.microsoftonline.com/${entraTenatId}/v2.0'

resource dashboardApiPolicy 'Microsoft.ApiManagement/service/apis/policies@2023-09-01-preview' = {
  parent: dashboardApi
  name: 'policy'
  properties: {
    format: 'xml'
    value: '<policies>\r\n  <inbound>\r\n    <base />\r\n    <validate-jwt header-name="Authorization" failed-validation-httpcode="401" failed-validation-error-message="Unauthorized — valid Entra ID token required">\r\n      <openid-config url="${openIdConfigUrl}" />\r\n      <audiences>\r\n        <audience>${entraClientId}</audience>\r\n      </audiences>\r\n      <issuers>\r\n        <issuer>${issuerUrl}</issuer>\r\n      </issuers>\r\n    </validate-jwt>\r\n    <set-backend-service backend-id="${dashboardBackend.name}" />\r\n  </inbound>\r\n  <backend>\r\n    <base />\r\n  </backend>\r\n  <outbound>\r\n    <base />\r\n  </outbound>\r\n  <on-error>\r\n    <base />\r\n  </on-error>\r\n</policies>'
  }
}

// ============================================================================
// Operations — catch-all for API routes
// ============================================================================

resource healthOp 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: dashboardApi
  name: 'health-overview'
  properties: {
    displayName: 'Health Overview'
    method: 'GET'
    urlTemplate: '/api/v1/health/*'
  }
}

resource agentsOp 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: dashboardApi
  name: 'agents-registry'
  properties: {
    displayName: 'Agent Registry'
    method: 'GET'
    urlTemplate: '/api/v1/agents/*'
  }
}

resource dashboardOpsGet 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-get'
  properties: {
    displayName: 'Dashboard GET'
    method: 'GET'
    urlTemplate: '/api/v1/dashboard/*'
  }
}

resource dashboardOpsPost 'Microsoft.ApiManagement/service/apis/operations@2023-09-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-post'
  properties: {
    displayName: 'Dashboard POST'
    method: 'POST'
    urlTemplate: '/api/v1/dashboard/*'
  }
}
