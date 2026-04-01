// ============================================================================
// Module: Identity Reference
// References the user-assigned managed identity created in Stage 1.
// ============================================================================

@description('Name of the user-assigned managed identity from Stage 1')
param managedIdentityName string

resource managedIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' existing = {
  name: managedIdentityName
}

@description('Principal ID of the managed identity')
output principalId string = managedIdentity.properties.principalId

@description('Client ID of the managed identity')
output clientId string = managedIdentity.properties.clientId

@description('Resource ID of the managed identity')
output identityId string = managedIdentity.id