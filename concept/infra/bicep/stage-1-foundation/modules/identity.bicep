// ============================================================================
// Module: User-Assigned Managed Identity
// Shared identity assigned to all Container Apps agents.
// Policy: MI-002 — user-assigned when identity is shared across resources.
// ============================================================================

@description('Azure region')
param location string

@description('Project identifier')
param project string

@description('Environment name')
param environment string

@description('Region short code')
param regionShort string

@description('Tags to apply')
param tags object

// ============================================================================
// Variables
// ============================================================================

var identityName = 'zd-id-${project}-${environment}-${regionShort}'

// ============================================================================
// Resource
// ============================================================================

resource managedIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' = {
  name: identityName
  location: location
  tags: tags
}

// ============================================================================
// Outputs
// ============================================================================

@description('Managed identity resource ID')
output identityId string = managedIdentity.id

@description('Managed identity name')
output identityName string = managedIdentity.name

@description('Managed identity principal ID (object ID — used in RBAC assignments)')
output principalId string = managedIdentity.properties.principalId

@description('Managed identity client ID (app ID — used in AZURE_CLIENT_ID for DefaultAzureCredential)')
output clientId string = managedIdentity.properties.clientId