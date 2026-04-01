// ============================================================================
// Module: RBAC Assignments for Stage 3
//
// Grants:
//   1. AI Hub system MI → Storage Blob Data Contributor on AI Hub Storage
//      (CRITICAL: storage has allowSharedKeyAccess=false per BCP-008)
//   2. AI Hub system MI → Key Vault Secrets User on Key Vault
//      (Hub reads connection secrets for linked services)
//   3. Agent user MI → Cognitive Services User on Speech Service
//      (Container Apps access STT/TTS via managed identity)
//   4. Agent user MI → Cognitive Services OpenAI User on AI Hub
//      (Container Apps invoke model router for LLM reasoning)
//   5. Agent user MI → Storage Blob Data Contributor on AI Hub Storage
//      (Agents may read model artifacts from hub storage)
//
// Note: Microsoft.Authorization/roleAssignments uses API version 2022-04-01
// as this is the latest stable version for this resource type.
// ============================================================================

@description('Principal ID of the user-assigned managed identity (agent)')
param agentIdentityPrincipalId string

@description('Principal ID of the AI Hub system-assigned identity')
param aiHubPrincipalId string

@description('Name of the AI Hub storage account')
param aiHubStorageAccountName string

@description('Name of the AI Hub')
param aiHubName string

@description('Name of the Speech service')
param speechServiceName string

@description('Name of the Key Vault')
param keyVaultName string

// Built-in role definition IDs
var storageBlobDataContributor = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
var keyVaultSecretsUser = '4633458b-17de-408a-b874-0445c86b69e6'
var cognitiveServicesUser = 'a97b65f3-24c7-4388-baec-2e87135dc908'
var cognitiveServicesOpenAIUser = '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'

// Existing resources
resource aiHubStorage 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: aiHubStorageAccountName
}

resource aiHub 'Microsoft.MachineLearningServices/workspaces@2025-06-01' existing = {
  name: aiHubName
}

resource speechService 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: speechServiceName
}

resource keyVault 'Microsoft.KeyVault/vaults@2025-06-01' existing = {
  name: keyVaultName
}

// =============================================================================
// AI Hub System MI Role Assignments
// =============================================================================

// 1. AI Hub MI → Storage Blob Data Contributor on AI Hub Storage
//    CRITICAL: Storage account has allowSharedKeyAccess=false.
//    Without this, the AI Hub cannot access its backing storage.
resource hubStorageBlob 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(aiHubStorage.id, aiHubPrincipalId, storageBlobDataContributor)
  scope: aiHubStorage
  properties: {
    principalId: aiHubPrincipalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageBlobDataContributor)
    principalType: 'ServicePrincipal'
  }
}

// 2. AI Hub MI → Key Vault Secrets User on Key Vault
//    Hub needs to read connection secrets for linked services.
resource hubKvSecrets 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, aiHubPrincipalId, keyVaultSecretsUser)
  scope: keyVault
  properties: {
    principalId: aiHubPrincipalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsUser)
    principalType: 'ServicePrincipal'
  }
}

// =============================================================================
// Agent (User-Assigned MI) Role Assignments
// =============================================================================

// 3. Agent MI → Cognitive Services User on Speech Service
//    Container Apps access STT/TTS via managed identity where supported.
resource agentSpeech 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(speechService.id, agentIdentityPrincipalId, cognitiveServicesUser)
  scope: speechService
  properties: {
    principalId: agentIdentityPrincipalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', cognitiveServicesUser)
    principalType: 'ServicePrincipal'
  }
}

// 4. Agent MI → Cognitive Services OpenAI User on AI Hub
//    Container Apps invoke model router via APIM for LLM reasoning.
resource agentAiHub 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(aiHub.id, agentIdentityPrincipalId, cognitiveServicesOpenAIUser)
  scope: aiHub
  properties: {
    principalId: agentIdentityPrincipalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', cognitiveServicesOpenAIUser)
    principalType: 'ServicePrincipal'
  }
}

// 5. Agent MI → Storage Blob Data Contributor on AI Hub Storage
//    Agents may need to read model artifacts from hub storage.
resource agentStorageBlob 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(aiHubStorage.id, agentIdentityPrincipalId, storageBlobDataContributor)
  scope: aiHubStorage
  properties: {
    principalId: agentIdentityPrincipalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageBlobDataContributor)
    principalType: 'ServicePrincipal'
  }
}