// ──────────────────────────────────────────────────────────────────────────────
// Module:  Azure Container Apps Environment
// Purpose: Managed compute environment for AVIS agent containers
//          (FR-003a – container-per-agent, SC-009 – 99.9% uptime)
// Tasks:   T006 (Phase 2), T053 (Phase 7 — US5)
// ──────────────────────────────────────────────────────────────────────────────

@description('Name of the Container Apps Environment resource.')
param name string

@description('Azure region for the resource.')
param location string

@description('Resource tags.')
param tags object = {}

@description('Resource ID of the Log Analytics workspace for diagnostics binding.')
param logAnalyticsWorkspaceId string

@description('Log Analytics workspace customer ID (workspace ID).')
param logAnalyticsCustomerId string

@description('Log Analytics workspace shared key.')
@secure()
param logAnalyticsSharedKey string

@description('Optional subnet resource ID for internal VNet integration.')
param subnetId string = ''

@description('Enable zone redundancy for high availability.')
param zoneRedundant bool = true

// ── Resource ─────────────────────────────────────────────────────────────────

resource containerAppsEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalyticsCustomerId
        sharedKey: logAnalyticsSharedKey
      }
    }
    vnetConfiguration: subnetId != '' ? {
      infrastructureSubnetId: subnetId
      internal: true
    } : null
    zoneRedundant: zoneRedundant
    // T053: mTLS for internal Container Apps communication (FR-019)
    peerTrafficConfiguration: {
      encryption: {
        enabled: true
      }
    }
  }
}

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('Resource ID of the Container Apps Environment.')
output id string = containerAppsEnv.id

@description('Name of the Container Apps Environment.')
output name string = containerAppsEnv.name

@description('Default domain of the Container Apps Environment.')
output defaultDomain string = containerAppsEnv.properties.defaultDomain

@description('Static IP of the Container Apps Environment.')
output staticIp string = containerAppsEnv.properties.staticIp
