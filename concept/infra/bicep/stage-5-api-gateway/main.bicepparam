using 'main.bicep'

// ============================================================================
// Stage 5: API Gateway — Parameter Values
//
// Cross-stage dependencies are loaded from environment variables set by
// deploy.sh from prior stage output JSON files. Empty-string defaults
// cause deployment validation errors if deploy.sh fails to load them —
// this is intentional (fail-fast).
// ============================================================================

// Environment configuration
param location = 'australiaeast'
param environment = 'dev'
param project = 'avis-prototype'

// APIM configuration
param publisherEmail = readEnvironmentVariable('APIM_PUBLISHER_EMAIL', 'admin@avis-prototype.dev')
param publisherName = 'AVIS Asia'

// From Stage 1: Foundation
param resourceGroupName = readEnvironmentVariable('STAGE1_RESOURCE_GROUP_NAME', '')
param logAnalyticsWorkspaceId = readEnvironmentVariable('STAGE1_LOG_ANALYTICS_WORKSPACE_ID', '')
param appInsightsId = readEnvironmentVariable('STAGE1_APP_INSIGHTS_ID', '')
param appInsightsInstrumentationKey = readEnvironmentVariable('STAGE1_APP_INSIGHTS_INSTRUMENTATION_KEY', '')
param keyVaultName = readEnvironmentVariable('STAGE1_KEY_VAULT_NAME', '')

// From Stage 3: AI Platform
param aiFoundryHubName = readEnvironmentVariable('STAGE3_AI_FOUNDRY_HUB_NAME', '')