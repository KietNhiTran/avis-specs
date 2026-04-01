// ============================================================================
// Module: B2C Key Vault Secrets
// ============================================================================
// Stores B2C configuration values in Key Vault. These are endpoint URLs and
// tenant identifiers — not secrets per se, but stored in Key Vault for a
// consistent access pattern (all config via Key Vault references).
//
// The client ID and client secret are added by deploy.sh after the Graph API
// creates the app registration in the B2C tenant.
// ============================================================================

@description('Key Vault name')
param keyVaultName string

@description('B2C tenant name')
param b2cTenantName string

@description('B2C tenant domain')
param b2cTenantDomain string

@description('APIM gateway URL')
param apimGatewayUrl string

@description('Resource tags')
param tags object

// ============================================================================
// Existing Key Vault
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}

// ============================================================================
// B2C Configuration Secrets
// ============================================================================

resource b2cTenantNameSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'b2c-tenant-name'
  tags: tags
  properties: {
    value: b2cTenantName
    contentType: 'text/plain'
  }
}

resource b2cTenantDomainSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'b2c-tenant-domain'
  tags: tags
  properties: {
    value: b2cTenantDomain
    contentType: 'text/plain'
  }
}

resource b2cLoginEndpointSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'b2c-login-endpoint'
  tags: tags
  properties: {
    value: 'https://${b2cTenantName}.b2clogin.com'
    contentType: 'text/plain'
  }
}

resource b2cOpenIdConfigSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'b2c-openid-config-url'
  tags: tags
  properties: {
    value: 'https://${b2cTenantName}.b2clogin.com/${b2cTenantDomain}/v2.0/.well-known/openid-configuration?p=B2C_1_susi'
    contentType: 'text/plain'
  }
}

resource b2cIssuerSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'b2c-issuer-url'
  tags: tags
  properties: {
    value: 'https://${b2cTenantName}.b2clogin.com/${b2cTenantDomain}/v2.0/'
    contentType: 'text/plain'
  }
}

resource b2cRedirectUriSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'b2c-redirect-uri'
  tags: tags
  properties: {
    value: '${apimGatewayUrl}/auth/callback'
    contentType: 'text/plain'
  }
}

// Placeholder for user flow policy name — used by APIM JWT validation
resource b2cUserFlowSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'b2c-user-flow-name'
  tags: tags
  properties: {
    value: 'B2C_1_susi'
    contentType: 'text/plain'
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Names of all B2C secrets stored in Key Vault')
output secretNames object = {
  tenantName: b2cTenantNameSecret.name
  tenantDomain: b2cTenantDomainSecret.name
  loginEndpoint: b2cLoginEndpointSecret.name
  openIdConfigUrl: b2cOpenIdConfigSecret.name
  issuerUrl: b2cIssuerSecret.name
  redirectUri: b2cRedirectUriSecret.name
  userFlowName: b2cUserFlowSecret.name
  clientId: 'b2c-client-id'
  clientSecret: 'b2c-client-secret'
}