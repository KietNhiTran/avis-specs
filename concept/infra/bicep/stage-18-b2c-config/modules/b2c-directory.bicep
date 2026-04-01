// ============================================================================
// Module: B2C Directory Resource
// ============================================================================
// Creates the Azure AD B2C directory resource. B2C tenants are global
// resources linked to a resource group in the subscription.
//
// The SKU name 'PremiumP1' and tier 'A0' are the required values for the
// ARM resource — actual billing is usage-based (free for first 50K MAU).
// ============================================================================

@description('B2C tenant name (without .onmicrosoft.com)')
param b2cTenantName string

@description('B2C tenant display name')
param b2cDisplayName string

@description('B2C tenant location')
param b2cLocation string

@description('B2C country code')
param b2cCountryCode string

@description('Resource tags')
param tags object

// ============================================================================
// B2C Directory
// ============================================================================

resource b2cTenant 'Microsoft.AzureActiveDirectory/b2cDirectories@2021-04-01' = {
  name: '${b2cTenantName}.onmicrosoft.com'
  location: b2cLocation
  tags: tags
  sku: {
    name: 'PremiumP1'
    tier: 'A0'
  }
  properties: {
    createTenantProperties: {
      displayName: b2cDisplayName
      countryCode: b2cCountryCode
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('B2C tenant resource ID')
output b2cTenantResourceId string = b2cTenant.id