// ──────────────────────────────────────────────────────────────────────────────
// Module:  Virtual Network and Private Endpoints
// Purpose: Network isolation and private connectivity for platform services
//          (FR-021b – VNet + Private Endpoints, public access disabled in prod)
// Task:    T011b (Phase 2)
// ──────────────────────────────────────────────────────────────────────────────

@description('Base name for networking resources.')
param name string

@description('Azure region for the resource.')
param location string

@description('Resource tags.')
param tags object = {}

@description('VNet address prefix.')
param vnetAddressPrefix string = '10.0.0.0/16'

@description('Container Apps infrastructure subnet prefix.')
param containerAppsSubnetPrefix string = '10.0.0.0/21'

@description('Private endpoints subnet prefix.')
param privateEndpointsSubnetPrefix string = '10.0.8.0/24'

@description('Resource ID of the Service Bus namespace for private endpoint.')
param serviceBusId string = ''

@description('Resource ID of the Key Vault for private endpoint.')
param keyVaultId string = ''

@description('Resource ID of the App Configuration store for private endpoint.')
param appConfigId string = ''

// ── Virtual Network ──────────────────────────────────────────────────────────

resource vnet 'Microsoft.Network/virtualNetworks@2023-11-01' = {
  name: '${name}-vnet'
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [
        vnetAddressPrefix
      ]
    }
    subnets: [
      {
        name: 'container-apps-subnet'
        properties: {
          addressPrefix: containerAppsSubnetPrefix
          delegations: [
            {
              name: 'Microsoft.App.environments'
              properties: {
                serviceName: 'Microsoft.App/environments'
              }
            }
          ]
        }
      }
      {
        name: 'private-endpoints-subnet'
        properties: {
          addressPrefix: privateEndpointsSubnetPrefix
          privateEndpointNetworkPolicies: 'Disabled'
        }
      }
    ]
  }
}

// ── Private DNS Zones ────────────────────────────────────────────────────────

var privateDnsZones = [
  'privatelink.servicebus.windows.net'
  'privatelink.vaultcore.azure.net'
  'privatelink.azconfig.io'
]

resource dnsZones 'Microsoft.Network/privateDnsZones@2020-06-01' = [
  for zone in privateDnsZones: {
    name: zone
    location: 'global'
    tags: tags
  }
]

resource dnsZoneLinks 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = [
  for (zone, i) in privateDnsZones: {
    name: '${name}-link'
    parent: dnsZones[i]
    location: 'global'
    properties: {
      virtualNetwork: {
        id: vnet.id
      }
      registrationEnabled: false
    }
  }
]

// ── Private Endpoints ────────────────────────────────────────────────────────

resource serviceBusEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = if (serviceBusId != '') {
  name: '${name}-pe-servicebus'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: vnet.properties.subnets[1].id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-plsc-servicebus'
        properties: {
          privateLinkServiceId: serviceBusId
          groupIds: [
            'namespace'
          ]
        }
      }
    ]
  }
}

resource serviceBusDnsGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = if (serviceBusId != '') {
  name: 'default'
  parent: serviceBusEndpoint
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'servicebus'
        properties: {
          privateDnsZoneId: dnsZones[0].id
        }
      }
    ]
  }
}

resource keyVaultEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = if (keyVaultId != '') {
  name: '${name}-pe-keyvault'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: vnet.properties.subnets[1].id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-plsc-keyvault'
        properties: {
          privateLinkServiceId: keyVaultId
          groupIds: [
            'vault'
          ]
        }
      }
    ]
  }
}

resource keyVaultDnsGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = if (keyVaultId != '') {
  name: 'default'
  parent: keyVaultEndpoint
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'keyvault'
        properties: {
          privateDnsZoneId: dnsZones[1].id
        }
      }
    ]
  }
}

resource appConfigEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = if (appConfigId != '') {
  name: '${name}-pe-appconfig'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: vnet.properties.subnets[1].id
    }
    privateLinkServiceConnections: [
      {
        name: '${name}-plsc-appconfig'
        properties: {
          privateLinkServiceId: appConfigId
          groupIds: [
            'configurationStores'
          ]
        }
      }
    ]
  }
}

resource appConfigDnsGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = if (appConfigId != '') {
  name: 'default'
  parent: appConfigEndpoint
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'appconfig'
        properties: {
          privateDnsZoneId: dnsZones[2].id
        }
      }
    ]
  }
}

// ── Outputs ──────────────────────────────────────────────────────────────────

@description('Resource ID of the virtual network.')
output vnetId string = vnet.id

@description('Resource ID of the Container Apps infrastructure subnet.')
output containerAppsSubnetId string = vnet.properties.subnets[0].id

@description('Resource ID of the private endpoints subnet.')
output privateEndpointsSubnetId string = vnet.properties.subnets[1].id
