// ============================================================================
// Stage 7: Secrets Configuration
// ============================================================================
// Populates Azure Key Vault with service endpoints, API keys, and
// configuration values required by Container Apps in subsequent stages.
//
// This stage creates NO new infrastructure resources — it only writes
// secrets into the Key Vault created in Stage 1. The managed identity
// (zd-id-avis-dev-ase) and its RBAC role assignments (Key Vault Secrets
// User) were created in Stage 1. The deploying principal must have
// Key Vault Secrets Officer role on the Key Vault.
//
// Dependencies:
//   Stage 1: Resource Group, Key Vault, Managed Identity, App Insights
//   Stage 2: Cosmos DB, AI Search
//   Stage 3: AI Speech
//   Stage 5: API Management
//   Stage 6: Container Apps Environment
//
// Secrets created (15 total):
//   1.  appinsights-connection-string   — App Insights connection string
//   2.  speech-api-key                  — AI Speech key (Speaker Verification)
//   3.  speech-service-endpoint         — AI Speech endpoint URL
//   4.  speech-service-region           — AI Speech region
//   5.  search-admin-key               — AI Search admin key (data seeding)
//   6.  search-service-endpoint         — AI Search endpoint URL
//   7.  cosmos-db-endpoint              — Cosmos DB document endpoint
//   8.  cosmos-db-database-name         — Cosmos DB database name
//   9.  apim-gateway-url               — APIM gateway URL
//   10. container-apps-env-domain       — CAE default domain
//   11. managed-identity-client-id      — User-assigned MI client ID
//   12. b2c-tenant-name                — Azure AD B2C tenant (PLACEHOLDER)
//   13. b2c-client-id                  — B2C app client ID (PLACEHOLDER)
//   14. entra-tenant-id                — Entra tenant ID (PLACEHOLDER)
//   15. ops-dashboard-client-id         — Dashboard app client ID (PLACEHOLDER)
// ============================================================================

// ============================================================================
// Parameters — Prior Stage Resource Names
// These MUST be populated from prior stage deployment outputs.
// NEVER hardcode resource names from other stages.
// ============================================================================

@description('Name of the application resource group from Stage 1')
param resourceGroupName string

@description('Name of the Key Vault from Stage 1')
param keyVaultName string

@description('Name of the user-assigned managed identity from Stage 1')
param managedIdentityName string

@description('Name of the Application Insights resource from Stage 1')
param appInsightsName string

@description('Name of the monitoring resource group from Stage 1')
param monitoringResourceGroupName string

@description('Name of the Cosmos DB account from Stage 2')
param cosmosDbAccountName string

@description('Cosmos DB database name')
param cosmosDbDatabaseName string = 'avis-db'

@description('Name of the AI Search service from Stage 2. Local auth must be enabled (disableLocalAuth: false) for listAdminKeys() to succeed.')
param searchServiceName string

@description('Name of the AI Speech service from Stage 3')
param speechServiceName string

@description('Name of the API Management instance from Stage 5')
param apimName string

@description('Name of the Container Apps Environment from Stage 6')
param containerAppsEnvName string

// ============================================================================
// Parameters — External Configuration (Placeholder Values)
// These contain placeholder values that must be updated manually after
// Azure AD B2C tenant creation and Entra ID app registrations.
// ============================================================================

@description('Azure AD B2C tenant name — PLACEHOLDER, update after B2C setup')
param b2cTenantName string = 'PLACEHOLDER-update-after-b2c-setup'

@description('Azure AD B2C buyer portal client ID — PLACEHOLDER, update after app registration')
param b2cClientId string = 'PLACEHOLDER-update-after-b2c-app-registration'

@description('Microsoft Entra tenant ID — PLACEHOLDER, update with real tenant ID')
param entraTenantId string = 'PLACEHOLDER-update-with-entra-tenant-id'

