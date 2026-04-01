// ============================================================================
// Stage 6: Container Apps Environment
// Deploys the shared Container Apps managed environment for all AVIS agents
// ============================================================================

@description('Azure region for all resources')
param location string = 'australiaeast'

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project identifier')
param project string = 'avis-prototype'

// ============================================================================
// Cross-Stage Parameters (from Stage 1: Foundation)
// ============================================================================

@description('Name of the application resource group (from Stage 1)')
param applicationResourceGroupName string

@description('Name of the Log Analytics workspace (from Stage 1)')
param logAnalyticsWorkspaceName string

@description('Name of the monitoring resource group (from Stage 1)')
param monitoringResourceGroupName string

// ============================================================================
// Tags
// ============================================================================

@description('Tags to apply to all resources')
param tags object = {
  Environment: environment
  Purpose: 'prototype'
  Project: project
  Stage: 'compute'
  ManagedBy: 'bicep'
}

// ============================================================================
// Variables
// ============================================================================

var containerAppsEnvironmentName = 'zd-cae-agents-dev-ase'

// ============================================================================
// Existing Resources (from prior stages)
// ============================================================================

// Reference the Log Analytics workspace from Stage 1 (in the monitoring RG)
// NOTE: Microsoft.OperationalInsights/workspaces@2025-06-01 does not exist.
// Using 2023-09-01 which is the latest available GA version.
resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
  scope: resourceGroup(monitoringResourceGroupName)
}

// ============================================================================
// Modules
// ============================================================================

module containerEnvironment 'modules/container-environment.bicep' = {
  name: 'container-environment-deployment'
  params: {
    name: containerAppsEnvironmentName
    location: location
    tags: tags
    logAnalyticsCustomerId: logAnalyticsWorkspace.properties.customerId
    logAnalyticsSharedKey: logAnalyticsWorkspace.listKeys().primarySharedKey
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Container Apps Environment resource ID')
output containerAppsEnvironmentId string = containerEnvironment.outputs.id

@description('Container Apps Environment name')
output containerAppsEnvironmentName string = containerEnvironment.outputs.name

@description('Container Apps Environment default domain')
output containerAppsEnvironmentDefaultDomain string = containerEnvironment.outputs.defaultDomain

@description('Container Apps Environment static IP address')
output containerAppsEnvironmentStaticIp string = containerEnvironment.outputs.staticIp

@description('Application resource group name (pass-through for downstream stages)')
output applicationResourceGroupName string = applicationResourceGroupName

@description('Monitoring resource group name (pass-through for downstream stages)')
output monitoringResourceGroupName string = monitoringResourceGroupName

@description('Log Analytics workspace name (pass-through for downstream stages)')
output logAnalyticsWorkspaceName string = logAnalyticsWorkspaceName