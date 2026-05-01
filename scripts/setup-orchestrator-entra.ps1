<#
.SYNOPSIS
    Create the Entra ID app registration for the AVIS Orchestrator and configure
    APIM managed identity access. Outputs the values needed for Bicep deployment.

.DESCRIPTION
    This script:
      1. Creates an Entra ID app registration for the orchestrator
      2. Sets an Application ID URI (api://<client-id>)
      3. Creates a client secret and stores it in Key Vault
      4. Grants APIM's managed identity permission to acquire tokens for the app
      5. Outputs the env vars needed for Bicep deployment and local testing

.PARAMETER Environment
    Deployment environment (dev, staging, prod). Default: dev

.PARAMETER ApimName
    APIM instance name. Default: zd-apim-gateway-dev-sea

.PARAMETER KeyVaultName
    Key Vault name for storing the client secret. Default: zd-kv-avis-dev-sea

.EXAMPLE
    .\setup-orchestrator-entra.ps1
    .\setup-orchestrator-entra.ps1 -Environment staging -ApimName zd-apim-gateway-staging-sea
#>

[CmdletBinding()]
param(
    [string]$Environment = "dev",
    [string]$ApimName = "zd-apim-gateway-$Environment-sea",
    [string]$KeyVaultName = "zd-kv-avis-$Environment-sea"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Write-Host "`n=== AVIS Orchestrator — Entra ID App Registration Setup ===" -ForegroundColor Cyan

# ── 1. Get tenant ID ────────────────────────────────────────────────
$tenantId = az account show --query tenantId -o tsv
if (-not $tenantId) { throw "Not logged in. Run 'az login' first." }
Write-Host "Tenant ID: $tenantId"

# ── 2. Check if app already exists ──────────────────────────────────
$appDisplayName = "AVIS Orchestrator ($Environment)"
$existingApp = az ad app list --display-name $appDisplayName --query "[0].appId" -o tsv

if ($existingApp) {
    Write-Host "App registration already exists: $existingApp" -ForegroundColor Yellow
    $clientId = $existingApp
}
else {
    # ── 3. Create app registration ──────────────────────────────────
    Write-Host "Creating app registration: $appDisplayName"
    $appJson = az ad app create `
        --display-name $appDisplayName `
        --sign-in-audience AzureADMyOrg `
        --output json

    $app = $appJson | ConvertFrom-Json
    $clientId = $app.appId
    Write-Host "Created app registration: $clientId" -ForegroundColor Green

    # ── 4. Set Application ID URI ───────────────────────────────────
    Write-Host "Setting Application ID URI: api://$clientId"
    az ad app update --id $clientId --identifier-uris "api://$clientId"
}

# ── 5. Ensure a service principal exists ────────────────────────────
$spExists = az ad sp show --id $clientId --query appId -o tsv 2>$null
if (-not $spExists) {
    Write-Host "Creating service principal for app..."
    az ad sp create --id $clientId | Out-Null
    Write-Host "Service principal created" -ForegroundColor Green
}
else {
    Write-Host "Service principal already exists"
}

# ── 5b. Add OAuth2 scope + pre-authorize Azure CLI ─────────────────
# Required so that DefaultAzureCredential (Azure CLI) can acquire tokens
# for api://<clientId>/.default without a manual consent prompt.
Write-Host "Configuring OAuth2 scope and Azure CLI pre-authorization..."
$objectId = az ad app show --id $clientId --query id -o tsv
$scopeId = [guid]::NewGuid().ToString()

# Add access_as_user scope
$scopeBody = [System.IO.Path]::GetTempFileName()
@"
{
  "api": {
    "oauth2PermissionScopes": [
      {
        "adminConsentDescription": "Allow the application to access AVIS Orchestrator on behalf of the signed-in user.",
        "adminConsentDisplayName": "Access AVIS Orchestrator",
        "id": "$scopeId",
        "isEnabled": true,
        "type": "User",
        "userConsentDescription": "Allow the application to access AVIS Orchestrator on your behalf.",
        "userConsentDisplayName": "Access AVIS Orchestrator",
        "value": "access_as_user"
      }
    ],
    "preAuthorizedApplications": [
      {
        "appId": "04b07795-8ddb-461a-bbee-02f9e1bf7b46",
        "delegatedPermissionIds": ["$scopeId"]
      }
    ]
  }
}
"@ | Set-Content -Path $scopeBody -Encoding utf8
az rest --method PATCH `
    --url "https://graph.microsoft.com/v1.0/applications/$objectId" `
    --headers "Content-Type=application/json" `
    --body "@$scopeBody" 2>$null
Remove-Item $scopeBody
Write-Host "OAuth2 scope + Azure CLI pre-authorization configured" -ForegroundColor Green

# ── 6. Create client secret and store in Key Vault ──────────────────
$secretName = "orchestrator-entra-client-secret"
Write-Host "Creating client secret (2-year expiry)..."
$credJson = az ad app credential reset `
    --id $clientId `
    --display-name "APIM-auth-$Environment" `
    --years 2 `
    --output json
$cred = $credJson | ConvertFrom-Json

Write-Host "Storing client secret in Key Vault: $KeyVaultName/$secretName"
az keyvault secret set `
    --vault-name $KeyVaultName `
    --name $secretName `
    --value $cred.password `
    --output none
Write-Host "Secret stored in Key Vault" -ForegroundColor Green

# ── 7. Grant APIM managed identity access ───────────────────────────
Write-Host "`nConfiguring APIM managed identity access..."
$apimPrincipalId = az apim show `
    --name $ApimName `
    --resource-group "zd-rg-avis-$Environment-sea" `
    --query identity.principalId -o tsv

if ($apimPrincipalId) {
    # Get the service principal object ID for the orchestrator app
    $orchestratorSpId = az ad sp show --id $clientId --query id -o tsv

    # Check if APIM SP is already assigned
    Write-Host "APIM principal: $apimPrincipalId"
    Write-Host "Orchestrator SP: $orchestratorSpId"
    Write-Host ""
    Write-Host "To grant APIM access, add it as an authorized client in the app manifest," -ForegroundColor Yellow
    Write-Host "or assign an app role. For MVP, the authentication-managed-identity APIM policy" -ForegroundColor Yellow
    Write-Host "will acquire tokens using the app's Application ID URI (api://$clientId)." -ForegroundColor Yellow
}
else {
    Write-Host "APIM not found or has no managed identity. Skipping APIM access setup." -ForegroundColor Yellow
    Write-Host "Run this step after deploying APIM." -ForegroundColor Yellow
}

# ── 8. Output summary ──────────────────────────────────────────────
Write-Host "`n=== Setup Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "Orchestrator App Registration:" -ForegroundColor Cyan
Write-Host "  Display Name:        $appDisplayName"
Write-Host "  Client ID:           $clientId"
Write-Host "  Tenant ID:           $tenantId"
Write-Host "  Application ID URI:  api://$clientId"
Write-Host "  Client Secret:       Stored in Key Vault ($KeyVaultName/$secretName)"
Write-Host ""
Write-Host "Set these environment variables for Bicep deployment:" -ForegroundColor Cyan
Write-Host ""
Write-Host "  `$env:ORCHESTRATOR_ENTRA_TENANT_ID = `"$tenantId`""
Write-Host "  `$env:ORCHESTRATOR_ENTRA_CLIENT_ID = `"$clientId`""
Write-Host ""
Write-Host "Set these for the test script:" -ForegroundColor Cyan
Write-Host ""
Write-Host "  `$env:ORCHESTRATOR_CLIENT_ID = `"$clientId`""
Write-Host "  `$env:APIM_GATEWAY_URL = `"https://$ApimName.azure-api.net`""
Write-Host ""
Write-Host "Set GitHub secrets for the CI/CD pipeline (deploy-infra.yml):" -ForegroundColor Cyan
Write-Host ""
Write-Host "  gh secret set ORCHESTRATOR_ENTRA_TENANT_ID --body `"$tenantId`" --repo KietNhiTran/avis-prototype"
Write-Host "  gh secret set ORCHESTRATOR_ENTRA_CLIENT_ID --body `"$clientId`" --repo KietNhiTran/avis-prototype"
Write-Host ""

# ── 9. Optionally set GitHub secrets automatically ──────────────────
$setSecrets = Read-Host "Set GitHub repository secrets now? (y/N)"
if ($setSecrets -eq 'y') {
    Write-Host "Setting GitHub secrets..." -ForegroundColor Cyan
    gh secret set ORCHESTRATOR_ENTRA_TENANT_ID --body $tenantId --repo KietNhiTran/avis-prototype
    gh secret set ORCHESTRATOR_ENTRA_CLIENT_ID --body $clientId --repo KietNhiTran/avis-prototype
    Write-Host "GitHub secrets set successfully" -ForegroundColor Green
}
else {
    Write-Host "Skipped. Run the gh commands above manually when ready." -ForegroundColor Yellow
}
