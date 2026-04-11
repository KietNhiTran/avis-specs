// ============================================================================
// Module: RBAC Role Assignments for Cosmos DB
// [DB-002] Cosmos DB local auth disabled — all access via Entra RBAC
// [DES-004] Least privilege — Data Contributor for Orchestrator/Climate/Market,
//           Data Reader for Dashboard
// ============================================================================

@description('Name of the Cosmos DB account to assign roles on')
param cosmosAccountName string

@description('Principal ID of the Orchestrator Container App managed identity (Data Contributor)')
param orchestratorPrincipalId string = ''

@description('Principal ID of the Climate Agent Container App managed identity (Data Contributor)')
param climatePrincipalId string = ''

@description('Principal ID of the Market Agent Container App managed identity (Data Contributor)')
param marketPrincipalId string = ''

@description('Principal ID of the Dashboard Container App managed identity (Data Reader)')
param dashboardPrincipalId string = ''

@description('Principal ID of the application user-assigned managed identity (Data Contributor for seeding)')
param appIdentityPrincipalId string = ''

// ---------------------------------------------------------------------------
// Built-in Cosmos DB Role Definition IDs
// ---------------------------------------------------------------------------

// Cosmos DB Built-in Data Contributor — read, write, delete data
// Role ID: 00000000-0000-0000-0000-000000000002
var cosmosDbDataContributorRoleId = '00000000-0000-0000-0000-000000000002'

// Cosmos DB Built-in Data Reader — read-only access to data
// Role ID: 00000000-0000-0000-0000-000000000001
var cosmosDbDataReaderRoleId = '00000000-0000-0000-0000-000000000001'

// ---------------------------------------------------------------------------
// Reference existing Cosmos DB account
// ---------------------------------------------------------------------------

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' existing = {
  name: cosmosAccountName
}

// ---------------------------------------------------------------------------
// Orchestrator Agent -> Cosmos DB Data Contributor
// Purpose: Write farmer/buyer profiles, matching records, conversations
// Scope: Entire Cosmos DB account
// ---------------------------------------------------------------------------

resource orchestratorDataContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = if (!empty(orchestratorPrincipalId)) {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, orchestratorPrincipalId, cosmosDbDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataContributorRoleId}'
    principalId: orchestratorPrincipalId
    scope: cosmosAccount.id
  }
}

// ---------------------------------------------------------------------------
// Climate Agent -> Cosmos DB Data Contributor
// Purpose: Write alert records, read farmer profiles for alert targeting
// Scope: Entire Cosmos DB account
// ---------------------------------------------------------------------------

resource climateDataContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = if (!empty(climatePrincipalId)) {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, climatePrincipalId, cosmosDbDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataContributorRoleId}'
    principalId: climatePrincipalId
    scope: cosmosAccount.id
  }
}

// ---------------------------------------------------------------------------
// Market Agent -> Cosmos DB Data Contributor
// Purpose: Write market alert records, read farmer/buyer profiles
// Scope: Entire Cosmos DB account
// ---------------------------------------------------------------------------

resource marketDataContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = if (!empty(marketPrincipalId)) {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, marketPrincipalId, cosmosDbDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataContributorRoleId}'
    principalId: marketPrincipalId
    scope: cosmosAccount.id
  }
}

// ---------------------------------------------------------------------------
// Dashboard -> Cosmos DB Data Reader
// Purpose: Read-only access to all data for visualization
// Scope: Entire Cosmos DB account
// ---------------------------------------------------------------------------

resource dashboardDataReader 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = if (!empty(dashboardPrincipalId)) {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, dashboardPrincipalId, cosmosDbDataReaderRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataReaderRoleId}'
    principalId: dashboardPrincipalId
    scope: cosmosAccount.id
  }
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

@description('Orchestrator data contributor role assignment ID (empty if principal not provided)')
output orchestratorDataContributorAssignmentId string = !empty(orchestratorPrincipalId) ? orchestratorDataContributor.name : ''

@description('Climate agent data contributor role assignment ID (empty if principal not provided)')
output climateDataContributorAssignmentId string = !empty(climatePrincipalId) ? climateDataContributor.name : ''

@description('Market agent data contributor role assignment ID (empty if principal not provided)')
output marketDataContributorAssignmentId string = !empty(marketPrincipalId) ? marketDataContributor.name : ''

@description('Dashboard data reader role assignment ID (empty if principal not provided)')
output dashboardDataReaderAssignmentId string = !empty(dashboardPrincipalId) ? dashboardDataReader.name : ''

@description('App identity data contributor role assignment ID (empty if principal not provided)')
output appIdentityDataContributorAssignmentId string = !empty(appIdentityPrincipalId) ? appIdentityDataContributor.name : ''
