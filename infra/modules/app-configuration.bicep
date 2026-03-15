// ──────────────────────────────────────────────────────────────────────────────
// Module:  Azure App Configuration
// Purpose: Hierarchical configuration management with label-based overrides
//          (FR-010 – centralised config, FR-011 – village-level override,
//           FR-012 – config audit trail)
// Task:    T008 (Phase 2)
// ──────────────────────────────────────────────────────────────────────────────

@description('Name of the App Configuration store.')
param name string

@description('Azure region for the resource.')
param location string

@description('Resource tags.')
param tags object = {}

@description('Principal ID to assign App Configuration Data Reader role.')
param readerPrincipalId string = ''

// ── App Configuration Store ──────────────────────────────────────────────────

resource appConfig 'Microsoft.AppConfiguration/configurationStores@2023-03-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: 'standard'
  }
  properties: {
    publicNetworkAccess: 'Enabled' // Restricted via Private Endpoints in production
    disableLocalAuth: true // Force Entra ID authentication only
  }
}

// ── Well-Known System Config Keys ────────────────────────────────────────────
// Label: system (default scope per data-model.md label hierarchy)

var systemConfigKeys = [
  {
    key: 'avis/messaging/retention-hours'
    value: '72'
    contentType: 'text/plain'
  }
  {
    key: 'avis/messaging/queue-alert-threshold-pct'
    value: '80'
    contentType: 'text/plain'
  }
  {
    key: 'avis/agent/heartbeat-interval-seconds'
    value: '30'
    contentType: 'text/plain'
  }
  {
    key: 'avis/agent/inactive-timeout-seconds'
    value: '90'
    contentType: 'text/plain'
  }
]

resource configKeyValues 'Microsoft.AppConfiguration/configurationStores/keyValues@2023-03-01' = [
  for config in systemConfigKeys: {
    name: '${replace(config.key, '/', '~2F')}$system'
    parent: appConfig
    properties: {
      value: config.value
      contentType: config.contentType
      tags: {
        scope: 'system'
      }
    }
  }
]

// ── RBAC: App Configuration Data Reader ──────────────────────────────────────
// Role definition ID: 516239f1-63e1-4d78-a4de-a74fb236a071

resource dataReaderAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (readerPrincipalId != '') {
  name: guid(appConfig.id, readerPrincipalId, '516239f1-63e1-4d78-a4de-a74fb236a071')
  scope: appConfig
  properties: {
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      '516239f1-63e1-4d78-a4de-a74fb236a071'
    )
    principalId: readerPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('Resource ID of the App Configuration store.')
output id string = appConfig.id

@description('Name of the App Configuration store.')
output name string = appConfig.name

@description('Endpoint URL of the App Configuration store.')
output endpoint string = appConfig.properties.endpoint
