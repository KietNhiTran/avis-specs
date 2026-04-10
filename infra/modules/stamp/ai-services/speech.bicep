// ============================================================================
// Module: Azure AI Speech
// Creates Azure AI Speech resource with:
//   - Standard S0 SKU
//   - System-assigned managed identity
//   - Vietnamese (vi-VN) STT, TTS, and Speaker Verification support
//   - Local auth enabled (required by Speaker Verification SDK)
//   - Diagnostic settings to Log Analytics
// ============================================================================

@description('Name of the Azure AI Speech account')
param accountName string

@description('Azure region for the Azure AI Speech account')
param location string

@description('Tags to apply to the resource')
param tags object

@description('Log Analytics workspace ID for diagnostic settings')
param logAnalyticsWorkspaceId string

@description('Azure AI Speech SKU name')
param sku string = 'S0'

// ---------------------------------------------------------------------------
// Azure AI Speech Account
// ---------------------------------------------------------------------------

resource speechAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: accountName
  location: location
  tags: tags
  kind: 'SpeechServices'
  sku: {
    name: sku
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    // Local auth ENABLED — required by Speaker Verification SDK
    // See ADR: docs/decisions/YYYY-MM-DD-speech-sdk-local-auth-requirement.md
    disableLocalAuth: false

    // Public network access enabled for prototype
    // TODO [P1 backlog]: Add private endpoints for production
    publicNetworkAccess: 'Enabled'

    // Custom subdomain for consistent endpoint naming
    customSubDomainName: accountName

    // Network ACLs — Allow for prototype
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
}

// ---------------------------------------------------------------------------
// Diagnostic Settings
// ---------------------------------------------------------------------------

resource diagnosticSettings 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'diag-${accountName}'
  scope: speechAccount
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        category: 'Audit'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
      {
        category: 'RequestResponse'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
        retentionPolicy: {
          enabled: false
          days: 0
        }
      }
    ]
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------

@description('Azure AI Speech account name')
output speechAccountName string = speechAccount.name

@description('Azure AI Speech account resource ID')
output speechAccountId string = speechAccount.id

@description('Azure AI Speech endpoint URL')
output endpoint string = 'https://${location}.api.cognitive.microsoft.com/'

@description('Azure AI Speech region')
output region string = location

@description('Azure AI Speech system-assigned managed identity principal ID')
output principalId string = speechAccount.identity.principalId
