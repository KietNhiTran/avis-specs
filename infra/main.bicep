// ──────────────────────────────────────────────────────────────────────────────
// AVIS Platform Infrastructure — Top-Level Orchestration
// Purpose: Composes all infrastructure modules for the AVIS platform
//          with Managed Identity definitions and output variables
// Tasks:   T011 (Phase 2), T052 (Phase 7 — US5)
//
// Usage:
//   az deployment group create \
//     --resource-group rg-avis-{env} \
//     --template-file infra/main.bicep \
//     --parameters infra/parameters/{env}.bicepparam
// ──────────────────────────────────────────────────────────────────────────────

targetScope = 'resourceGroup'

// ── Parameters ───────────────────────────────────────────────────────────────

@description('Azure region for all resources.')
param location string

@description('Environment name (dev, staging, prod).')
@allowed([
  'dev'
  'staging'
  'prod'
])
param environmentName string

@description('Microsoft Fabric workspace ID (provisioned externally).')
param fabricWorkspaceId string

// ── Naming Convention ────────────────────────────────────────────────────────

var baseName = 'avis-${environmentName}'
var uniqueSuffix = uniqueString(resourceGroup().id)

var commonTags = {
  project: 'avis'
  environment: environmentName
  managedBy: 'bicep'
}

// ── Managed Identities ───────────────────────────────────────────────────────

@description('User-assigned Managed Identity for AVIS agents (shared across all agent containers).')
resource agentIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${baseName}-agent-identity'
  location: location
  tags: commonTags
}

@description('User-assigned Managed Identity for CI/CD pipeline.')
resource ciIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${baseName}-ci-identity'
  location: location
  tags: commonTags
}

// ── Module: Monitor (deployed first — other modules depend on Log Analytics) ─

module monitor 'modules/monitor.bicep' = {
  name: 'deploy-monitor'
  params: {
    name: baseName
    location: location
    tags: commonTags
  }
}

// ── Module: Key Vault ────────────────────────────────────────────────────────

module keyVault 'modules/key-vault.bicep' = {
  name: 'deploy-key-vault'
  params: {
    name: '${baseName}-kv-${uniqueSuffix}'
    location: location
    tags: commonTags
    secretsUserPrincipalId: agentIdentity.properties.principalId
  }
}

// ── Module: Network ──────────────────────────────────────────────────────────

module network 'modules/network.bicep' = {
  name: 'deploy-network'
  params: {
    name: baseName
    location: location
    tags: commonTags
    serviceBusId: serviceBus.outputs.id
    keyVaultId: keyVault.outputs.id
    appConfigId: appConfig.outputs.id
  }
}

// ── Module: ACR ──────────────────────────────────────────────────────────────

module acr 'modules/acr.bicep' = {
  name: 'deploy-acr'
  params: {
    name: 'avisacr${uniqueSuffix}'
    location: location
    tags: commonTags
    acrPullPrincipalIds: [
      agentIdentity.properties.principalId
    ]
    acrPushPrincipalIds: [
      ciIdentity.properties.principalId
    ]
  }
}

// ── Module: Service Bus ──────────────────────────────────────────────────────

module serviceBus 'modules/service-bus.bicep' = {
  name: 'deploy-service-bus'
  params: {
    name: '${baseName}-sb-${uniqueSuffix}'
    location: location
    tags: commonTags
  }
}

// ── Module: App Configuration ────────────────────────────────────────────────

module appConfig 'modules/app-configuration.bicep' = {
  name: 'deploy-app-configuration'
  params: {
    name: '${baseName}-appconfig-${uniqueSuffix}'
    location: location
    tags: commonTags
    readerPrincipalId: agentIdentity.properties.principalId
  }
}

// ── Module: Container Apps Environment ───────────────────────────────────────

