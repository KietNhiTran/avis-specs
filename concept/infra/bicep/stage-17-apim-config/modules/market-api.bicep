// ============================================================================
// Market API Definition
// Routes buyer-seller matching and consent management traffic through APIM
// to the Market Intelligence Agent Container App.
// ============================================================================

@description('Name of the existing APIM service')
param apimServiceName string

@description('Name of the APIM logger')
param loggerName string

// ============================================================================
// Existing Resources
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2024-06-01-preview' existing = {
  name: apimServiceName
}

// ============================================================================
// Market API
// ============================================================================

resource marketApi 'Microsoft.ApiManagement/service/apis@2024-06-01-preview' = {
  parent: apim
  name: 'market-api'
  properties: {
    displayName: 'Market Intelligence API'
    description: 'Buyer-seller matching, consent management, and market intelligence endpoints for the consent portal and direct API access'
    path: 'api/market'
    protocols: [
      'https'
    ]
    subscriptionRequired: false
    serviceUrl: 'https://placeholder.internal.domain'
    apiType: 'http'
  }
}

// ============================================================================
// Market API Policy (API-level)
// ============================================================================

resource marketApiPolicy 'Microsoft.ApiManagement/service/apis/policies@2024-06-01-preview' = {
  parent: marketApi
  name: 'policy'
  properties: {
    format: 'rawxml'
    value: '''
<policies>
  <inbound>
    <base />
    <!-- Rate limiting: 60 calls per minute -->
    <rate-limit calls="60" renewal-period="60" remaining-calls-header-name="x-ratelimit-remaining" />
    <!-- Set backend to Market Intelligence Agent Container App -->
    <set-backend-service backend-id="market-agent-backend" />
    <!-- CORS for buyer consent portal browser access -->
    <cors allow-credentials="true">
      <allowed-origins>
        <origin>*</origin>
      </allowed-origins>
      <allowed-methods preflight-result-max-age="300">
        <method>GET</method>
        <method>POST</method>
        <method>OPTIONS</method>
      </allowed-methods>
      <allowed-headers>
        <header>Authorization</header>
        <header>Content-Type</header>
        <header>x-apim-request-id</header>
      </allowed-headers>
      <expose-headers>
        <header>x-apim-request-id</header>
        <header>x-ratelimit-remaining</header>
      </expose-headers>
    </cors>
    <!-- Add correlation headers -->
    <set-header name="x-apim-request-id" exists-action="override">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
    <!-- Emit custom metric -->
    <emit-metric name="market-api-requests" value="1" namespace="avis-market-metrics">
      <dimension name="api" value="market" />
      <dimension name="operation" value="@(context.Operation.Id)" />
    </emit-metric>
  </inbound>
  <backend>
    <forward-request timeout="30" follow-redirects="false" />
  </backend>
  <outbound>
    <base />
    <set-header name="x-apim-request-id" exists-action="override">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
  </outbound>
  <on-error>
    <base />
    <set-status code="503" reason="Market Service Unavailable" />
    <set-body>@{
      return new JObject(
        new JProperty("error", new JObject(
          new JProperty("code", "MarketServiceUnavailable"),
          new JProperty("message", "The market intelligence service is temporarily unavailable."),
          new JProperty("requestId", context.RequestId.ToString())
        ))
      ).ToString();
    }</set-body>
    <set-header name="Content-Type" exists-action="override">
      <value>application/json</value>
    </set-header>
  </on-error>
</policies>
'''
  }
}

// ============================================================================
// Market API Operations
// ============================================================================

resource matchOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: marketApi
  name: 'market-match'
  properties: {
    displayName: 'Start or Continue Matching'
    description: 'Start or continue a buyer-seller matching session'
    method: 'POST'
    urlTemplate: '/match'
    request: {
      representations: [
        {
          contentType: 'application/json'
        }
      ]
    }
    responses: [
      {
        statusCode: 200
        description: 'Matching result or next step in walkthrough'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource consentRequestOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: marketApi
  name: 'consent-request'
  properties: {
    displayName: 'Request Buyer Consent'
    description: 'Initiate consent request for a selected buyer match'
    method: 'POST'
    urlTemplate: '/consent/{matchId}'
    templateParameters: [
      {
        name: 'matchId'
        type: 'string'
        description: 'Match identifier'
        required: true
      }
    ]
    request: {
      representations: [
        {
          contentType: 'application/json'
        }
      ]
    }
    responses: [
      {
        statusCode: 202
        description: 'Consent request initiated'
      }
    ]
  }
}

resource consentStatusOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: marketApi
  name: 'consent-status'
  properties: {
    displayName: 'Check Consent Status'
    description: 'Check the current consent status for a match'
    method: 'GET'
    urlTemplate: '/consent/{matchId}/status'
    templateParameters: [
      {
        name: 'matchId'
        type: 'string'
        description: 'Match identifier'
        required: true
      }
    ]
    responses: [
      {
        statusCode: 200
        description: 'Consent status'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource matchHistoryOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: marketApi
  name: 'match-history'
  properties: {
    displayName: 'Matching History'
    description: 'List matching history for a farmer'
    method: 'GET'
    urlTemplate: '/matches/{farmerId}'
    templateParameters: [
      {
        name: 'farmerId'
        type: 'string'
        description: 'Farmer identifier'
        required: true
      }
    ]
    responses: [
      {
        statusCode: 200
        description: 'Matching history'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource marketHealthOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: marketApi
  name: 'market-health'
  properties: {
    displayName: 'Market Health Check'
    description: 'Health check for market intelligence service'
    method: 'GET'
    urlTemplate: '/healthz'
    responses: [
      {
        statusCode: 200
        description: 'Service healthy'
      }
    ]
  }
}

// ============================================================================
// Market API Diagnostic Settings
// ============================================================================

resource marketApiDiagnostic 'Microsoft.ApiManagement/service/apis/diagnostics@2024-06-01-preview' = {
  parent: marketApi
  name: 'applicationinsights'
  properties: {
    loggerId: resourceId('Microsoft.ApiManagement/service/loggers', apimServiceName, loggerName)
    alwaysLog: 'allErrors'
    httpCorrelationProtocol: 'W3C'
    logClientIp: false
    sampling: {
      percentage: 100
      samplingType: 'fixed'
    }
    frontend: {
      request: {
        headers: []
        body: {
          bytes: 1024
        }
      }
      response: {
        headers: []
        body: {
          bytes: 1024
        }
      }
    }
    backend: {
      request: {
        headers: []
        body: {
          bytes: 1024
        }
      }
      response: {
        headers: []
        body: {
          bytes: 1024
        }
      }
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Market API resource ID')
output apiId string = marketApi.id

@description('Market API name')
output apiName string = marketApi.name