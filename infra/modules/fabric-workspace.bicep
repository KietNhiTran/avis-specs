// ──────────────────────────────────────────────────────────────────────────────
// Module:  Microsoft Fabric Workspace (Placeholder)
// Purpose: Shared dataset storage in OneLake (Delta Lake format)
//          (FR-022 – shared data layer, FR-023 – versioned datasets)
// Task:    T009 (Phase 2)
//
// NOTE: Microsoft Fabric is a SaaS service. Workspaces and Lakehouses are
//       provisioned via the Fabric portal or REST API, not via ARM/Bicep.
//       This module serves as a configuration reference and outputs the
//       workspace details for other modules to consume.
//
// Manual provisioning steps:
//   1. Create a Fabric workspace named 'avis-{environmentName}'
//   2. Create a Lakehouse named 'avis-lakehouse' in the workspace
//   3. Create the following folder structure in OneLake Files:
//      - Files/claim-check/  (for message claim-check payloads)
//   4. Grant the ACA Managed Identity 'Contributor' role on the workspace
//   5. Record the workspace ID and update the parameter file
// ──────────────────────────────────────────────────────────────────────────────

@description('Display name for the Fabric workspace reference.')
param name string

@description('Azure region (informational — Fabric capacity region is set separately).')
param location string

@description('Resource tags (informational).')
param tags object = {}

@description('Fabric workspace ID (GUID) obtained after manual provisioning.')
param fabricWorkspaceId string

@description('Name of the Lakehouse within the Fabric workspace.')
param lakehouseName string = 'avis-lakehouse'

// ── Outputs ──────────────────────────────────────────────────────────────────
// These outputs allow other modules to reference Fabric resources

@description('Fabric workspace ID.')
output workspaceId string = fabricWorkspaceId

@description('Lakehouse name.')
output lakehouseName string = lakehouseName

@description('OneLake DFS endpoint for file operations.')
output oneLakeDfsEndpoint string = 'https://onelake.dfs.fabric.microsoft.com'

@description('Claim-check base path in OneLake.')
output claimCheckBasePath string = 'Files/claim-check'
