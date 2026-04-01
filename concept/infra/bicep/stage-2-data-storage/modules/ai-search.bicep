// ============================================================================
// Module: Azure AI Search (Basic Tier)
//
// Security posture:
//   - Hybrid auth: Entra RBAC for queries + API key for admin/indexing
//   - disableLocalAuth: false (API keys needed for indexing operations)
//   - aadOrApiKey mode with http401WithBearerChallenge
//   - Admin API key stored in Key Vault (never output as deployment value)
//   - 3 Azure RBAC role assignments for managed identity:
//       - Search Index Data Reader (agent runtime RAG queries)
//       - Search Index Data Contributor (Data Generator writes documents)
//       - Search Service Contributor (Data Generator creates/manages indexes)
//   - Diagnostic settings to Log Analytics
//
// Index: rice-knowledge (created by Data Generator at runtime, not by infra)
// ============================================================================

@description('AI Search service name')
param name string

@description('Azure region')
param location string

@description('Tags to apply')
param tags object = {}

@description('Principal ID of the user-assigned managed identity for RBAC')
param managedIdentityPrincipalId string

@description('Log Analytics workspace resource ID for diagnostic settings')
param logAnalyticsWorkspaceId string

@description('Key Vault name for storing the search admin key')
param keyVaultName string

// ---------------------------------------------------------------------------
// Azure AI Search Service
// ---------------------------------------------------------------------------

resource searchService 'Microsoft.Search/searchServices@2025-06-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: 'basic'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    replicaCount: 1
    partitionCount: 1
    hostingMode: 'default'
    publicNetworkAccess: 'enabled'
    disableLocalAuth: false
    authOptions: {
      aadOrApiKey: {
        aadAuthFailureMode: 'http401WithBearerChallenge'
      }
    }
  }
}

// ---------------------------------------------------------------------------
// RBAC Role Assignments for User-Assigned Managed Identity
//
// Three roles are assigned to support the full lifecycle:
//   1. Search Index Data Reader — runtime RAG queries from all agents
//   2. Search Index Data Contributor — Data Generator uploads documents
//   3. Search Service Contributor — Data Generator creates/manages indexes
// ---------------------------------------------------------------------------

// Search Index Data Reader — runtime RAG queries from agents
var searchIndexDataReaderRoleId = '1407120a-92aa-4202-b7e9-c0e197c71c8f'

resource searchIndexDataReaderAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(searchService.id, managedIdentityPrincipalId, searchIndexDataReaderRoleId)
  scope: searchService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', searchIndexDataReaderRoleId)
    principalId: managedIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// Search Index Data Contributor — Data Generator writes to index
var searchIndexDataContributorRoleId = '8bbe4f3e-f6e5-4a9b-b027-94ac5b4d2ab0'

resource searchIndexDataContributorAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(searchService.id, managedIdentityPrincipalId, searchIndexDataContributorRoleId)
  scope: searchService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', searchIndexDataContributorRoleId)
    principalId: managedIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// Search Service Contributor — Data Generator creates/manages indexes and service config
var searchServiceContributorRoleId = '7ca78c08-252a-4471-8644-bb5ff32d4ba0'

resource searchServiceContributorAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(searchService.id, managedIdentityPrincipalId, searchServiceContributorRoleId)
  scope: searchService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', searchServiceContributorRoleId)
    principalId: managedIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// ---------------------------------------------------------------------------
// Store Search Admin Key in Key Vault
//
// The admin key is needed for indexing operations by the Data Generator
// container. It is stored in Key Vault and accessed via managed identity.
// The key is NEVER exposed as a deployment output.
// ---------------------------------------------------------------------------

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

resource searchAdminKeySecret 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'search-admin-key'
  properties: {
    value: searchService.listAdminKeys().primaryKey
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

resource searchEndpointSecret 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'search-service-endpoint'
  properties: {
    value: 'https://${searchService.name}.search.windows.net'
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ---------------------------------------------------------------------------
// Diagnostic Settings
//
// NOTE: Microsoft.Insights/diagnosticSettings does not have a 2025-06-01
// API version. 2021-05-01-preview is the current widely-used stable version
// for this resource type. This is a known deviation from the project-wide
// API version pin and is documented as acceptable.
// ---------------------------------------------------------------------------

resource diagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${name}'
  scope: searchService
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'OperationLogs'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

// ---------------------------------------------------------------------------
// Outputs
//
// NOTE: No sensitive values (admin keys) are output. The admin key is stored
// in Key Vault only. The endpoint URL is safe to output (not a secret).
// ---------------------------------------------------------------------------

@description('AI Search service resource ID')
output serviceId string = searchService.id

@description('AI Search service name')
output serviceName string = searchService.name

@description('AI Search service endpoint (HTTPS)')
output endpoint string = 'https://${searchService.name}.search.windows.net'