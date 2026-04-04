using 'main.bicep'

param location = 'southeastasia'
param environment = 'dev'
param project = 'avis-prototype'

param tags = {
  Environment: 'dev'
  Project: 'avis-prototype'
  Stage: 'data'
  ManagedBy: 'bicep'
  Purpose: 'prototype'
  Zone: 'zd'
}

// Cross-stage references — populated from Stage 1 outputs
param appResourceGroupName = 'zd-rg-avis-dev-sea'
param monitoringResourceGroupName = 'pm-rg-avis-dev-sea'
param appIdentityName = 'zd-id-avis-dev-sea'
param logAnalyticsWorkspaceName = 'pm-log-avis-dev-sea'

// Storage configuration
param storageAccountName = 'zdstavisdevsea'
param storageSku = 'Standard_LRS'
param blobContainers = [
  'rag-documents'
  'seed-data'
]

// Deployer principal ID — override at deployment time:
//   --parameters deployerPrincipalId=$(az ad signed-in-user show --query id -o tsv)
param deployerPrincipalId = ''
param deployerPrincipalType = 'User'