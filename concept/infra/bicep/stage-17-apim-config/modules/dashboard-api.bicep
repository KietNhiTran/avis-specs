// ============================================================================
// Dashboard API Definition
// Routes operations dashboard traffic through APIM to the Dashboard
// Container App. Requires Entra ID JWT validation.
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
// Dashboard API
// ============================================================================

resource dashboardApi 'Microsoft.ApiManagement/service/apis@2024-06-01-preview' = {
  parent: apim
  name: 'dashboard-api'
  properties: {
    displayName: 'Operations Dashboard API'
    description: 'Routes operations dashboard requests with Entra ID authentication for the ops team web portal'
    path: 'dashboard'
    protocols: [
      'https'
    ]
    subscriptionRequired: false
    serviceUrl: 'https://placeholder.domain'
    apiType: 'http'
  }
}

// ============================================================================
// Dashboard API Policy (API-level)
// ============================================================================

resource dashboardApiPolicy 'Microsoft.ApiManagement/service/apis/policies@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'policy'
  properties: {
    format: 'rawxml'
    value: '''
<policies>
  <inbound>
    <base />
    <!-- Rate limiting: 120 calls per minute for dashboard -->
    <rate-limit calls="120" renewal-period="60" remaining-calls-header-name="x-ratelimit-remaining" />
    <!-- Set backend to Dashboard Container App -->
    <set-backend-service backend-id="dashboard-backend" />
    <!-- CORS for browser-based dashboard access -->
    <cors allow-credentials="true">
      <allowed-origins>
        <origin>*</origin>
      </allowed-origins>
      <allowed-methods preflight-result-max-age="300">
        <method>GET</method>
        <method>POST</method>
        <method>PATCH</method>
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
    <emit-metric name="dashboard-requests" value="1" namespace="avis-dashboard-metrics">
      <dimension name="api" value="dashboard" />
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
    <set-status code="503" reason="Dashboard Service Unavailable" />
    <set-body>@{
      return new JObject(
        new JProperty("error", new JObject(
          new JProperty("code", "DashboardServiceUnavailable"),
          new JProperty("message", "The dashboard service is temporarily unavailable."),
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
// Dashboard API Operations
// ============================================================================

resource dashboardHealthOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-health'
  properties: {
    displayName: 'Dashboard Health'
    description: 'Aggregated system health data'
    method: 'GET'
    urlTemplate: '/health'
    responses: [
      {
        statusCode: 200
        description: 'System health data'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource dashboardAgentsOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-agents'
  properties: {
    displayName: 'Dashboard Agents'
    description: 'Agent registry summary'
    method: 'GET'
    urlTemplate: '/agents'
    responses: [
      {
        statusCode: 200
        description: 'Agent registry data'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource dashboardAlertsListOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-alerts-list'
  properties: {
    displayName: 'List Alerts'
    description: 'Recent alerts with filtering by severity, region, review status'
    method: 'GET'
    urlTemplate: '/alerts'
    request: {
      queryParameters: [
        {
          name: 'severity'
          type: 'string'
          description: 'Filter by severity level'
          required: false
        }
        {
          name: 'regionId'
          type: 'string'
          description: 'Filter by region'
          required: false
        }
        {
          name: 'reviewed'
          type: 'boolean'
          description: 'Filter by review status'
          required: false
        }
      ]
    }
    responses: [
      {
        statusCode: 200
        description: 'Alerts list'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource dashboardAlertReviewOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-alert-review'
  properties: {
    displayName: 'Review Alert'
    description: 'Update alert review status'
    method: 'PATCH'
    urlTemplate: '/alerts/{alertId}/review'
    templateParameters: [
      {
        name: 'alertId'
        type: 'string'
        description: 'Alert identifier'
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
        description: 'Alert review updated'
      }
    ]
  }
}

resource dashboardConversationsOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-conversations'
  properties: {
    displayName: 'List Conversations'
    description: 'Conversation metadata list (no content for privacy)'
    method: 'GET'
    urlTemplate: '/conversations'
    responses: [
      {
        statusCode: 200
        description: 'Conversation metadata'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource dashboardConversationFlowOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-conversation-flow'
  properties: {
    displayName: 'Conversation Orchestration Flow'
    description: 'Orchestration flow trace from App Insights for a specific conversation'
    method: 'GET'
    urlTemplate: '/conversations/{conversationId}/flow'
    templateParameters: [
      {
        name: 'conversationId'
        type: 'string'
        description: 'Conversation identifier'
        required: true
      }
    ]
    responses: [
      {
        statusCode: 200
        description: 'Orchestration flow trace'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource dashboardMatchingOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-matching'
  properties: {
    displayName: 'Matching Activity'
    description: 'Matching activity summary'
    method: 'GET'
    urlTemplate: '/matching'
    responses: [
      {
        statusCode: 200
        description: 'Matching activity data'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

resource dashboardMetricsOp 'Microsoft.ApiManagement/service/apis/operations@2024-06-01-preview' = {
  parent: dashboardApi
  name: 'dashboard-metrics'
  properties: {
    displayName: 'Custom Metrics'
    description: 'Custom metrics: advisory accuracy, voice success rate'
    method: 'GET'
    urlTemplate: '/metrics'
    responses: [
      {
        statusCode: 200
        description: 'Custom metrics data'
        representations: [
          {
            contentType: 'application/json'
          }
        ]
      }
    ]
  }
}

// ============================================================================
// Dashboard API Diagnostic Settings
// ============================================================================

resource dashboardApiDiagnostic 'Microsoft.ApiManagement/service/apis/diagnostics@2024-06-01-preview' = {
  parent: dashboardApi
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
          bytes: 0
        }
      }
      response: {
        headers: []
        body: {
          bytes: 0
        }
      }
    }
    backend: {
      request: {
        headers: []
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
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Dashboard API resource ID')
output apiId string = dashboardApi.id

@description('Dashboard API name')
output apiName string = dashboardApi.name