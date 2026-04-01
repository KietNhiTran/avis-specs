// ============================================================================
// Stage 18: Azure AD B2C Configuration
// ============================================================================
// Deploys Azure AD B2C tenant directory resource and stores configuration
// values in Key Vault for downstream consumption by APIM and Container Apps.
//
// IMPORTANT: B2C tenant creation via ARM/Bicep can be unreliable and slow.
// The deploy.sh includes fallback to manual creation with detailed instructions.
// B2C app registrations require Microsoft Graph API — handled in deploy.sh.
// ============================================================================

targetScope = 'subscription'

// ============================================================================
// Parameters
// ============================================================================

@description('B2C tenant name (without .onmicrosoft.com suffix)')
param b2cTenantName string

@description('B2C tenant display name')
param b2cDisplayName string = 'AVIS Asia Buyer Authentication'

@description('Location for the B2C tenant')
@allowed([
  'United States'
  'Europe'
  'Asia Pacific'
  'Australia'
])
param b2cLocation string = 'Asia Pacific'

@description('Country code for the B2C tenant')
@minLength(2)
@maxLength(2)
param b2cCountryCode string = 'SG'

@description('Resource group name for application resources (from Stage 1)')
param appResourceGroupName string

@description('Key Vault name (from Stage 1)')
param keyVaultName string

@description('APIM gateway URL for redirect URIs')
param apimGatewayUrl string

@description('Environment tag value')
param environment string = 'dev'

@description('Project tag value')
param project string = 'avis-prototype'

// ============================================================================
// Variables
// ============================================================================

var tags = {
  Environment: environment
  Purpose: 'buyer-authentication'
  Project: project
  Stage: 'configuration'
  ManagedBy: 'bicep'
}

var b2cTenantDomain = '${b2cTenantName}.onmicrosoft.com'

// ============================================================================
// Existing Resources
// ============================================================================

resource appResourceGroup 'Microsoft.Resources/resourceGroups@2024-03-01' existing = {
  name: appResourceGroupName
}

// ============================================================================
// B2C Directory Resource
// ============================================================================

module b2cDirectory 'modules/b2c-directory.bicep' = {
  name: 'deploy-b2c-directory'
  scope: appResourceGroup
  params: {
    b2cTenantName: b2cTenantName
    b2cDisplayName: b2cDisplayName
    b2cLocation: b2cLocation
    b2cCountryCode: b2cCountryCode
    tags: tags
  }
}

// ============================================================================
// Key Vault Secrets for B2C Configuration
// ============================================================================

module b2cSecrets 'modules/b2c-keyvault-secrets.bicep' = {
  name: 'deploy-b2c-kv-secrets'
  scope: appResourceGroup
  params: {
    keyVaultName: keyVaultName
    b2cTenantName: b2cTenantName
    b2cTenantDomain: b2cTenantDomain
    apimGatewayUrl: apimGatewayUrl
    tags: tags
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('B2C tenant resource ID')
output b2cTenantResourceId string = b2cDirectory.outputs.b2cTenantResourceId

@description('B2C tenant name')
output b2cTenantName string = b2cTenantName

@description('B2C tenant domain')
output b2cTenantDomain string = b2cTenantDomain

@description('B2C OpenID Connect metadata endpoint')
output b2cOpenIdConfigUrl string = 'https://${b2cTenantName}.b2clogin.com/${b2cTenantDomain}/v2.0/.well-known/openid-configuration?p=B2C_1_susi'

@description('B2C issuer URL')
output b2cIssuerUrl string = 'https://${b2cTenantName}.b2clogin.com/${b2cTenantDomain}/v2.0/'

@description('B2C login endpoint')
output b2cLoginEndpoint string = 'https://${b2cTenantName}.b2clogin.com'

@description('Key Vault secret names for B2C configuration')
output b2cKeyVaultSecretNames object = b2cSecrets.outputs.secretNames