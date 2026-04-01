// ============================================================================
// Module: Container Apps Environment
//
// Creates the Azure Container Apps managed environment with:
//   - Consumption workload profile (scale-to-zero capability for all 7 apps)
//   - Log Analytics workspace integration for centralized log shipping
//   - No VNET integration (POC simplification — production backlog P1)
//   - Zone redundancy disabled (POC — production backlog P2)
//
// NOTE ON LOG ANALYTICS SHARED KEY:
//   The Container Apps Environment requires the Log Analytics workspace
//   shared key for its appLogsConfiguration. This is an Azure platform
//   requirement — the key is used internally by the environment's log shipping
//   agent, NOT by application code. This does NOT violate the managed identity
//   constraint for service-to-service authentication.
//
// API Version: Microsoft.App/managedEnvironments@2025-01-01
//   The @2025-06-01 version does NOT exist for this resource type.
//   Available GA versions: 2025-07-01, 2025-01-01, 2024-03-01, 2023-05-01, etc.
//   Using 2025-01-01 as the target version per QA review.
// ============================================================================

// =============================================================================
// Parameters
// =============================================================================

@description('Name of the Container Apps Environment')
param name string

@description('Azure region for the resource')
param location string

@description('Tags to apply to the resource')
param tags object = {}

@description('Name of the Log Analytics workspace for log shipping')
param logAnalyticsWorkspaceName string

@description('Resource group containing the Log Analytics workspace')
param monitoringResourceGroupName string

// =============================================================================
// Reference to existing Log Analytics workspace (created in Stage 1)
//
// API Version: Microsoft.OperationalInsights/workspaces@2023-09-01
//   Using latest confirmed GA version. The @2025-06-01 version is not
//   confirmed to exist for this provider.
// =============================================================================

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
  scope: resourceGroup(monitoringResourceGroupName)
}

// =============================================================================
// Container Apps Environment — Consumption plan
//
// Architecture decisions documented:
//
//   Consumption workload profile:
//     All 7 Container Apps + Data Generator job scale to zero when idle,
//     minimizing prototype cost. No dedicated compute needed for POC.
//
//   No VNET integration:
//     Reduces deployment complexity for solo developer with 4-week deadline.
//     Container Apps use external/internal ingress without VNET.
//     Production backlog item P1 (Security) — add VNET with /23 subnet,
//     private endpoints, and NSGs before production traffic.
//
//   Zone redundancy disabled:
//     Single-zone deployment is sufficient for prototype. No SLA requirement.
//     Production backlog item P2 (Reliability).
//
//   Peer traffic encryption disabled:
//     mTLS between containers is not required for POC where all inter-container
//     communication is within the same environment on the same platform.
//     Production should enable for defense-in-depth.
// =============================================================================

resource containerAppsEnvironment 'Microsoft.App/managedEnvironments@2025-01-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    // =========================================================================
    // Log Analytics integration
    //
    // The sharedKey is required by the Azure platform for the environment's
    // internal log shipping agent. This is NOT application-level key usage.
    // The listKeys() function is evaluated at deployment time by ARM, not
    // stored in the template output.
    // =========================================================================
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }

    // =========================================================================
    // Zone redundancy — disabled for POC cost optimization
    // Production: set to true for zone-redundant deployment
    // =========================================================================
    zoneRedundant: false

    // =========================================================================
    // Workload profiles — Consumption only for POC
    //
    // All 7 Container Apps and the Data Generator job run on the Consumption
    // profile, which supports scale-to-zero and pay-per-use billing.
    //
    // Production consideration: Add Dedicated profiles (D4, D8) for
    // latency-sensitive workloads like Voice Gateway that benefit from
    // warm instances and predictable performance.
    // =========================================================================
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]

    // =========================================================================
    // Peer traffic configuration — mTLS between containers
    //
    // At API version 2025-01-01, this property is peerTrafficConfiguration
    // (NOT peerAuthentication which was used in older preview API versions).
    //
    // Disabled for POC. Production should enable encryption for
    // defense-in-depth, especially when VNET integration is added.
    // =========================================================================
    peerTrafficConfiguration: {
      encryption: {
        enabled: false
      }
    }
  }
}

// =============================================================================
// Outputs
// =============================================================================

@description('Container Apps Environment resource ID')
output id string = containerAppsEnvironment.id

@description('Container Apps Environment name')
output name string = containerAppsEnvironment.name

@description('Container Apps Environment default domain — used to construct Container App FQDNs. Internal ingress apps: <app-name>.internal.<defaultDomain>. External ingress apps: <app-name>.<defaultDomain>.')
output defaultDomain string = containerAppsEnvironment.properties.defaultDomain

@description('Container Apps Environment static IP address. Empty string when VNET is not configured (POC). When VNET is added in production, this returns the environment static IP.')
output staticIp string = containerAppsEnvironment.properties.?staticIp ?? ''