@description('Ops Dashboard Entra app registration client ID — PLACEHOLDER, update after app registration')
param opsDashboardClientId string = 'PLACEHOLDER-update-after-dashboard-app-registration'

// ============================================================================
// Parameters — Standard
// ============================================================================

@description('Azure region for resources')
param location string = resourceGroup().location

@description('Environment name')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Project name for tagging')
param project string = 'avis-prototype'

// ============================================================================
// Variables
// ============================================================================

var commonTags = {
  Environment: environment
  Purpose: 'secrets-configuration'
  Project: project
  Stage: 'secrets-config'
  ManagedBy: 'bicep'
}

// ============================================================================
// Existing Resources — Referenced from Prior Stages
// ============================================================================

@description('Key Vault from Stage 1')
resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

@description('User-assigned managed identity from Stage 1')
resource managedIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2025-06-01' existing = {
  name: managedIdentityName
}

@description('Application Insights from Stage 1 (in monitoring resource group)')
resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
  scope: resourceGroup(monitoringResourceGroupName)
}

@description('Cosmos DB account from Stage 2')
resource cosmosDbAccount 'Microsoft.DocumentDB/databaseAccounts@2025-06-01' existing = {
  name: cosmosDbAccountName
}

@description('AI Search service from Stage 2 — disableLocalAuth must be false')
resource searchService 'Microsoft.Search/searchServices@2025-06-01' existing = {
  name: searchServiceName
}

@description('AI Speech service from Stage 3')
resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: speechServiceName
}

@description('API Management from Stage 5')
resource apimGateway 'Microsoft.ApiManagement/service@2025-06-01' existing = {
  name: apimName
}

@description('Container Apps Environment from Stage 6')
resource containerAppsEnv 'Microsoft.App/managedEnvironments@2025-06-01' existing = {
  name: containerAppsEnvName
}