module containerAppsEnv 'modules/container-apps-env.bicep' = {
  name: 'deploy-container-apps-env'
  params: {
    name: '${baseName}-cae'
    location: location
    tags: commonTags
    logAnalyticsWorkspaceId: monitor.outputs.logAnalyticsWorkspaceId
    logAnalyticsCustomerId: monitor.outputs.logAnalyticsCustomerId
    logAnalyticsSharedKey: monitor.outputs.logAnalyticsSharedKey
    subnetId: network.outputs.containerAppsSubnetId
  }
}

// ── Module: Fabric Workspace (Reference) ─────────────────────────────────────

module fabricWorkspace 'modules/fabric-workspace.bicep' = {
  name: 'deploy-fabric-workspace'
  params: {
    name: '${baseName}-fabric'
    location: location
    tags: commonTags
    fabricWorkspaceId: fabricWorkspaceId
  }
}

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('URL for the AVIS Agent Registry API (to be populated after registry deployment).')
output registryApiUrl string = 'https://registry.${containerAppsEnv.outputs.defaultDomain}'

@description('Fully qualified Service Bus namespace.')
output serviceBusNamespace string = serviceBus.outputs.namespaceUri

@description('App Configuration endpoint URL.')
output appConfigEndpoint string = appConfig.outputs.endpoint

@description('Container Apps Environment name.')
output containerAppsEnvironment string = containerAppsEnv.outputs.name

@description('ACR login server.')
output acrLoginServer string = acr.outputs.loginServer

@description('Key Vault URI.')
output keyVaultUri string = keyVault.outputs.vaultUri

@description('Application Insights connection string.')
output appInsightsConnectionString string = monitor.outputs.appInsightsConnectionString

@description('Agent Managed Identity client ID.')
output agentIdentityClientId string = agentIdentity.properties.clientId

@description('Agent Managed Identity principal ID.')
output agentIdentityPrincipalId string = agentIdentity.properties.principalId

// ── Per-Agent RBAC Role Assignments (T052 — Phase 7 — US5) ──────────────────

// Service Bus Data Sender — allows agents to publish to topics
var serviceBusDataSenderRoleId = '69a216fc-b8fb-44d8-bc22-1f3c2cd27a39'

resource agentServiceBusSender 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, agentIdentity.id, serviceBusDataSenderRoleId)
  scope: resourceGroup()
  properties: {
    principalId: agentIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', serviceBusDataSenderRoleId)
    principalType: 'ServicePrincipal'
    description: 'AVIS agents — Service Bus Data Sender for topic publishing'
  }
}

// Service Bus Data Receiver — allows agents to consume from topic subscriptions
var serviceBusDataReceiverRoleId = '4f6d3b9b-027b-4f4c-9142-0e5a2a2247e0'

resource agentServiceBusReceiver 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, agentIdentity.id, serviceBusDataReceiverRoleId)
  scope: resourceGroup()
  properties: {
    principalId: agentIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', serviceBusDataReceiverRoleId)
    principalType: 'ServicePrincipal'
    description: 'AVIS agents — Service Bus Data Receiver for topic subscription'
  }
}

// App Configuration Data Reader — allows agents to read configuration
var appConfigDataReaderRoleId = '516239f1-63e1-4d78-a4de-a74fb236a071'

resource agentAppConfigReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, agentIdentity.id, appConfigDataReaderRoleId)
  scope: resourceGroup()
  properties: {
    principalId: agentIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', appConfigDataReaderRoleId)
    principalType: 'ServicePrincipal'
    description: 'AVIS agents — App Configuration Data Reader'
  }
}

// Key Vault Secrets User — allows agents to read secrets (FR-021a)
var keyVaultSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6'

resource agentKeyVaultReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, agentIdentity.id, keyVaultSecretsUserRoleId)
  scope: resourceGroup()
  properties: {
    principalId: agentIdentity.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsUserRoleId)
    principalType: 'ServicePrincipal'
    description: 'AVIS agents — Key Vault Secrets User for secret access'
  }
}
