// ============================================================================
// Module: RBAC Role Assignments for Storage Account
// [BCP-008] Companion RBAC for disabled shared key access — applications
//           CANNOT authenticate without these assignments
// [ST-001]  Shared key is disabled; all access must be via Entra RBAC
// [DES-004] Least privilege — Reader for app identity, Contributor for deployer
// ============================================================================

@description('Name of the storage account to assign roles on')
param storageAccountName string

@description('Principal ID of the application user-assigned managed identity')
param appIdentityPrincipalId string

@description('Principal ID of the deployer identity (current user or service principal) — empty to skip')
param deployerPrincipalId string = ''

@description('Principal type of the deployer identity')
@allowed(['User', 'ServicePrincipal', 'Group'])
param deployerPrincipalType string = 'User'

// ---------------------------------------------------------------------------
// Built-in Role Definition IDs
// ---------------------------------------------------------------------------

// Storage Blob Data Reader — read-only access to blob data
var storageBlobDataReaderRoleId = '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'

// Storage Blob Data Contributor — read, write, delete blob data
var storageBlobDataContributorRoleId = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'

// ---------------------------------------------------------------------------
// Reference existing storage account
// ---------------------------------------------------------------------------

resource storageAccount 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: storageAccountName
}

// ---------------------------------------------------------------------------
// Application Identity -> Storage Blob Data Reader
// Purpose: AI Search indexer (via its own MI in Stage 2/3) reads rag-documents.
//          The shared app identity gets Reader for agent services that may
//          need to read seed data or RAG documents directly.
// Scope: Entire storage account
// ---------------------------------------------------------------------------

resource appIdentityBlobReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storageAccount.id, appIdentityPrincipalId, storageBlobDataReaderRoleId)
  scope: storageAccount
  properties: {
    principalId: appIdentityPrincipalId
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      storageBlobDataReaderRoleId
    )
    principalType: 'ServicePrincipal'
    description: 'AVIS app identity: read blob data (RAG documents, seed data)'
  }
}

// ---------------------------------------------------------------------------
// Deployer Identity -> Storage Blob Data Contributor
// Purpose: Upload RAG documents and seed data during deployment (Stage 5)
// Scope: Entire storage account
// Conditional: Only created when deployerPrincipalId is provided
// ---------------------------------------------------------------------------

resource deployerBlobContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(deployerPrincipalId)) {
  name: guid(storageAccount.id, deployerPrincipalId, storageBlobDataContributorRoleId)
  scope: storageAccount
  properties: {
    principalId: deployerPrincipalId
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      storageBlobDataContributorRoleId
    )
    principalType: deployerPrincipalType
    description: 'Deployer: upload RAG documents and seed data to blob storage'
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('App identity blob reader role assignment ID')
output appIdentityBlobReaderAssignmentId string = appIdentityBlobReader.id

@description('Deployer blob contributor role assignment ID (empty if deployer principal not provided)')
output deployerBlobContributorAssignmentId string = !empty(deployerPrincipalId) ? deployerBlobContributor.id : ''