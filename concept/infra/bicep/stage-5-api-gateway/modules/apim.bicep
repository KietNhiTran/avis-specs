// ============================================================================
// Module: Azure API Management — Developer Tier
// Deploys APIM with system-assigned managed identity, TLS 1.2 enforcement,
// App Insights logger, global policies, and product definitions.
//
// WARNING: Developer tier takes 30–45 minutes to provision.
// ============================================================================

@description('Name of the APIM instance')
param name string

@description('Azure region')
param location string

@description('Tags to apply')
param tags object = {}

@description('Publisher email address (required by APIM)')
param publisherEmail string

@description('Publisher organization name')
param publisherName string

@description('Application Insights resource ID for APIM logger')
param appInsightsId string

@description('Application Insights instrumentation key for APIM logger')
@secure()
param appInsightsInstrumentationKey string

// ============================================================================
// APIM Instance
// Developer tier, 1 unit, system-assigned managed identity
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2025-06-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: 'Developer'
    capacity: 1
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publisherEmail: publisherEmail
    publisherName: publisherName
    publicNetworkAccess: 'Enabled'
    disableGateway: false
    customProperties: {
      // Enforce TLS 1.2+ — disable older protocols [AS-002]
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Tls10': 'false'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Tls11': 'false'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Ssl30': 'false'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Backend.Protocols.Tls10': 'false'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Backend.Protocols.Tls11': 'false'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Backend.Protocols.Ssl30': 'false'
      // Disable weak ciphers
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Ciphers.TripleDes168': 'false'
    }
  }
}

// ============================================================================
// Application Insights Logger
// Enables request tracing correlation between APIM and backend services
// ============================================================================

resource apimLogger 'Microsoft.ApiManagement/service/loggers@2025-06-01' = {
  parent: apim
  name: 'appinsights-logger'
  properties: {
    loggerType: 'applicationInsights'
    resourceId: appInsightsId
    credentials: {
      instrumentationKey: appInsightsInstrumentationKey
    }
    isBuffered: true
    description: 'Application Insights logger for APIM distributed tracing'
  }
}

// ============================================================================
// Application Insights Diagnostic — W3C trace context correlation
// Captures all requests in prototype for full observability
// ============================================================================

resource apimAppInsightsDiag 'Microsoft.ApiManagement/service/diagnostics@2025-06-01' = {
  parent: apim
  name: 'applicationinsights'
  properties: {
    alwaysLog: 'allErrors'
    loggerId: apimLogger.id
    httpCorrelationProtocol: 'W3C'
    verbosity: 'information'
    logClientIp: false
    sampling: {
      samplingType: 'fixed'
      percentage: 100
    }
    frontend: {
      request: {
        headers: []
        body: { bytes: 0 }
      }
      response: {
        headers: []
        body: { bytes: 0 }
      }
    }
    backend: {
      request: {
        headers: []
        body: { bytes: 0 }
      }
      response: {
        headers: []
        body: { bytes: 0 }
      }
    }
  }
}

// ============================================================================
// Products — logical API groupings
// ============================================================================

resource aiProduct 'Microsoft.ApiManagement/service/products@2025-06-01' = {
  parent: apim
  name: 'ai-gateway'
  properties: {
    displayName: 'AI Gateway'
    description: 'AI model access via Foundry Model Router with token metering and rate limiting'
    subscriptionRequired: false
    approvalRequired: false
    state: 'published'
  }
}

resource avisApiProduct 'Microsoft.ApiManagement/service/products@2025-06-01' = {
  parent: apim
  name: 'avis-api'
  properties: {
    displayName: 'AVIS API'
    description: 'AVIS Asia backend API services — voice, matching, alerts, agents, dashboard'
    subscriptionRequired: false
    approvalRequired: false
    state: 'published'
  }
}

// ============================================================================
// Global Policy — CORS, security headers, forward-request timeout
// Applied to all APIs unless overridden at API or operation level
// ============================================================================

resource globalPolicy 'Microsoft.ApiManagement/service/policies@2025-06-01' = {
  parent: apim
  name: 'policy'
  properties: {
    format: 'rawxml'
    value: loadTextContent('../policies/global-policy.xml')
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('APIM resource ID')
output id string = apim.id

@description('APIM resource name')
output name string = apim.name

@description('APIM gateway URL')
output gatewayUrl string = apim.properties.gatewayUrl

@description('APIM management API URL')
output managementApiUrl string = apim.properties.managementApiUrl

@description('APIM developer portal URL')
output developerPortalUrl string = apim.properties.developerPortalUrl

@description('APIM system-assigned managed identity principal ID')
output systemAssignedIdentityPrincipalId string = apim.identity.principalId