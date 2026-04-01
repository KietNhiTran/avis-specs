using './main.bicep'

param location = 'australiaeast'
param environment = 'dev'
param project = 'avis-prototype'
param projectShort = 'avis'
param foundationResourceGroupName = 'zd-rg-avis-dev-ase'
param managedIdentityName = 'zd-id-avis-dev-ase'

// Populated at deploy time from Stage 1 outputs or Azure query
// Leave empty to skip diagnostic settings
param logAnalyticsWorkspaceId = ''