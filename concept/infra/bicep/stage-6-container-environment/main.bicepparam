using './main.bicep'

param location = 'australiaeast'
param environment = 'dev'
param project = 'avis-prototype'

// Cross-stage references — these are default values that get overridden
// at deployment time from stage-1-outputs.json via CLI --parameters overrides
param applicationResourceGroupName = 'zd-rg-avis-dev-ase'
param monitoringResourceGroupName = 'pm-rg-avis-dev-ase'
param logAnalyticsWorkspaceName = 'pm-log-avis-dev-ase'

param tags = {
  Environment: 'dev'
  Purpose: 'prototype'
  Project: 'avis-prototype'
  Stage: 'compute'
  ManagedBy: 'bicep'
}