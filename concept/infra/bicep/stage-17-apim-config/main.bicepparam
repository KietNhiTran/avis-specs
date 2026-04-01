using 'main.bicep'

// =============================================================================
// Stage 17: APIM API Configuration Parameters
// Populate these from prior stage outputs before deployment.
// deploy.sh reads stage output JSON files to fill these values automatically.
// =============================================================================

param apimName = 'zd-apim-gateway-dev-ase'
param apimLoggerName = 'apim-appinsights-logger'

// From Stage 14 outputs
param voiceGatewayFqdn = '{{VOICE_GATEWAY_FQDN}}'

// From Stage 13 outputs (Orchestrator — not a separate stage, use CAE default domain)
param orchestratorFqdn = '{{ORCHESTRATOR_FQDN}}'

// From Stage 15 outputs
param dashboardFqdn = '{{DASHBOARD_FQDN}}'

// From Stage 12 outputs
param marketAgentFqdn = '{{MARKET_AGENT_FQDN}}'

// From Stage 3 outputs
param aiFoundryEndpoint = '{{AI_FOUNDRY_ENDPOINT}}'

// From Entra ID tenant configuration
param entraIdTenantId = '{{ENTRA_TENANT_ID}}'

// From Entra ID app registration for dashboard
param dashboardAppClientId = '{{DASHBOARD_APP_CLIENT_ID}}'

// Dashboard CORS origin (dashboard external FQDN)
param dashboardCorsOrigin = '{{DASHBOARD_CORS_ORIGIN}}'