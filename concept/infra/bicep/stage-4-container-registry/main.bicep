// ============================================================================
// Stage 4: Container Registry
// Deploys Azure Container Registry (Basic) with AcrPull RBAC for the shared
// user-assigned managed identity from Stage 1, plus diagnostic settings.
// ============================================================================

@description('Azure region for all resources')
param location string = 'australiaeast'

@description('Deployment environment')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project name for tagging')
param project string = 'avis-prototype'

@description('Short project identifier for resource naming')
param projectShort string = 'avis'

@description('Foundation resource group name from Stage 1')
param foundationResourceGroupName string = 'zd-rg-avis-dev-ase'

@description('User-assigned managed identity name from Stage 1')
param managedIdentityName string = 'zd-id-avis-dev-ase'

@description('Log Analytics workspace resource ID from Stage 1 (empty to skip diagnostics)')
param logAnalyticsWorkspaceId string = ''

// ============================================================================
// Variables
// ============================================================================

var commonTags = {
  Environment: environment
  Purpose: 'prototype'
  Project: project
  Stage: 'compute'
  ManagedBy: 'bicep'
}

// ACR names must be alphanumeric only, 5-50 characters
var containerRegistryName = 'zdacr${projectShort}dev${substring(location, 0, 3)}'

// ============================================================================
// Existing Resources (from Stage 1 — Foundation)
// ============================================================================

@description('Reference to the existing user-assigned managed identity from Stage 1')
resource managedIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' existing = {
  name: managedIdentityName
}

// ============================================================================
// Module: Container Registry
// ============================================================================

module containerRegistry 'modules/container-registry.bicep' = {
  name: 'acr-${containerRegistryName}-deployment'
  params: {
    name: containerRegistryName
    location: location
    tags: union(commonTags, {
      Purpose: 'container-registry'
    })
    principalId: managedIdentity.properties.principalId
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
  }
}

// ============================================================================
// Outputs — all values needed by downstream stages (Stage 5: Compute)
// ============================================================================

@description('Resource group name where ACR is deployed')
output resourceGroupName string = foundationResourceGroupName

@description('Container Registry resource ID')
output containerRegistryId string = containerRegistry.outputs.id

@description('Container Registry name')
output containerRegistryName string = containerRegistry.outputs.name

@description('Container Registry login server FQDN')
output containerRegistryLoginServer string = containerRegistry.outputs.loginServer

@description('User-assigned managed identity principal ID (for downstream RBAC)')
output managedIdentityPrincipalId string = managedIdentity.properties.principalId

@description('User-assigned managed identity client ID (for AZURE_CLIENT_ID env var)')
output managedIdentityClientId string = managedIdentity.properties.clientId

@description('User-assigned managed identity resource ID (for Container App identity assignment)')
output managedIdentityResourceId string = managedIdentity.id