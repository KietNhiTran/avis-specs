// ============================================================================
// Module: RBAC Role Assignments for Container Apps → Cosmos DB
// ============================================================================

@description('Cosmos DB account name')
param cosmosAccountName string

@description('Orchestrator CA principal ID (Data Contributor)')
param orchestratorPrincipalId string

@description('Climate CA principal ID (Data Contributor)')
param climatePrincipalId string

@description('Market CA principal ID (Data Contributor)')
param marketPrincipalId string

@description('Dashboard CA principal ID (Data Reader)')
param dashboardPrincipalId string

// Cosmos DB Built-in Role IDs
var cosmosDbDataContributorRoleId = '00000000-0000-0000-0000-000000000002'
var cosmosDbDataReaderRoleId = '00000000-0000-0000-0000-000000000001'

// Reference existing Cosmos DB account
resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' existing = {
  name: cosmosAccountName
}

// Orchestrator → Data Contributor
resource orchestratorContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, orchestratorPrincipalId, cosmosDbDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataContributorRoleId}'
    principalId: orchestratorPrincipalId
    scope: cosmosAccount.id
  }
}

// Climate → Data Contributor
resource climateContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, climatePrincipalId, cosmosDbDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataContributorRoleId}'
    principalId: climatePrincipalId
    scope: cosmosAccount.id
  }
}

// Market → Data Contributor
resource marketContributor 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, marketPrincipalId, cosmosDbDataContributorRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataContributorRoleId}'
    principalId: marketPrincipalId
    scope: cosmosAccount.id
  }
}

// Dashboard → Data Reader
resource dashboardReader 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = {
  parent: cosmosAccount
  name: guid(cosmosAccount.id, dashboardPrincipalId, cosmosDbDataReaderRoleId)
  properties: {
    roleDefinitionId: '${cosmosAccount.id}/sqlRoleDefinitions/${cosmosDbDataReaderRoleId}'
    principalId: dashboardPrincipalId
    scope: cosmosAccount.id
  }
}
