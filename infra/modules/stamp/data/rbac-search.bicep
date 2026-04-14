// ============================================================================
// Module: RBAC Role Assignments for Azure AI Search
// [SRCH-002] AI Search local auth disabled — all access via Entra RBAC
// Assigns roles:
//   1. Search Service MI → Storage Blob Data Reader (for indexer)
//
// RBAC ownership boundary (Stage 2):
//   - Search MI → AI Foundry (Cognitive Services User) is owned by Stage 3
//     (ai-services/ai-services.bicep), wired via data.outputs.searchServicePrincipalId
//   - Climate/Market MI → Search Index Data Reader is owned by Stage 4
//     (compute/rbac-search.bicep)
// ============================================================================

@description('Name of the Azure AI Search service')
param searchServiceName string

@description('Principal ID of the Search service system-assigned managed identity')
param searchServicePrincipalId string

@description('Name of the Storage Account (for Blob Data Reader assignment)')
param storageAccountName string

// ---------------------------------------------------------------------------
// Built-in Role Definition IDs
// ---------------------------------------------------------------------------

// Storage Blob Data Reader — read blob data for indexer
var storageBlobDataReaderRoleId = '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'

// ---------------------------------------------------------------------------
// Reference existing resources
// ---------------------------------------------------------------------------

resource storageAccount 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: storageAccountName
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
// Outputs
// ---------------------------------------------------------------------------

@description('Search to Blob Reader role assignment ID')
output searchToBlobReaderAssignmentId string = searchToBlobReader.id
