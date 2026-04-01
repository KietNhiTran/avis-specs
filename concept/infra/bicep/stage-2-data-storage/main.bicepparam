using './main.bicep'

param location = 'southeastasia'
param environment = 'dev'
param project = 'avis-prototype'

// Cosmos DB configuration
param cosmosDbAccountName = 'zd-cosmos-avis-dev-ase'
param cosmosDbDatabaseName = 'avis-db'

// AI Search configuration
param aiSearchServiceName = 'zd-srch-avis-dev-ase'

// Cross-stage references from Stage 1 (populated by deploy.sh via environment variables)
param appResourceGroupName = readEnvironmentVariable('APP_RESOURCE_GROUP_NAME', 'REQUIRED_FROM_STAGE_1')
param monitoringResourceGroupName = readEnvironmentVariable('MONITORING_RESOURCE_GROUP_NAME', 'REQUIRED_FROM_STAGE_1')
param logAnalyticsWorkspaceId = readEnvironmentVariable('LOG_ANALYTICS_WORKSPACE_ID', 'REQUIRED_FROM_STAGE_1')
param managedIdentityPrincipalId = readEnvironmentVariable('MANAGED_IDENTITY_PRINCIPAL_ID', 'REQUIRED_FROM_STAGE_1')
param managedIdentityName = readEnvironmentVariable('MANAGED_IDENTITY_NAME', 'REQUIRED_FROM_STAGE_1')
param managedIdentityResourceId = readEnvironmentVariable('MANAGED_IDENTITY_RESOURCE_ID', 'REQUIRED_FROM_STAGE_1')
param keyVaultName = readEnvironmentVariable('KEY_VAULT_NAME', 'REQUIRED_FROM_STAGE_1')