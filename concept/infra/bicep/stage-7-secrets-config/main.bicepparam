using './main.bicep'

// ============================================================================
// Stage 7: Secrets Configuration — Parameter Values
//
// Resource names below must match the outputs from prior deployment stages.
// If you have stage-N-outputs.json files, verify these values match.
// The deploy.sh script attempts to read from prior stage output files
// but falls back to these defaults.
// ============================================================================

// --- Stage 1: Foundation outputs ---
param resourceGroupName = 'zd-rg-avis-dev-ase'
param keyVaultName = 'zd-kv-avis-dev-ase'
param managedIdentityName = 'zd-id-avis-dev-ase'
param appInsightsName = 'pm-appi-avis-dev-ase'
param monitoringResourceGroupName = 'pm-rg-avis-dev-ase'

// --- Stage 2: Data Storage outputs ---
param cosmosDbAccountName = 'zd-cosmos-avis-dev-ase'
param cosmosDbDatabaseName = 'avis-db'
param searchServiceName = 'zd-srch-avis-dev-ase'

// --- Stage 3: AI Platform outputs ---
param speechServiceName = 'zd-spch-avis-dev-ase'

// --- Stage 5: API Gateway outputs ---
param apimName = 'zd-apim-gateway-dev-ase'

// --- Stage 6: Container Apps Environment outputs ---
param containerAppsEnvName = 'zd-cae-agents-dev-ase'

// --- Standard parameters ---
param location = 'australiaeast'
param environment = 'dev'
param project = 'avis-prototype'

// --- B2C / Entra placeholders ---
// These contain placeholder values. After Azure AD B2C tenant creation
// and Entra ID app registrations, update the secrets directly:
//   az keyvault secret set --vault-name zd-kv-avis-dev-ase --name <name> --value <value>
param b2cTenantName = 'PLACEHOLDER-update-after-b2c-setup'
param b2cClientId = 'PLACEHOLDER-update-after-b2c-app-registration'
param entraTenantId = 'PLACEHOLDER-update-with-entra-tenant-id'
param opsDashboardClientId = 'PLACEHOLDER-update-after-dashboard-app-registration'