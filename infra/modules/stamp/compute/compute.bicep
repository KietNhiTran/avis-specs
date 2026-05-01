// ============================================================================
// Compute Layer — Container Apps, ACR, APIM, RBAC
// ============================================================================
// AVIS Asia Prototype — Compute Layer Infrastructure
//
// Deploys:
//   - Azure Container Registry (Basic SKU)
//   - Container Apps Environment (Consumption plan)
//   - 4 Container Apps: Orchestrator, Climate, Market, Dashboard
//   - Azure API Management (Developer SKU)
//   - RBAC role assignments for least-privilege access
//
// Architecture Update (2026-04-10):
//   - Voice Gateway removed (replaced by Voice Live API)
//   - AI Foundry V2 RBAC (Cognitive Services User) instead of OpenAI User
//   - 4 Container Apps instead of 5
//
// Prerequisites: Stage 1 (Foundation), Stage 2 (Data Layer), Stage 3 (AI Services)
// Target Scope: Resource Group
// ============================================================================

targetScope = 'resourceGroup'

// ============================================================================
// Parameters
// ============================================================================

@description('Primary Azure region for all resources')
param location string

@description('Deployment environment')
param environment string

@description('Project identifier')
param project string

@description('Resource tags')
param tags object

// --- Cross-stage references ---

@description('Application resource group name (where compute resources are deployed)')
param appResourceGroupName string

@description('Management platform resource group name (where monitoring resources live)')
param monitoringResourceGroupName string

@description('Log Analytics workspace name (from Stage 1)')
param logAnalyticsWorkspaceName string

@description('Log Analytics workspace customer ID (from Stage 1)')
param logAnalyticsCustomerId string

@description('Log Analytics workspace shared key (from Stage 1, secure)')
@secure()
param logAnalyticsSharedKey string

@description('Key Vault name (from Stage 1)')
param keyVaultName string

@description('Application Insights name (from Stage 1)')
param appInsightsName string

@description('Cosmos DB account name (from Stage 2)')
param cosmosAccountName string

@description('AI Search service name (from Stage 2)')
param searchServiceName string

@description('Azure AI Foundry V2 account name (from Stage 3)')
param foundryAccountName string

@description('Azure AI Foundry V2 project endpoint (from Stage 3)')
param foundryProjectEndpoint string

@description('Azure AI Foundry V2 account endpoint (from Stage 3) — used as AI Search vectorizer endpoint')
param foundryAccountEndpoint string

@description('Cosmos DB account endpoint (from Stage 2)')
param cosmosAccountEndpoint string

@description('AI Search service endpoint (from Stage 2)')
param searchServiceEndpoint string

@description('Application Insights connection string (from Stage 1)')
param appInsightsConnectionString string

// --- Stage 4 specific parameters ---

@description('Short region code for naming convention')
param regionShort string

@description('ACR name (must be globally unique, 5-50 alphanumeric)')
param acrName string

@description('User-assigned managed identity resource ID for ACR image pulls (from Stage 1)')
param acrPullIdentityId string

@description('User-assigned managed identity principal ID for ACR image pulls (from Stage 1)')
param acrPullIdentityPrincipalId string

@description('Container Apps Environment name')
param containerAppsEnvironmentName string

@description('Default container image for initial deployment (before CI/CD pushes real images)')
param defaultImageTag string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

// Per-app image overrides — default to placeholder for first deploy.
// On re-deploy, pass the current image to avoid reverting to placeholder.

@description('Orchestrator container image (override to prevent revert on infra re-deploy)')
param orchestratorImageTag string = defaultImageTag

@description('Climate Agent container image (override to prevent revert on infra re-deploy)')
param climateImageTag string = defaultImageTag

@description('Market Agent container image (override to prevent revert on infra re-deploy)')
param marketImageTag string = defaultImageTag

@description('Dashboard container image (override to prevent revert on infra re-deploy)')
param dashboardImageTag string = defaultImageTag

@description('APIM name (must be globally unique, 1-50 alphanumeric/hyphens)')
param apimName string

@description('APIM publisher organization name')
param apimPublisherName string = 'AVIS Prototype Team'

@description('APIM publisher email address')
param apimPublisherEmail string = 'avis-admin@example.com'

// --- Entra ID auth for Dashboard ---

@description('Entra ID tenant ID for dashboard authentication (empty = auth disabled)')
param entraTenantId string = ''

