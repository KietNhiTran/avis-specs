// ============================================================================
// Module: Container App EasyAuth — Entra ID Authentication
// ============================================================================
// Configures the built-in authentication (EasyAuth) on a Container App
// with Microsoft (Entra ID) as the identity provider.
//
// Unauthenticated requests are redirected to the Microsoft login page.
// The client secret must be pre-stored as a Container App secret.
// ============================================================================

@description('Container App name')
param containerAppName string

@description('Entra ID app registration client ID')
param entraClientId string

@description('Entra ID tenant ID')
param entraTenantId string

@description('Name of the Container App secret holding the client secret')
#disable-next-line secure-secrets-in-params // Not a secret value — it is the NAME of the secret, not the secret itself
param clientSecretSettingName string = 'microsoft-provider-authentication-secret'

// ============================================================================
// Reference existing Container App
// ============================================================================

resource containerApp 'Microsoft.App/containerApps@2024-03-01' existing = {
  name: containerAppName
}

// ============================================================================
// Auth Config — EasyAuth with Microsoft provider
// ============================================================================

resource authConfig 'Microsoft.App/containerApps/authConfigs@2024-03-01' = {
  parent: containerApp
  name: 'current'
  properties: {
    platform: {
      enabled: true
    }
    globalValidation: {
      unauthenticatedClientAction: 'RedirectToLoginPage'
      redirectToProvider: 'azureactivedirectory'
    }
    identityProviders: {
      azureActiveDirectory: {
        registration: {
          clientId: entraClientId
          clientSecretSettingName: clientSecretSettingName
          #disable-next-line no-hardcoded-env-urls // Entra ID login URL is fixed across Azure clouds for v2.0 endpoint
          openIdIssuer: 'https://login.microsoftonline.com/${entraTenantId}/v2.0'
        }
        validation: {
          defaultAuthorizationPolicy: {
            allowedApplications: []
          }
        }
      }
    }
    login: {
      preserveUrlFragmentsForLogins: false
    }
  }
}
