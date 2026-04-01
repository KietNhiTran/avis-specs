// ============================================================================
// Voice API — Routes voice interaction traffic to Voice Gateway Container App
// Handles voice session management, audio streaming, and speaker verification
// ============================================================================

@description('APIM resource name')
@minLength(1)
param apimName string

@description('APIM Logger name for Application Insights diagnostics')
@minLength(1)
param apimLoggerName string

@description('Backend name for Voice Gateway Container App')
@minLength(1)
param backendName string

// ============================================================================
// Reference existing APIM
// ============================================================================

resource apim 'Microsoft.ApiManagement/service@2025-06-01' existing = {
  name: apimName
}

// ============================================================================
// Voice API Definition
// ============================================================================

resource voiceApi 'Microsoft.ApiManagement/service/apis@2025-06-01' = {
  parent: apim
  name: 'voice-api'
  properties: {
    displayName: 'AVIS Voice Gateway API'
    description: 'Voice interaction API for farmer voice sessions including speech-to-text, text-to-speech, and speaker verification'
    path: 'api/voice'
    protocols: [
      'https'
    ]
    subscriptionRequired: false
    apiType: 'http'
  }
}

// ============================================================================
// API-Level Policy — route to voice gateway backend with streaming timeout
// ============================================================================

resource voiceApiPolicy 'Microsoft.ApiManagement/service/apis/policies@2025-06-01' = {
  parent: voiceApi
  name: 'policy'
  properties: {
    format: 'xml'
    value: '''<policies>
  <inbound>
    <base />
    <set-backend-service backend-id="voice-gateway-backend" />
    <rate-limit calls="120" renewal-period="60" />
    <set-header name="x-apim-request-id" exists-action="override">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
  </inbound>
  <backend>
    <forward-request timeout="120" follow-redirects="false" buffer-request-body="false" />
  </backend>
  <outbound>
    <base />
    <set-header name="x-apim-request-id" exists-action="override">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
  </outbound>
  <on-error>
    <base />
    <set-status code="502" reason="Voice Service Unavailable" />
    <set-body>{"error": {"code": "VoiceServiceUnavailable", "message": "The voice service is temporarily unavailable."}}</set-body>
  </on-error>
</policies>'''
  }
}

// ============================================================================
// Operations — Create Voice Session
// ============================================================================

resource voiceSessionOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: voiceApi
  name: 'create-voice-session'
  properties: {
    displayName: 'Create Voice Session'
    description: 'Initialize a new voice session for a farmer interaction'
    method: 'POST'
    urlTemplate: '/session'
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
        description: 'Session created successfully with sessionId'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 400
        description: 'Invalid request'
      }
    ]
  }
}

// ============================================================================
// Operations — Audio Stream
// ============================================================================

resource voiceStreamOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: voiceApi
  name: 'voice-stream'
  properties: {
    displayName: 'Voice Audio Stream'
    description: 'Send audio chunk and receive audio response. Supports chunked HTTP for real-time voice interaction.'
    method: 'POST'
    urlTemplate: '/stream'
    request: {
      representations: [
        {
          contentType: 'application/octet-stream'
        }
        {
          contentType: 'application/json'
        }
      ]
    }
    responses: [
      {
        statusCode: 200
        description: 'Audio response with synthesized speech'
        representations: [
          {
            contentType: 'application/octet-stream'
          }
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 408
        description: 'Request timeout during audio processing'
      }
    ]
  }
}

// ============================================================================
// Operations — Speaker Verification
// ============================================================================

resource voiceVerifyOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: voiceApi
  name: 'speaker-verification'
  properties: {
    displayName: 'Speaker Verification'
    description: 'Verify farmer identity via voiceprint biometric (audio + farmerId)'
    method: 'POST'
    urlTemplate: '/verify'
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
        description: 'Verification result (verified/failed with confidence score)'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 401
        description: 'Voiceprint verification failed'
      }
    ]
  }
}

// ============================================================================
// Operations — Speaker Verification Fallback (personal info)
// ============================================================================

resource voiceVerifyFallbackOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: voiceApi
  name: 'speaker-verification-fallback'
  properties: {
    displayName: 'Speaker Verification Fallback'
    description: 'Fallback identity verification via personal information (name, DOB, address, phone, govId)'
    method: 'POST'
    urlTemplate: '/verify/fallback'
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
        description: 'Verification result with method used'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
      {
        statusCode: 401
        description: 'Personal information verification failed'
      }
    ]
  }
}

// ============================================================================
// Operations — Health Check
// ============================================================================

resource voiceHealthOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: voiceApi
  name: 'voice-health'
  properties: {
    displayName: 'Voice Gateway Health'
    description: 'Health check endpoint for Voice Gateway service'
    method: 'GET'
    urlTemplate: '/healthz'
    responses: [
      {
        statusCode: 200
        description: 'Service is healthy'
      }
      {
        statusCode: 503
        description: 'Service is unhealthy'
      }
    ]
  }
}

// ============================================================================
// Operations — Readiness Check
// ============================================================================

resource voiceReadyOp 'Microsoft.ApiManagement/service/apis/operations@2025-06-01' = {
  parent: voiceApi
  name: 'voice-ready'
  properties: {
    displayName: 'Voice Gateway Readiness'
    description: 'Readiness check — verifies Speech service connectivity'
    method: 'GET'
    urlTemplate: '/ready'
    responses: [
      {
        statusCode: 200
        description: 'Service is ready to accept requests'
      }
      {
        statusCode: 503
        description: 'Service is not ready (dependency unavailable)'
      }
    ]
  }
}

// ============================================================================
// API Diagnostics — Application Insights logging for Voice API
// ============================================================================

resource voiceApiDiagnostics 'Microsoft.ApiManagement/service/apis/diagnostics@2025-06-01' = {
  parent: voiceApi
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
          'x-apim-request-id'
          'x-session-id'
        ]
        body: {
          bytes: 0
        }
      }
      response: {
        headers: [
          'x-apim-request-id'
        ]
        body: {
          bytes: 0
        }
      }
    }
    backend: {
      request: {
        headers: [
          'x-session-id'
        ]
        body: {
          bytes: 0
        }
      }
      response: {
        headers: []
        body: {
          bytes: 0
        }
      }
    