// ============================================================================
// Module: RBAC Role Assignments for Cosmos DB
// [DB-002] Cosmos DB local auth disabled — all access via Entra RBAC
// [DES-004] Least privilege — Data Contributor for deployment identity (seeding)
//
// RBAC ownership boundary (Stage 2):
//   - App (deployment) identity → Data Contributor (for seed data)
//   Container App MIs → Cosmos DB are owned by Stage 4 (compute/rbac-cosmosdb.bicep)
// ============================================================================

@description('Name of the Cosmos DB account to assign roles on')
param cosmosAccountName string

@description('Principal ID of the application user-assigned managed identity (Data Contributor for seeding)')
param appIdentityPrincipalId string = ''

// ---------------------------------------------------------------------------
// Built-in Cosmos DB Role Definition IDs
// ---------------------------------------------------------------------------

// Cosmos DB Built-in Data Contributor — read, write, delete data
// Role ID: 00000000-0000-0000-0000-000000000002
var cosmosDbDataContributorRoleId = '00000000-0000-0000-0000-000000000002'

// ---------------------------------------------------------------------------
// Reference existing Cosmos DB account
// ---------------------------------------------------------------------------

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' existing = {
  name: cosmosAccountName
}

// ---------------------------------------------------------------------------
// App Identity -> Cosmos DB Data Contributor
// Purpose: Seed initial data during deployment (Stage 5)
// Scope: Entire Cosmos DB account
// ---------------------------------------------------------------------------

resource appIdentityDataContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = if (!empty(appIdentityPrincipalId)) {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, appIdentityPrincipalId, cosmosDbDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataContributorRoleId}'
    principalId: appIdentityPrincipalId
    scope: cosmosAccount.id
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('App identity data contributor role assignment ID (empty if principal not provided)')
output appIdentityDataContributorAssignmentId string = !empty(appIdentityPrincipalId) ? appIdentityDataContributor.name : ''
