// ============================================================================
// Module: Diagnostic Settings for Container Apps Environment
//
// Routes environment-level system logs, console logs, and metrics to the
// centralized Log Analytics workspace.
//
// Governance policy compliance:
//   [MON-003] MUST: Enable diagnostic settings on all PaaS resources
//   [MON-006] SHOULD: Enable Container Apps system logs and console logs
//
// API Version note:
//   Microsoft.Insights/diagnosticSettings does NOT follow the same versioning
//   as the target resource. It is a cross-provider extension resource under
//   Microsoft.Insights with its own release cadence.
//   Using @2021-05-01-preview — the latest available version for this type.
//   This is NOT a preview limitation — this API version is stable and widely
//   used across all Azure diagnostic settings configurations.
// ============================================================================

// =============================================================================
// Parameters
// =============================================================================

@description('Name of the Container Apps Environment to configure diagnostics for')
param containerAppsEnvironmentName string

@description('Name of the Log Analytics workspace')
param logAnalyticsWorkspaceName string

@description('Resource group containing the Log Analytics workspace')
param monitoringResourceGroupName string

// =============================================================================
// Reference to existing resources
// =============================================================================

resource containerAppsEnvironment 'Microsoft.App/managedEnvironments@2025-01-01' existing = {
  name: containerAppsEnvironmentName
}

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
  scope: resourceGroup(monitoringResourceGroupName)
}

// =============================================================================
// Diagnostic Settings
//
// Log categories for Container Apps Environment:
//
//   ContainerAppSystemLogs:
//     Environment-level system events including scaling decisions, environment
//     provisioning, revision management, and system errors. Essential for
//     debugging infrastructure-level issues with Container Apps.
//
//   ContainerAppConsoleLogs:
//     stdout/stderr output from all containers running in this environment.
//     Critical for debugging application issues — captures Python print(),
//     logging module output, and framework logs from all 7 Container Apps.
//
// Metrics:
//   AllMetrics:
//     CPU utilization, memory utilization, network bytes in/out, and request
//     counts aggregated at the environment level. Used by the Operations
//     Dashboard for system health visualization.
//
// Note: These environment-level diagnostic settings complement any
// per-Container-App diagnostic settings that may be configured in Stage 7
// when individual Container Apps are deployed.
// =============================================================================

resource diagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-cae-avis'
  scope: containerAppsEnvironment
  properties: {
    workspaceId: logAnalytics.id
    logs: [
      {
        category: 'ContainerAppSystemLogs'
        enabled: true
      }
      {
        category: 'ContainerAppConsoleLogs'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}