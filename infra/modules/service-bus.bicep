// ──────────────────────────────────────────────────────────────────────────────
// Module:  Azure Service Bus
// Purpose: Async pub/sub messaging for inter-agent communication
//          (FR-005 – topic-based, FR-007 – at-least-once, FR-008 – ordering,
//           FR-009 – 72h retention, FR-025 – retry, FR-028 – dead-letter)
// Tasks:   T007 (Phase 2), T053 (Phase 7 — US5)
// ──────────────────────────────────────────────────────────────────────────────

@description('Name of the Service Bus namespace.')
param name string

@description('Azure region for the resource.')
param location string

@description('Resource tags.')
param tags object = {}

@description('Default message retention in hours (ISO 8601 duration computed).')
@minValue(1)
@maxValue(336)
param retentionHours int = 72

// ── Namespace ────────────────────────────────────────────────────────────────

resource serviceBusNamespace 'Microsoft.ServiceBus/namespaces@2022-10-01-preview' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: 'Standard'
    tier: 'Standard'
  }
  properties: {
    publicNetworkAccess: 'Enabled' // Restricted via Private Endpoints in production
    minimumTlsVersion: '1.2'      // T053: Enforce TLS 1.2+ minimum (FR-019)
  }
}

// ── Default Topics ───────────────────────────────────────────────────────────
// Echo agent topics for the MVP reference implementation

var defaultTopics = [
  'echo-requests'
  'echo-responses'
]

var retentionDuration = 'PT${retentionHours}H'

resource topics 'Microsoft.ServiceBus/namespaces/topics@2022-10-01-preview' = [
  for topicName in defaultTopics: {
    name: topicName
    parent: serviceBusNamespace
    properties: {
      defaultMessageTimeToLive: retentionDuration
      maxSizeInMegabytes: 1024
      requiresDuplicateDetection: true
      duplicateDetectionHistoryTimeWindow: 'PT10M'
      enablePartitioning: false // Partition count 1 for ordering guarantees (FR-008)
      supportOrdering: true
    }
  }
]

// ── Subscriptions ────────────────────────────────────────────────────────────
// Default subscriptions for echo agent

resource echoRequestsSub 'Microsoft.ServiceBus/namespaces/topics/subscriptions@2022-10-01-preview' = {
  name: 'echo-agent'
  parent: topics[0] // echo-requests
  properties: {
    defaultMessageTimeToLive: retentionDuration
    deadLetteringOnMessageExpiration: true
    deadLetteringOnFilterEvaluationExceptions: true
    maxDeliveryCount: 3 // FR-025: max 3 retries before dead-letter
    requiresSession: true // FR-008: session-based ordering support
    lockDuration: 'PT1M'
  }
}

resource echoResponsesSub 'Microsoft.ServiceBus/namespaces/topics/subscriptions@2022-10-01-preview' = {
  name: 'echo-agent'
  parent: topics[1] // echo-responses
  properties: {
    defaultMessageTimeToLive: retentionDuration
    deadLetteringOnMessageExpiration: true
    deadLetteringOnFilterEvaluationExceptions: true
    maxDeliveryCount: 3
    requiresSession: true
    lockDuration: 'PT1M'
  }
}

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('Resource ID of the Service Bus namespace.')
output id string = serviceBusNamespace.id

@description('Name of the Service Bus namespace.')
output name string = serviceBusNamespace.name

@description('Fully qualified Service Bus namespace URI.')
output namespaceUri string = '${serviceBusNamespace.name}.servicebus.windows.net'

@description('Service Bus endpoint.')
output endpoint string = serviceBusNamespace.properties.serviceBusEndpoint
