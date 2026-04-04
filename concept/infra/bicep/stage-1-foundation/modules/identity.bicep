// ============================================================================
// Module: Managed Identities
// ============================================================================
// Creates user-assigned managed identities:
//   1. Deployment identity — used for RBAC during data seeding and config
//   2. ACR pull identity — shared across Container Apps for image pulls
//
// These identities are created in Stage 1 so that RBAC assignments in
// subsequent stages can reference them immediately.
// ============================================================================

@description('Azure region for identity resources')
param location string

@description('Name for the deployment managed identity')
param deploymentIdentityName string

@description('Name for the ACR pull managed identity')
param acrPullIdentityName string

@description('Tags to apply to all resources')
param tags object = {}

// ============================================================================
// Resources
// ============================================================================

@description('Deployment managed identity — used for data seeding, secret provisioning, and cross-stage RBAC')
resource deploymentIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' = {
  name: deploymentIdentityName
  location: location
  tags: tags
}

@description('ACR pull managed identity — shared across all Container Apps for image pulls without admin credentials')
resource acrPullIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' = {
  name: acrPullIdentityName
  location: location
  tags: tags
}

// ============================================================================
// Outputs
// ============================================================================

// Deployment Identity
@description('Deployment managed identity name')
output deploymentIdentityName string = deploymentIdentity.name

@description('Deployment managed identity resource ID')
output deploymentIdentityId string = deploymentIdentity.id

@description('Deployment managed identity principal ID')
output deploymentIdentityPrincipalId string = deploymentIdentity.properties.principalId

@description('Deployment managed identity client ID')
output deploymentIdentityClientId string = deploymentIdentity.properties.clientId

// ACR Pull Identity
@description('ACR pull managed identity name')
output acrPullIdentityName string = acrPullIdentity.name

@description('ACR pull managed identity resource ID')
output acrPullIdentityId string = acrPullIdentity.id

@description('ACR pull managed identity principal ID')
output acrPullIdentityPrincipalId string = acrPullIdentity.properties.principalId

@description('ACR pull managed identity client ID')
output acrPullIdentityClientId string = acrPullIdentity.properties.clientId