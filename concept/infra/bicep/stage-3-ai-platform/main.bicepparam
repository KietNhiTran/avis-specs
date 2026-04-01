using './main.bicep'

// Cross-stage references from Stage 1: Foundation
param appResourceGroupName = 'zd-rg-avis-dev-ase'
param monitoringResourceGroupName = 'pm-rg-avis-dev-ase'
param managedIdentityName = 'zd-id-avis-dev-ase'
param logAnalyticsWorkspaceName = 'pm-log-avis-dev-ase'
param appInsightsName = 'pm-appi-avis-dev-ase'
param keyVaultName = 'zd-kv-avis-dev-ase'

// This stage configuration
param location = 'australiaeast'
param environment = 'dev'
param projectName = 'avis-prototype'
param aiHubStorageAccountName = 'zdstaifdevase'
param aiHubName = 'zd-aifhub-avis-dev-ase'
param aiProjectName = 'zd-aif-avis-dev-ase'
param speechServiceName = 'zd-spch-avis-dev-ase'