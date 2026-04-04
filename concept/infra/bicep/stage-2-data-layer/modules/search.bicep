// ============================================================================
// Module: Azure AI Search Service
// Creates AI Search service with Basic SKU and RBAC-only authentication
// [SRCH-001] Basic SKU with 1 replica, 1 partition for prototype
// [SRCH-002] Local (API key) authentication disabled — Entra RBAC only
// [SRCH-003] System-assigned managed identity for accessing Storage and OpenAI
// ============================================================================

@description('Name of the Azure AI Search service')
param searchServiceName string

@description('Azure region for the search service')
param location string

@description('Tags to apply to the search service')
param tags object

@description('Search service SKU')
@allowed(['free', 'basic', 'standard', 'standard2', 'standard3', 'storage_optimized_l1', 'storage_optimized_l2'])
param searchSku string = 'basic'

@description('Number of replicas (Basic SKU: 1-3)')
@minValue(1)
@maxValue(3)
param replicaCount int = 1

@description('Number of partitions (Basic SKU: 1 only)')
@minValue(1)
@maxValue(1)
param partitionCount int = 1

// ---------------------------------------------------------------------------
// Azure AI Search Service
// ---------------------------------------------------------------------------

resource searchService 'Microsoft.Search/searchServices@2024-06-01-preview' = {
  name: searchServiceName
  location: location
  tags: tags
  sku: {
    name: searchSku
  }
  identity: {
    // [SRCH-003] System-assigned managed identity for RBAC to Storage and OpenAI
    type: 'SystemAssigned'
  }
  properties: {
    // [SRCH-001] Basic SKU with 1 replica, 1 partition
    replicaCount: replicaCount
    partitionCount: partitionCount

    // [SRCH-002] Disable local (API key) authentication — Entra RBAC only
    disableLocalAuth: true

    // RBAC-only authentication model
    authOptions: {
      aadOrApiKey: {
        aadAuthFailureMode: 'http401WithBearerChallenge'
      }
    }

    // Public network access — enabled for prototype
    publicNetworkAccess: 'enabled'

    // Semantic search disabled (requires Standard SKU or higher)
    semanticSearch: 'disabled'

    // Hosting mode — default (not high density, which is Standard3+ only)
    hostingMode: 'default'
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Search service resource ID')
output searchServiceId string = searchService.id

@description('Search service name')
output searchServiceName string = searchService.name

@description('Search service endpoint (https://<name>.search.windows.net)')
output searchServiceEndpoint string = 'https://${searchService.name}.search.windows.net'

@description('Search service system-assigned managed identity principal ID')
output searchServicePrincipalId string = searchService.identity.principalId

@description('Search service system-assigned managed identity tenant ID')
output searchServiceTenantId string = searchService.identity.tenantId
