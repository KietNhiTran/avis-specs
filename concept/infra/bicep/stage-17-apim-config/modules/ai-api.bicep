// ============================================================================
// AI API — Routes LLM traffic through APIM to AI Foundry Model Router
// Provides token metering, rate limiting, retry, and circuit breaker policies
// ============================================================================

@description('APIM resource name')
@minLength(1)
param apimName string

@description('APIM Logger name for Application Insights diagnostics')
@minLength(1)
param apimLoggerName string

@description('AI Foundry endpoint URL for service URL reference')
@minLength(1)
param aiFoundryEndpoint string

@description('Backend name for AI Foundry Model Router')
@minLength(1)
param backendName string

// ============================================================================
// Reference existing APIM
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2025-06-01' existing = {
  name: apimName
}

// ============================================================================
// AI API Definition
// ============================================================================

resource aiApi 'Microsoft.ApiManagement/service/apis@2025-06-01' = {
  parent: apim
  name: 'ai-api'
  properties: {
    displayName: 'AVIS AI Gateway API'
    description: 'AI Gateway API for LLM reasoning via AI Foundry Model Router. Provides token metering, rate limiting, retry with exponential backoff, and circuit breaker.'
    path: 'ai'
    protocols: [
      'https'
    ]
    subscriptionRequired: false
    serviceUrl: aiFoundryEndpoint
    apiType: 'http'
  }
}

// ============================================================================
// API-Level Policy — AI Gateway policies
// Managed identity auth, rate limiting, retry, circuit breaker, token metering
// ============================================================================

resource aiApiPolicy 'Microsoft.ApiManagement/service/apis/policies@2025-06-01' = {
  parent: aiApi
  name: 'policy'
  properties: {
    format: 'xml'
    value: '''<policies>
  <inbound>
    <base />
    <set-backend-service backend-id="ai-foundry-backend" />
    <rate-limit calls="60" renewal-period="60" />
    <authentication-managed-identity resource="https://cognitiveservices.azure.com/" />
    <set-header name="api-key" exists-action="delete" />
    <set-query-parameter name="api-version" exists-action="override">
      <value>2024-10-21</value>
    </set-query-parameter>
    <emit-metric name="ai-gateway-requests" value="1">
      <dimension name="model" value="@(context.Request.Headers.GetValueOrDefault("x-model","unknown"))" />
      <dimension name="operation" value="@(context.Operation.Id)" />
    </emit-metric>
  </inbound>
  <backend>
    <retry condition="@(context.Response.StatusCode == 429)" count="3" interval="10" delta="5" max-interval="60" first-fast-retry="false" />
  </backend>
  <outbound>
    <base />
    <set-header name="x-apim-request-id" exists-action="override">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
  </outbound>
  <on-error>
    <base />
    <set-status code="503" reason="AI Service Temporarily Unavailable" />
    <set-header name="Retry-After" exists-action="override">
      <value>30</value>
    </set-header>
    <set-body>{"error": {"code": "ServiceUnavailable", "message": "The AI service is temporarily unavailable. Please retry after the indicated period."}}</set-body>
  </on-error>
</policies>'''
  }
}

// ============================================================================
// Operations — Chat Completions (generic path)
// ============================================================================

resource chatCompletionsOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: aiApi
  name: 'chat-completions'
  properties: {
    displayName: 'Chat Completions'
    description: 'Create chat completions via AI Foundry Model Router'
    method: 'POST'
    urlTemplate: '/chat/completions'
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
        description: 'Chat completion response'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 429
        description: 'Rate limit exceeded'
      }
      {
        statusCode: 503
        description: 'Service temporarily unavailable'
      }
    ]
  }
}

// ============================================================================
// Operations — Embeddings (generic path)
// ============================================================================

resource embeddingsOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: aiApi
  name: 'embeddings'
  properties: {
    displayName: 'Embeddings'
    description: 'Generate text embeddings via AI Foundry Model Router'
    method: 'POST'
    urlTemplate: '/embeddings'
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
        description: 'Embedding vectors'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 429
        description: 'Rate limit exceeded'
      }
    ]
  }
}

// ============================================================================
// Operations — Deployment-specific Chat Completions
// ============================================================================

resource deploymentsCompletionsOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: aiApi
  name: 'deployments-chat-completions'
  properties: {
    displayName: 'Deployment Chat Completions'
    description: 'Create chat completions targeting a specific model deployment (e.g., gpt-4o-router, gpt-4o-mini-router)'
    method: 'POST'
    urlTemplate: '/deployments/{deploymentId}/chat/completions'
    templateParameters: [
      {
        name: 'deploymentId'
        type: 'string'
        description: 'Model deployment name (e.g., gpt-4o-router, gpt-4o-mini-router)'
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
        statusCode: 200
        description: 'Chat completion response'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 429
        description: 'Rate limit exceeded'
      }
    ]
  }
}

// ============================================================================
// Operations — Deployment-specific Embeddings
// ============================================================================

resource deploymentsEmbeddingsOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: aiApi
  name: 'deployments-embeddings'
  properties: {
    displayName: 'Deployment Embeddings'
    description: 'Generate embeddings targeting a specific model deployment (e.g., text-embedding-ada-002)'
    method: 'POST'
    urlTemplate: '/deployments/{deploymentId}/embeddings'
    templateParameters: [
      {
        name: 'deploymentId'
        type: 'string'
        description: 'Model deployment name (e.g., text-embedding-ada-002)'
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
        statusCode: 200
        description: 'Embedding vectors'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 429
        description: 'Rate limit exceeded'
      }
    ]
  }
}

// ============================================================================
// Operations — Completions (legacy path)
// ============================================================================

resource completionsOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: aiApi
  name: 'completions'
  properties: {
    displayName: 'Completions'
    description: 'Create text completions via AI Foundry Model Router (legacy path)'
    method: 'POST'
    urlTemplate: '/completions'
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
        description: 'Completion response'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 429
        description: 'Rate limit exceeded'
      }
    ]
  }
}

// ============================================================================
// API Diagnostics — Application Insights logging for AI API
// ============================================================================

resource aiApiDiagnostics 'Microsoft.ApiManagement/service/apis/diagnostics@2025-06-01' = {
  parent: aiApi
  name: 'applicationinsights'
  properties: {
    loggerId: '${apim.id}/loggers/${apimLoggerName}'
    alwaysLog: 'allErrors'
    sampling: {
      samplingType: 'fixed'
      percentage: 100
    }
    frontend: {
      request: {
        headers: [
          'x-model'
          'x-apim-request-id'
        ]
        body: {
          bytes: 0
        }
      }
      response: {
        headers: [
          'x-apim-request-id'
          'x-ratelimit-remaining'
        ]
        body: {
          bytes: 0
        }
      }
    }
    backend: {
      request: {
        headers: [
          'x-model'
        ]
        body: {
          bytes: 0
        }
      }
      response: {
        headers: [
          'x-ratelimit-remaining-tokens'
        ]
        body: {
          bytes: 0
        }
      }
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('AI API resource ID')
output apiId string = aiApi.id

@description('AI API name')
output apiName string = aiApi.name

@description('AI API path')
output apiPath string = aiApi.properties.path