// ============================================================================
// Secret 1: Application Insights Connection String
// Used by all Container Apps for OpenTelemetry export via Key Vault reference.
// ============================================================================
resource secretAppInsightsConnStr 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'appinsights-connection-string'
  tags: commonTags
  properties: {
    value: appInsights.properties.ConnectionString
    contentType: 'application/x-connection-string'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 2: AI Speech API Key
// Required for Speaker Verification SDK — managed identity is not fully
// supported for this API. The key is accessed by Voice Gateway container
// via Key Vault reference, never exposed in plaintext env vars.
// ============================================================================
resource secretSpeechApiKey 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'speech-api-key'
  tags: commonTags
  properties: {
    value: speechService.listKeys().key1
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 3: AI Speech Service Endpoint
// Custom subdomain endpoint for Speech SDK configuration.
// ============================================================================
resource secretSpeechEndpoint 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'speech-service-endpoint'
  tags: commonTags
  properties: {
    value: speechService.properties.endpoint
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 4: AI Speech Service Region
// Required by Speech SDK for regional endpoint construction.
// ============================================================================
resource secretSpeechRegion 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'speech-service-region'
  tags: commonTags
  properties: {
    value: location
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 5: AI Search Admin Key
// Required for index creation and document upload during data seeding only.
// Stage 2 deploys AI Search with disableLocalAuth: false and
// aadOrApiKey auth mode — admin keys are available.
// Runtime queries use managed identity (Search Index Data Reader role).
// ============================================================================
resource secretSearchAdminKey 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'search-admin-key'
  tags: commonTags
  properties: {
    value: searchService.listAdminKeys().primaryAdminKey
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 6: AI Search Service Endpoint
// ============================================================================
resource secretSearchEndpoint 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'search-service-endpoint'
  tags: commonTags
  properties: {
    value: 'https://${searchService.name}.search.windows.net'
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 7: Cosmos DB Endpoint
// Endpoint URL only — no keys. Cosmos DB has disableLocalAuth: true.
// All data-plane access uses managed identity with Cosmos DB Built-in
// Data Contributor role assigned in Stage 2.
// ============================================================================
resource secretCosmosEndpoint 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'cosmos-db-endpoint'
  tags: commonTags
  properties: {
    value: cosmosDbAccount.properties.documentEndpoint
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 8: Cosmos DB Database Name
// ============================================================================
resource secretCosmosDbName 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'cosmos-db-database-name'
  tags: commonTags
  properties: {
    value: cosmosDbDatabaseName
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 9: APIM Gateway URL
// Used by Container Apps to route AI/LLM traffic through APIM.
// ============================================================================
resource secretApimGatewayUrl 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'apim-gateway-url'
  tags: commonTags
  properties: {
    value: apimGateway.properties.gatewayUrl
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 10: Container Apps Environment Default Domain
// Used for constructing internal service-to-service URLs.
// ============================================================================
resource secretCaeDomain 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'container-apps-env-domain'
  tags: commonTags
  properties: {
    value: containerAppsEnv.properties.defaultDomain
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 11: User-Assigned Managed Identity Client ID
// Set as AZURE_CLIENT_ID on all Container Apps so DefaultAzureCredential
// selects the correct user-assigned managed identity.
// ============================================================================
resource secretManagedIdentityClientId 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'managed-identity-client-id'
  tags: commonTags
  properties: {
    value: managedIdentity.properties.clientId
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 12: Azure AD B2C Tenant Name (PLACEHOLDER)
// Update after B2C tenant is created via Azure Portal.
// ============================================================================
resource secretB2cTenantName 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'b2c-tenant-name'
  tags: commonTags
  properties: {
    value: b2cTenantName
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 13: Azure AD B2C Client ID (PLACEHOLDER)
// Update after B2C buyer portal app registration is created.
// ============================================================================
resource secretB2cClientId 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'b2c-client-id'
  tags: commonTags
  properties: {
    value: b2cClientId
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 14: Microsoft Entra Tenant ID (PLACEHOLDER)
// Update with the real Entra tenant ID for Ops Dashboard authentication.
// ============================================================================
resource secretEntraTenantId 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'entra-tenant-id'
  tags: commonTags
  properties: {
    value: entraTenantId
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Secret 15: Ops Dashboard Client ID (PLACEHOLDER)
// Update after Entra app registration for the operations dashboard is created.
// ============================================================================
resource secretOpsDashboardClientId 'Microsoft.KeyVault/vaults/secrets@2025-06-01' = {
  parent: keyVault
  name: 'ops-dashboard-client-id'
  tags: commonTags
  properties: {
    value: opsDashboardClientId
    contentType: 'text/plain'
    attributes: {
      enabled: true
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Key Vault name')
output keyVaultName string = keyVault.name

@description('Key Vault URI')
output keyVaultUri string = keyVault.properties.vaultUri

@description('Resource group name')
output resourceGroupName string = resourceGroupName

@description('Total number of secrets created in this stage')
output secretCount int = 15

@description('List of all secret names created in this stage')
output secretNames array = [
  secretAppInsightsConnStr.name
  secretSpeechApiKey.name
  secretSpeechEndpoint.name
  secretSpeechRegion.name
  secretSearchAdminKey.name
  secretSearchEndpoint.name
  secretCosmosEndpoint.name
  secretCosmosDbName.name
  secretApimGatewayUrl.name
  secretCaeDomain.name
  secretManagedIdentityClientId.name
  secretB2cTenantName.name
  secretB2cClientId.name
  secretEntraTenantId.name
  secretOpsDashboardClientId.name
]

@description('Secrets containing placeholder values that must be updated manually after B2C/Entra setup')
output placeholderSecrets array = [
  secretB2cTenantName.name
  secretB2cClientId.name
  secretEntraTenantId.name
  secretOpsDashboardClientId.name
]

@description('Managed identity client ID (also stored as secret, output here for convenience)')
output managedIdentityClientId string = managedIdentity.properties.clientId