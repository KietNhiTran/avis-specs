using 'main.bicep'

param location = 'southeastasia'
param environment = 'dev'
param project = 'avis-prototype'

param tags = {
  Environment: 'dev'
  Project: 'avis-prototype'
  Stage: 'data-layer'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}

// Cross-stage references — populated from Stage 1 outputs
param appResourceGroupName = 'zd-rg-avis-dev-sea'
param monitoringResourceGroupName = 'pm-rg-avis-dev-sea'
param appIdentityName = 'zd-id-avis-dev-sea'
param logAnalyticsWorkspaceName = 'pm-log-avis-dev-sea'

// Cosmos DB configuration
param cosmosAccountName = 'zd-cosmos-avis-dev-sea'
param cosmosDatabaseName = 'avis-db'

// Storage configuration
param storageAccountName = 'zdstavisdevsea'
param storageSku = 'Standard_LRS'
param blobContainers = [
  'rag-documents'
  'seed-data'
]

// Azure AI Search configuration
param searchServiceName = 'zd-srch-avis-dev-sea'
param searchSku = 'basic'
param searchReplicaCount = 1
param searchPartitionCount = 1

// RBAC configuration for Container Apps (leave empty for Stage 2 deployment)
// These will be populated when Container Apps are deployed in later stages
param orchestratorPrincipalId = ''
param climatePrincipalId = ''
param marketPrincipalId = ''
param dashboardPrincipalId = ''

// Azure OpenAI configuration (leave empty for Stage 2 deployment)
// This will be populated when Azure OpenAI is deployed in Stage 3
param openAiAccountName = ''

// Deployer principal ID — override at deployment time:
//   --parameters deployerPrincipalId=$(az ad signed-in-user show --query id -o tsv)
param deployerPrincipalId = ''
param deployerPrincipalType = 'User'
