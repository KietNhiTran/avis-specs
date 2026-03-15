// ──────────────────────────────────────────────────────────────────────────────
// Module:  Azure Container Registry
// Purpose: Private container image storage for AVIS agent images
//          (FR-003a – container-per-agent isolation)
// Task:    T005 (Phase 2)
// ──────────────────────────────────────────────────────────────────────────────

@description('Name of the Azure Container Registry resource.')
param name string

@description('Azure region for the resource.')
param location string

@description('Resource tags.')
param tags object = {}

@description('Principal IDs to assign the AcrPull role (ACA runtime identities).')
param acrPullPrincipalIds array = []

@description('Principal IDs to assign the AcrPush role (CI/CD identity).')
param acrPushPrincipalIds array = []

// ── Resource ─────────────────────────────────────────────────────────────────

resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: 'Standard'
  }
  properties: {
    adminUserEnabled: false
    publicNetworkAccess: 'Enabled' // Restricted via VNet in production
  }
}

// ── RBAC: AcrPull ────────────────────────────────────────────────────────────
// Role definition ID for AcrPull: 7f951dda-4ed3-4680-a7ca-43fe172d538d

resource acrPullAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for (principalId, i) in acrPullPrincipalIds: {
    name: guid(acr.id, principalId, '7f951dda-4ed3-4680-a7ca-43fe172d538d')
    scope: acr
    properties: {
      roleDefinitionId: subscriptionResourceId(
        'Microsoft.Authorization/roleDefinitions',
        '7f951dda-4ed3-4680-a7ca-43fe172d538d'
      )
      principalId: principalId
      principalType: 'ServicePrincipal'
    }
  }
]

// ── RBAC: AcrPush ────────────────────────────────────────────────────────────
// Role definition ID for AcrPush: 8311e382-0749-4cb8-b61a-304f252e45ec

resource acrPushAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for (principalId, i) in acrPushPrincipalIds: {
    name: guid(acr.id, principalId, '8311e382-0749-4cb8-b61a-304f252e45ec')
    scope: acr
    properties: {
      roleDefinitionId: subscriptionResourceId(
        'Microsoft.Authorization/roleDefinitions',
        '8311e382-0749-4cb8-b61a-304f252e45ec'
      )
      principalId: principalId
      principalType: 'ServicePrincipal'
    }
  }
]

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('Resource ID of the container registry.')
output id string = acr.id

@description('Login server URL for the container registry.')
output loginServer string = acr.properties.loginServer

@description('Name of the container registry.')
output name string = acr.name