@description('Entra ID app registration client ID for dashboard (empty = auth disabled)')
param entraClientId string = ''

@description('Entra ID tenant ID for orchestrator authentication (empty = auth disabled)')
param orchestratorEntraTenantId string = ''

@description('Entra ID app registration client ID for orchestrator (empty = auth disabled)')
param orchestratorEntraClientId string = ''

// ============================================================================
// Variables — Resource Names
// ============================================================================

var orchestratorAppName = 'zd-ca-orchestrator-${environment}-${regionShort}'
var climateAppName = 'zd-ca-climate-${environment}-${regionShort}'
var marketAppName = 'zd-ca-market-${environment}-${regionShort}'
var dashboardAppName = 'zd-ca-dashboard-${environment}-${regionShort}'

// ============================================================================
// Existing Resources (from previous stages)
// ============================================================================

resource logAnalyticsWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logAnalyticsWorkspaceName
  scope: resourceGroup(monitoringResourceGroupName)
}

// ============================================================================
// Module: Azure Container Registry
// ============================================================================

module acr 'acr.bicep' = {
  name: 'acr-${uniqueString(deployment().name)}'
  params: {
    acrName: acrName
    location: location
    tags: tags
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// ============================================================================
// Module: Container Apps Environment
// ============================================================================

module containerAppsEnvironment 'container-apps-environment.bicep' = {
  name: 'cae-${uniqueString(deployment().name)}'
  params: {
    environmentName: containerAppsEnvironmentName
    location: location
    tags: tags
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
    logAnalyticsCustomerId: logAnalyticsCustomerId
    logAnalyticsSharedKey: logAnalyticsSharedKey
  }
}

// ============================================================================
// RBAC: AcrPull Role — User-Assigned MI → ACR
// Deployed BEFORE Container Apps so image pull auth is ready.
// ============================================================================

module rbacAcr 'rbac-acr.bicep' = {
  name: 'rbac-acr-${uniqueString(deployment().name)}'
  params: {
    acrName: acrName
    principalId: acrPullIdentityPrincipalId
  }
}

// ============================================================================
// Modules: Container Apps (4 instances)
// Uses the MCR placeholder image (port 80) with minReplicas=1 for
// deployment verification. Real app images (port 8000) are deployed via
// the deploy-apps.yml CI/CD workflow.
// ============================================================================

// --- 1. Orchestrator Container App (Internal Ingress) ---

module orchestratorApp 'container-app.bicep' = {
  name: 'ca-orchestrator-${uniqueString(deployment().name)}'
  dependsOn: [rbacAcr]
  params: {
    containerAppName: orchestratorAppName
    location: location
    tags: tags
    environmentId: containerAppsEnvironment.outputs.environmentId
    imageReference: orchestratorImageTag
    ingress: {
      external: true
      targetPort: 8000
      transport: 'http'
      allowInsecure: false
    }
    cpu: '0.5'
    memory: '1.0Gi'
    minReplicas: 1
    maxReplicas: 1
    acrPullIdentityId: acrPullIdentityId
    acrName: acrName
    secrets: (!empty(orchestratorEntraTenantId) && !empty(orchestratorEntraClientId)) ? [
      {
        name: 'microsoft-provider-authentication-secret'
        keyVaultUrl: 'https://${keyVaultName}${az.environment().suffixes.keyvaultDns}/secrets/orchestrator-entra-client-secret'
        identity: 'system'
      }
    ] : []
    environmentVariables: [
      { name: 'FOUNDRY_PROJECT_ENDPOINT', value: foundryProjectEndpoint }
      { name: 'FOUNDRY_MODEL', value: 'gpt-4.1' }
      { name: 'COSMOS_ENDPOINT', value: cosmosAccountEndpoint }
      { name: 'COSMOS_DATABASE', value: 'avis-db' }
      { name: 'AZURE_SEARCH_ENDPOINT', value: searchServiceEndpoint }
      { name: 'AZURE_SEARCH_INDEX_NAME', value: 'avis-rag-knowledge' }
      { name: 'AZURE_SEARCH_AZURE_OPENAI_RESOURCE_URL', value: foundryAccountEndpoint }
      { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
      { name: 'SERVICE_NAME', value: 'avis-orchestrator' }
      { name: 'SERVICE_VERSION', value: '0.1.0' }
      { name: 'CLIMATE_AGENT_URL', value: 'https://${climateAppName}.${containerAppsEnvironment.outputs.defaultDomain}/a2a' }
      { name: 'MARKET_AGENT_URL', value: 'https://${marketAppName}.${containerAppsEnvironment.outputs.defaultDomain}/a2a' }
    ]
    enableLivenessProbe: true
    enableReadinessProbe: true
  }
}

// --- 2. Climate Agent Container App (Internal Ingress) ---

module climateApp 'container-app.bicep' = {
  name: 'ca-climate-${uniqueString(deployment().name)}'
  dependsOn: [rbacAcr]
  params: {
    containerAppName: climateAppName
    location: location
    tags: tags
    environmentId: containerAppsEnvironment.outputs.environmentId
    imageReference: climateImageTag
    ingress: {
      external: false
      targetPort: 8000
      transport: 'http'
      allowInsecure: false
    }
    cpu: '0.5'
    memory: '1.0Gi'
    minReplicas: 1
    maxReplicas: 1
    acrPullIdentityId: acrPullIdentityId
    acrName: acrName
    environmentVariables: [
      { name: 'FOUNDRY_PROJECT_ENDPOINT', value: foundryProjectEndpoint }
      { name: 'FOUNDRY_MODEL', value: 'gpt-4.1' }
      { name: 'COSMOS_ENDPOINT', value: cosmosAccountEndpoint }
      { name: 'COSMOS_DATABASE', value: 'avis-db' }
      { name: 'AZURE_SEARCH_ENDPOINT', value: searchServiceEndpoint }
      { name: 'AZURE_SEARCH_INDEX_NAME', value: 'avis-rag-knowledge' }
      { name: 'AZURE_SEARCH_AZURE_OPENAI_RESOURCE_URL', value: foundryAccountEndpoint }
      { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
      { name: 'SERVICE_NAME', value: 'avis-climate-agent' }
      { name: 'SERVICE_VERSION', value: '0.1.0' }
    ]
    enableLivenessProbe: true
    enableReadinessProbe: true
  }
}

// --- 3. Market Agent Container App (Internal Ingress) ---

module marketApp 'container-app.bicep' = {
  name: 'ca-market-${uniqueString(deployment().name)}'
  dependsOn: [rbacAcr]
  params: {
    containerAppName: marketAppName
    location: location
    tags: tags
    environmentId: containerAppsEnvironment.outputs.environmentId
    imageReference: marketImageTag
    ingress: {
      external: false
      targetPort: 8000
      transport: 'http'
      allowInsecure: false
    }
    cpu: '0.5'
    memory: '1.0Gi'
    minReplicas: 1
    maxReplicas: 1
    acrPullIdentityId: acrPullIdentityId
    acrName: acrName
    environmentVariables: [
      { name: 'FOUNDRY_PROJECT_ENDPOINT', value: foundryProjectEndpoint }
      { name: 'FOUNDRY_MODEL', value: 'gpt-4.1' }
      { name: 'COSMOS_ENDPOINT', value: cosmosAccountEndpoint }
      { name: 'COSMOS_DATABASE', value: 'avis-db' }
      { name: 'AZURE_SEARCH_ENDPOINT', value: searchServiceEndpoint }
      { name: 'AZURE_SEARCH_INDEX_NAME', value: 'avis-rag-knowledge' }
      { name: 'AZURE_SEARCH_AZURE_OPENAI_RESOURCE_URL', value: foundryAccountEndpoint }
      { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
      { name: 'SERVICE_NAME', value: 'avis-market-agent' }
      { name: 'SERVICE_VERSION', value: '0.1.0' }
    ]
    enableLivenessProbe: true
    enableReadinessProbe: true
  }
}

// --- 4. Dashboard Container App (External HTTPS Ingress) ---

module dashboardApp 'container-app.bicep' = {
  name: 'ca-dashboard-${uniqueString(deployment().name)}'
  dependsOn: [rbacAcr]
  params: {
    containerAppName: dashboardAppName
    location: location
    tags: tags
    environmentId: containerAppsEnvironment.outputs.environmentId
    imageReference: dashboardImageTag
    ingress: {
      external: true
      targetPort: 8000
      transport: 'http'
      allowInsecure: false
    }
    cpu: '0.5'
    memory: '1.0Gi'
    minReplicas: 1
    maxReplicas: 1
    acrPullIdentityId: acrPullIdentityId
    acrName: acrName
    secrets: (!empty(entraTenantId) && !empty(entraClientId)) ? [
      {
        name: 'microsoft-provider-authentication-secret'
        keyVaultUrl: 'https://${keyVaultName}${az.environment().suffixes.keyvaultDns}/secrets/dashboard-entra-client-secret'
        identity: 'system'
      }
    ] : []
    environmentVariables: [
      { name: 'COSMOS_ENDPOINT', value: cosmosAccountEndpoint }
      { name: 'COSMOS_DATABASE', value: 'avis-db' }
      { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
      { name: 'LOG_ANALYTICS_WORKSPACE_ID', value: logAnalyticsCustomerId }
      { name: 'ENTRA_TENANT_ID', value: entraTenantId }
      { name: 'ENTRA_CLIENT_ID', value: entraClientId }
      { name: 'SERVICE_NAME', value: 'avis-dashboard' }
      { name: 'SERVICE_VERSION', value: '0.1.0' }
    ]
    enableLivenessProbe: true
    enableReadinessProbe: true
  }
}

// ============================================================================
// Module: Azure API Management
// ============================================================================

module apim 'apim.bicep' = {
  name: 'apim-${uniqueString(deployment().name)}'
  params: {
    apimName: apimName
    location: location
    tags: tags
    publisherName: apimPublisherName
    publisherEmail: apimPublisherEmail
    logAnalyticsWorkspaceId: logAnalyticsWorkspace.id
  }
}

// ============================================================================
// Dashboard: EasyAuth — Entra ID SSO (browser login redirect)
// Only deployed when Entra ID is configured (entraTenantId + entraClientId)
// ============================================================================

module dashboardAuth 'container-app-auth.bicep' = if (!empty(entraTenantId) && !empty(entraClientId)) {
  name: 'ca-dashboard-auth-${uniqueString(deployment().name)}'
  dependsOn: [dashboardApp]
  params: {
    containerAppName: dashboardAppName
    entraClientId: entraClientId
    entraTenantId: entraTenantId
  }
}

// ============================================================================
// APIM: Dashboard API with Entra ID JWT validation
// Only deployed when Entra ID is configured
// ============================================================================

module apimDashboard 'apim-dashboard.bicep' = if (!empty(entraTenantId) && !empty(entraClientId)) {
  name: 'apim-dashboard-${uniqueString(deployment().name)}'
  dependsOn: [apim]
  params: {
    apimName: apimName
    dashboardFqdn: dashboardApp.outputs.fqdn
    entraTenatId: entraTenantId
    entraClientId: entraClientId
  }
}

// ============================================================================
// Orchestrator: EasyAuth — Entra ID (service-to-service JWT, no browser redirect)
// Only deployed when orchestrator Entra ID is configured
// ============================================================================

module orchestratorAuth 'container-app-auth.bicep' = if (!empty(orchestratorEntraTenantId) && !empty(orchestratorEntraClientId)) {
  name: 'ca-orchestrator-auth-${uniqueString(deployment().name)}'
  dependsOn: [orchestratorApp]
  params: {
    containerAppName: orchestratorAppName
    entraClientId: orchestratorEntraClientId
    entraTenantId: orchestratorEntraTenantId
  }
}

// ============================================================================
// APIM: Orchestrator API with Entra ID JWT + MI Auth
// Only deployed when orchestrator Entra ID is configured
// ============================================================================

module apimOrchestrator 'apim-orchestrator.bicep' = if (!empty(orchestratorEntraTenantId) && !empty(orchestratorEntraClientId)) {
  name: 'apim-orchestrator-${uniqueString(deployment().name)}'
  dependsOn: [apim]
  params: {
    apimName: apimName
    orchestratorFqdn: orchestratorApp.outputs.fqdn
    entraTenantId: orchestratorEntraTenantId
    entraClientId: orchestratorEntraClientId
  }
}

// ============================================================================
// RBAC: Cosmos DB — Container Apps → Cosmos DB
// ============================================================================

module rbacCosmosDb 'rbac-cosmosdb.bicep' = {
  name: 'rbac-cosmosdb-${uniqueString(deployment().name)}'
  params: {
    cosmosAccountName: cosmosAccountName
    orchestratorPrincipalId: orchestratorApp.outputs.principalId
    climatePrincipalId: climateApp.outputs.principalId
    marketPrincipalId: marketApp.outputs.principalId
    dashboardPrincipalId: dashboardApp.outputs.principalId
  }
}

// ============================================================================
// RBAC: Key Vault Secrets User — All Container Apps → Key Vault
// ============================================================================

module rbacKeyVault 'rbac-keyvault.bicep' = {
  name: 'rbac-keyvault-${uniqueString(deployment().name)}'
  params: {
    keyVaultName: keyVaultName
    principalIds: [
      orchestratorApp.outputs.principalId
      climateApp.outputs.principalId
      marketApp.outputs.principalId
      dashboardApp.outputs.principalId
    ]
  }
}

// ============================================================================
// RBAC: Cognitive Services User — Orchestrator, Climate, Market, APIM → AI Foundry V2
// ============================================================================

module rbacFoundry 'rbac-foundry.bicep' = {
  name: 'rbac-foundry-${uniqueString(deployment().name)}'
  params: {
    foundryAccountName: foundryAccountName
    principalIds: [
      orchestratorApp.outputs.principalId
      climateApp.outputs.principalId
      marketApp.outputs.principalId
      apim.outputs.apimPrincipalId
    ]
  }
}

// ============================================================================
// RBAC: Search Index Data Reader — Climate, Market → Azure AI Search
// ============================================================================

module rbacSearch 'rbac-search.bicep' = {
  name: 'rbac-search-${uniqueString(deployment().name)}'
  params: {
    searchServiceName: searchServiceName
    principalIds: [
      orchestratorApp.outputs.principalId
      climateApp.outputs.principalId
      marketApp.outputs.principalId
    ]
  }
}

// ============================================================================
// RBAC: Monitoring Metrics Publisher — All Container Apps → Application Insights
// ============================================================================

module rbacAppInsights 'rbac-appinsights.bicep' = {
  name: 'rbac-appinsights-${uniqueString(deployment().name)}'
  scope: resourceGroup(monitoringResourceGroupName)
  params: {
    appInsightsName: appInsightsName
    principalIds: [
      orchestratorApp.outputs.principalId
      climateApp.outputs.principalId
      marketApp.outputs.principalId
      dashboardApp.outputs.principalId
    ]
    dashboardPrincipalId: dashboardApp.outputs.principalId
    logAnalyticsWorkspaceName: logAnalyticsWorkspaceName
  }
}

// ============================================================================
// Outputs
// ============================================================================

// --- ACR Outputs ---

@description('ACR resource ID')
output acrId string = acr.outputs.acrId

@description('ACR name')
output acrName string = acr.outputs.acrName

@description('ACR login server')
output acrLoginServer string = acr.outputs.acrLoginServer

// --- Container Apps Environment Outputs ---

@description('Container Apps Environment resource ID')
output environmentId string = containerAppsEnvironment.outputs.environmentId

@description('Container Apps Environment name')
output environmentName string = containerAppsEnvironment.outputs.environmentName

// --- Container Apps Outputs ---

@description('Orchestrator Container App resource ID')
output orchestratorAppId string = orchestratorApp.outputs.containerAppId

@description('Orchestrator Container App principal ID')
output orchestratorPrincipalId string = orchestratorApp.outputs.principalId

@description('Climate Agent Container App resource ID')
output climateAppId string = climateApp.outputs.containerAppId

@description('Climate Agent Container App principal ID')
output climatePrincipalId string = climateApp.outputs.principalId

@description('Market Agent Container App resource ID')
output marketAppId string = marketApp.outputs.containerAppId

@description('Market Agent Container App principal ID')
output marketPrincipalId string = marketApp.outputs.principalId

@description('Dashboard Container App resource ID')
output dashboardAppId string = dashboardApp.outputs.containerAppId

@description('Dashboard Container App principal ID')
output dashboardPrincipalId string = dashboardApp.outputs.principalId

@description('Orchestrator Container App FQDN (external ingress)')
output orchestratorFqdn string = orchestratorApp.outputs.fqdn

@description('Dashboard Container App FQDN (external ingress)')
output dashboardFqdn string = dashboardApp.outputs.fqdn

// --- APIM Outputs ---

@description('APIM resource ID')
output apimId string = apim.outputs.apimId

@description('APIM name')
output apimName string = apim.outputs.apimName

@description('APIM gateway URL')
output apimGatewayUrl string = apim.outputs.apimGatewayUrl

@description('APIM principal ID')
output apimPrincipalId string = apim.outputs.apimPrincipalId
