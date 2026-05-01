# AVIS Orchestrator — APIM Gateway Test

Test the Orchestrator Agent via the APIM gateway with Entra ID authentication.

## Prerequisites

### 1. Azure CLI login

```powershell
az login
```

### 2. Create the Orchestrator Entra ID App Registration

Run the setup script (one-time):

```powershell
.\scripts\setup-orchestrator-entra.ps1
```

This creates:
- An Entra ID app registration (`AVIS Orchestrator (dev)`)
- A service principal
- A client secret stored in Key Vault
- Outputs the `ORCHESTRATOR_ENTRA_CLIENT_ID` and `ORCHESTRATOR_ENTRA_TENANT_ID` values

### 3. Deploy infrastructure with Entra ID params

```powershell
$env:DEPLOYER_PRINCIPAL_ID = (az ad signed-in-user show --query id -o tsv)
$env:ORCHESTRATOR_ENTRA_TENANT_ID = (az account show --query tenantId -o tsv)
$env:ORCHESTRATOR_ENTRA_CLIENT_ID = "<client-id-from-setup-script>"

az deployment sub create --location southeastasia `
    --template-file infra/main.bicep `
    --parameters infra/main.bicepparam
```

### 4. Install test dependencies

```powershell
pip install httpx azure-identity
```

## RBAC Roles Required for Local Testing

Your Azure CLI user needs these roles to run the test script locally:

| Role | Scope | Why |
|------|-------|-----|
| **User** in the Entra ID tenant | Tenant | To acquire tokens via `DefaultAzureCredential` |

Additionally, your user must be authorized to acquire tokens for the orchestrator app. Either:

- **Option A (recommended for dev):** Add your user's Object ID to the app's "Users and groups" in the Enterprise Application, OR
- **Option B:** No extra assignment needed if the app registration has `"signInAudience": "AzureADMyOrg"` and your user is in the same tenant (default — any tenant member can acquire a token)

> **Note:** The APIM `validate-jwt` policy only checks that the token is issued by your tenant and has the correct audience. It does not check app roles. To restrict access to specific users/groups, add `<required-claims>` to the APIM policy.

### APIM Managed Identity

The APIM system-assigned managed identity needs to acquire tokens for the orchestrator app (Hop 2: APIM → Container App). This is handled by the `authentication-managed-identity` APIM policy, which uses the app's `api://<client-id>` as the resource. No extra role assignment on the app registration is needed for this — APIM acquires a token as a first-party caller.

## Run the Test

```powershell
cd src/demo-client

# Required
$env:APIM_GATEWAY_URL = "https://zd-apim-gateway-dev-sea.azure-api.net"
$env:ORCHESTRATOR_CLIENT_ID = "2a8dc59c-ed6b-4ec5-891e-378f25f5b705" 

# Optional overrides
$env:FARMER_ID = "farmer-001-minh"
$env:TEST_MESSAGE = "What is the weather forecast for my rice crops?"

python test_orchestrator_apim.py
```

### Expected output

```
Acquiring Entra ID token for client: <client-id>
Token acquired (length=...)

POST https://zd-apim-gateway-dev-sea.azure-api.net/orchestrator/api/v1/conversation
  farmerId: farmer-001
  message:  What is the weather forecast for my rice crops?

Status: 200
Correlation ID: ...
Session ID:     ...
Processing:     ...ms

Response:
<agent response text>

--- Validation ---
PASS: All required fields present and farmerId matches

GET https://zd-apim-gateway-dev-sea.azure-api.net/orchestrator/healthz
Health status: 200
PASS: Health check OK
```

## Testing Without APIM (Direct to Orchestrator)

For local development without APIM, call the orchestrator directly:

```powershell
# Start agents locally
.\scripts\start-agents.ps1

# Call orchestrator directly (no auth needed locally)
python test_orchestrator_session.py
```

## Architecture

```
┌─────────────┐     Entra ID JWT      ┌──────────┐    MI token     ┌──────────────────┐
│ Demo Client  │ ──────────────────►   │   APIM   │ ──────────────► │  Orchestrator CA │
│ (local)      │   Bearer token        │ Gateway  │  EasyAuth       │  (external: true)│
└─────────────┘                        └──────────┘                 └──────────────────┘
                                        validate-jwt                      │
                                        rate-limit 60/min                 │ A2A (internal)
                                        auth-managed-identity        ┌────┴────┐
                                                                     │         │
                                                                  Climate   Market
                                                                  Agent     Agent
```

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `AADSTS700016: Application not found` | Wrong `ORCHESTRATOR_CLIENT_ID` | Run `az ad app list --display-name "AVIS Orchestrator"` to find the correct ID |
| `401 Unauthorized` from APIM | Token audience mismatch | Ensure token scope is `api://<client-id>/.default` |
| `403 Forbidden` from Container App | EasyAuth rejecting the token | Check the orchestrator Container App's auth config matches the tenant/client ID |
| `429 Too Many Requests` | APIM rate limit hit | Wait 60 seconds or increase the limit in `apim-orchestrator.bicep` |
| `DefaultAzureCredential` hangs | Known VS Code terminal issue | Run `az account get-access-token --resource api://<client-id>` first to prime the cache |
