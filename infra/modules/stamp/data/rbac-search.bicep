// ============================================================================
// Module: RBAC Role Assignments for Azure AI Search
// [SRCH-002] AI Search local auth disabled — all access via Entra RBAC
// Assigns roles:
//   1. Search Service MI → Storage Blob Data Reader (for indexer)
//   2. Search Service MI → Cognitive Services User on AI Foundry V2 (for vectorization)
//   3. Climate Agent MI → Search Index Data Reader
//   4. Market Agent MI → Search Index Data Reader
// ============================================================================

@description('Name of the Azure AI Search service')
param searchServiceName string

@description('Principal ID of the Search service system-assigned managed identity')
param searchServicePrincipalId string

@description('Name of the Storage Account (for Blob Data Reader assignment)')
param storageAccountName string

@description('Name of the Azure AI Foundry V2 account (for Cognitive Services User assignment)')
param openAiAccountName string = ''

@description('Principal ID of the Climate Agent Container App managed identity')
param climatePrincipalId string = ''

@description('Principal ID of the Market Agent Container App managed identity')
param marketPrincipalId string = ''

// ---------------------------------------------------------------------------
// Built-in Role Definition IDs
// ---------------------------------------------------------------------------

// Storage Blob Data Reader — read blob data for indexer
var storageBlobDataReaderRoleId = '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'

// Cognitive Services User — call AI Foundry V2 for embeddings
var cognitiveServicesUserRoleId = 'a97b65f3-24c7-4388-baec-2e87135dc908'

// Search Index Data Reader — read search index data
var searchIndexDataReaderRoleId = '1407120a-92aa-4202-b7e9-c0e197c71c8f'

// ---------------------------------------------------------------------------
// Reference existing resources
// ---------------------------------------------------------------------------

resource searchService 'Microsoft.Search/searchServices@2024-06-01-preview' existing = {
  name: searchServiceName
}

resource storageAccount 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: storageAccountName
}

resource openAiAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' existing = if (!empty(openAiAccountName)) {
  name: openAiAccountName
}

// ---------------------------------------------------------------------------
// AI Search MI -> Storage Blob Data Reader
// Purpose: AI Search indexer reads RAG documents from Storage blob container
// Scope: Entire storage account
// ---------------------------------------------------------------------------

resource searchToBlobReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storageAccount.id, searchServicePrincipalId, storageBlobDataReaderRoleId)
  scope: storageAccount
  properties: {
    principalId: searchServicePrincipalId
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      storageBlobDataReaderRoleId
    )
    principalType: 'ServicePrincipal'
    description: 'AI Search MI: read blob data for indexer ingestion'
  }
}

// ---------------------------------------------------------------------------
// AI Search MI → Cognitive Services User on AI Foundry V2
// Purpose: AI Search calls AI Foundry V2 for embedding vectorization
// Scope: AI Foundry V2 resource
// Conditional: Only created when openAiAccountName is provided
// ---------------------------------------------------------------------------

resource searchToOpenAiUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(openAiAccountName)) {
  name: guid(openAiAccount.id, searchServicePrincipalId, cognitiveServicesUserRoleId)
  scope: openAiAccount
  properties: {
    principalId: searchServicePrincipalId
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      cognitiveServicesUserRoleId
    )
    principalType: 'ServicePrincipal'
    description: 'AI Search MI: call AI Foundry V2 for embedding vectorization'
  }
}

// ---------------------------------------------------------------------------
// Climate Agent MI -> Search Index Data Reader
// Purpose: Climate agent queries rice-knowledge index for RAG context
// Scope: AI Search service
// ---------------------------------------------------------------------------

resource climateToSearchReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(climatePrincipalId)) {
  name: guid(searchService.id, climatePrincipalId, searchIndexDataReaderRoleId)
  scope: searchService
  properties: {
    principalId: climatePrincipalId
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      searchIndexDataReaderRoleId
    )
    principalType: 'ServicePrincipal'
    description: 'Climate Agent MI: query rice-knowledge index for RAG context'
  }
}

// ---------------------------------------------------------------------------
// Market Agent MI -> Search Index Data Reader
// Purpose: Market agent queries rice-knowledge index for RAG context
// Scope: AI Search service
// ---------------------------------------------------------------------------

resource marketToSearchReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(marketPrincipalId)) {
  name: guid(searchService.id, marketPrincipalId, searchIndexDataReaderRoleId)
  scope: searchService
  properties: {
    principalId: marketPrincipalId
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      searchIndexDataReaderRoleId
    )
    principalType: 'ServicePrincipal'
    description: 'Market Agent MI: query rice-knowledge index for RAG context'
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Search to Blob Reader role assignment ID')
output searchToBlobReaderAssignmentId string = searchToBlobReader.id

@description('Search to AI Foundry User role assignment ID (empty if Foundry account not provided)')
output searchToOpenAiUserAssignmentId string = !empty(openAiAccountName) ? searchToOpenAiUser.id : ''

@description('Climate to Search Reader role assignment ID (empty if principal not provided)')
output climateToSearchReaderAssignmentId string = !empty(climatePrincipalId) ? climateToSearchReader.id : ''

@description('Market to Search Reader role assignment ID (empty if principal not provided)')
output marketToSearchReaderAssignmentId string = !empty(marketPrincipalId) ? marketToSearchReader.id : ''
