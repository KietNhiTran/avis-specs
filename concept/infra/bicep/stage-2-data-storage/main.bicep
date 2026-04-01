// ============================================================================
// Stage 2: Data Storage — Orchestrator
//
// Deploys:
//   - Azure Cosmos DB (Serverless, NoSQL API) with Entra RBAC only
//   - Azure AI Search (Basic tier) with hybrid auth (Entra + API key)
//   - Cosmos DB SQL role assignment for managed identity
//   - Azure RBAC role assignments for AI Search
//   - Diagnostic settings for both services
//   - AI Search admin key stored in Key Vault
//
// Cross-stage dependencies (from Stage 1):
//   - Application resource group (existing)
//   - User-assigned managed identity (principalId for RBAC)
//   - Log Analytics workspace (for diagnostic settings)
//   - Key Vault (for storing AI Search admin key)
// ============================================================================

@description('Azure region for all resources')
param location string

@description('Application resource group name from Stage 1')
param appResourceGroupName string

@description('Monitoring resource group name from Stage 1')
param monitoringResourceGroupName string

@description('Log Analytics workspace resource ID from Stage 1')
param logAnalyticsWorkspaceId string

@description('Principal ID of the user-assigned managed identity from Stage 1')
param managedIdentityPrincipalId string

@description('Name of the user-assigned managed identity from Stage 1')
param managedIdentityName string

@description('Resource ID of the user-assigned managed identity from Stage 1')
param managedIdentityResourceId string

@description('Key Vault name from Stage 1')
param keyVaultName string

@description('Cosmos DB account name')
param cosmosDbAccountName string

@description('Cosmos DB database name')
param cosmosDbDatabaseName string

@description('AI Search service name')
param aiSearchServiceName string

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project identifier')
param project string = 'avis-prototype'

// ---------------------------------------------------------------------------
// Tags
// ---------------------------------------------------------------------------

var commonTags = {
  Environment: environment
  Purpose: 'prototype'
  Project: project
  Stage: 'data'
  ManagedBy: 'bicep'
}

// ---------------------------------------------------------------------------
// Module: Azure Cosmos DB
// ---------------------------------------------------------------------------

module cosmosDb 'modules/cosmos-db.bicep' = {
  name: 'cosmos-db-deployment-${uniqueString(deployment().name)}'
  params: {
    name: cosmosDbAccountName
    databaseName: cosmosDbDatabaseName
    location: location
    tags: union(commonTags, {
      Purpose: 'operational-data-store'
    })
    managedIdentityPrincipalId: managedIdentityPrincipalId
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
  }
}

// ---------------------------------------------------------------------------
// Module: Azure AI Search
// ---------------------------------------------------------------------------

module aiSearch 'modules/ai-search.bicep' = {
  name: 'ai-search-deployment-${uniqueString(deployment().name)}'
  params: {
    name: aiSearchServiceName
    location: location
    tags: union(commonTags, {
      Purpose: 'rag-knowledge-base'
    })
    managedIdentityPrincipalId: managedIdentityPrincipalId
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
    keyVaultName: keyVaultName
  }
}

// ---------------------------------------------------------------------------
// Outputs — ALL values needed by downstream stages
// ---------------------------------------------------------------------------

// Cosmos DB outputs
@description('Cosmos DB account resource ID')
output cosmosDbAccountId string = cosmosDb.outputs.accountId

@description('Cosmos DB account name')
output cosmosDbAccountName string = cosmosDb.outputs.accountName

@description('Cosmos DB account endpoint (HTTPS)')
output cosmosDbEndpoint string = cosmosDb.outputs.endpoint

@description('Cosmos DB database name')
output cosmosDbDatabaseName string = cosmosDb.outputs.databaseName

// AI Search outputs
@description('AI Search service resource ID')
output aiSearchServiceId string = aiSearch.outputs.serviceId

@description('AI Search service name')
output aiSearchServiceName string = aiSearch.outputs.serviceName

@description('AI Search service endpoint (HTTPS)')
output aiSearchEndpoint string = aiSearch.outputs.endpoint

// Pass-through outputs from Stage 1 for downstream stage convenience
@description('Application resource group name (pass-through from Stage 1)')
output appResourceGroupName string = appResourceGroupName

@description('Monitoring resource group name (pass-through from Stage 1)')
output monitoringResourceGroupName string = monitoringResourceGroupName

@description('Managed identity principal ID (pass-through from Stage 1)')
output managedIdentityPrincipalId string = managedIdentityPrincipalId

@description('Managed identity name (pass-through from Stage 1)')
output managedIdentityName string = managedIdentityName

@description('Managed identity resource ID (pass-through from Stage 1)')
output managedIdentityResourceId string = managedIdentityResourceId

@description('Key Vault name (pass-through from Stage 1)')
output keyVaultName string = keyVaultName

@description('Log Analytics workspace ID (pass-through from Stage 1)')
output logAnalyticsWorkspaceId string = logAnalyticsWorkspaceId