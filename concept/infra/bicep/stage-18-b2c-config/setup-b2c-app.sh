#!/usr/bin/env bash
# ============================================================================
# B2C App Registration Setup Script
# ============================================================================
# This script creates the avis-buyer-portal app registration inside the B2C
# tenant and stores the client ID and client secret in Key Vault.
#
# Prerequisites:
#   - az login --tenant <b2c-tenant-name>.onmicrosoft.com
#   - User must have Application Administrator or Global Administrator role
#     in the B2C tenant
#
# This script is called by deploy.sh or can be run standalone.
# ============================================================================

set -euo pipefail

B2C_TENANT_NAME="${B2C_TENANT_NAME:-avisprototypeb2c}"
B2C_TENANT_DOMAIN="${B2C_TENANT_NAME}.onmicrosoft.com"
KEY_VAULT_NAME="${KEY_VAULT_NAME:-zd-kv-avis-dev-ase}"
APIM_GATEWAY_URL="${APIM_GATEWAY_URL:-https://zd-apim-gateway-dev-ase.azure-api.net}"
APP_DISPLAY_NAME="avis-buyer-portal"

log_info() {
    echo "[INFO] $(date '+%Y-%m-%d %H:%M:%S') $*"
}

log_warn() {
    echo "[WARN] $(date '+%Y-%m-%d %H:%M:%S') $*"
}

log_error() {
    echo "[ERROR] $(date '+%Y-%m-%d %H:%M:%S') $*" >&2
}

# ============================================================================
# Get Graph API Token for B2C Tenant
# ============================================================================

get_graph_token() {
    local b2c_tenant_id="$1"
    local token
    token=$(az account get-access-token \
        --tenant "${b2c_tenant_id}" \
        --resource "https://graph.microsoft.com" \
        --query "accessToken" \
        -o tsv 2>/dev/null || echo "")
    echo "${token}"
}

# ============================================================================
# Check if App Registration Exists
# ============================================================================

check_existing_app() {
    local token="$1"
    local app_id
    app_id=$(curl -s \
        -H "Authorization: Bearer ${token}" \
        -H "Content-Type: application/json" \
        "https://graph.microsoft.com/v1.0/applications?\$filter=displayName%20eq%20'${APP_DISPLAY_NAME}'" \
        | python3 -c "
import sys, json
data = json.load(sys.stdin)
apps = data.get('value', [])
if apps:
    print(apps[0].get('appId', ''))
" 2>/dev/null || echo "")
    echo "${app_id}"
}

# ============================================================================
# Get App Object ID
# ============================================================================

get_app_object_id() {
    local token="$1"
    local object_id
    object_id=$(curl -s \
        -H "Authorization: Bearer ${token}" \
        -H "Content-Type: application/json" \
        "https://graph.microsoft.com/v1.0/applications?\$filter=displayName%20eq%20'${APP_DISPLAY_NAME}'" \
        | python3 -c "
import sys, json
data = json.load(sys.stdin)
apps = data.get('value', [])
if apps:
    print(apps[0].get('id', ''))
" 2>/dev/null || echo "")
    echo "${object_id}"
}

# ============================================================================
# Create App Registration
# ============================================================================

create_app_registration() {
    local token="$1"

    local redirect_uri="${APIM_GATEWAY_URL}/auth/callback"
    local localhost_redirect="http://localhost:3000/auth/callback"

    local request_body
    request_body=$(cat <<APPJSON
{
    "displayName": "${APP_DISPLAY_NAME}",
    "signInAudience": "AzureADandPersonalMicrosoftAccount",
    "web": {
        "redirectUris": [
            "${redirect_uri}",
            "${localhost_redirect}"
        ],
        "implicitGrantSettings": {
            "enableIdTokenIssuance": true,
            "enableAccessTokenIssuance": false
        }
    },
    "requiredResourceAccess": [
        {
            "resourceAppId": "00000003-0000-0000-c000-000000000000",
            "resourceAccess": [
                {
                    "id": "37f7f235-527c-4136-accd-4a02d197296e",
                    "type": "Scope"
                },
                {
                    "id": "7427e0e9-2fba-42fe-b0c0-848c9e6a8182",
                    "type": "Scope"
                }
            ]
        }
    ]
}
APPJSON
)

    local response
    response=$(curl -s -X POST \
        -H "Authorization: Bearer ${token}" \
        -H "Content-Type: application/json" \
        -d "${request_body}" \
        "https://graph.microsoft.com/v1.0/applications")

    local app_id
    app_id=$(echo "${response}" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if 'error' in data:
    print('ERROR:' + data['error'].get('message', 'Unknown error'), file=sys.stderr)
    sys.exit(1)
print(data.get('appId', ''))
" 2>/dev/null)

    if [ -z "${app_id}" ] || [[ "${app_id}" == ERROR:* ]]; then
        log_error "Failed to create app registration."
        log_error "Response: ${response}"
        return 1
    fi

    echo "${app_id}"
}

# ============================================================================
# Create Client Secret
# ============================================================================

create_client_secret() {
    local token="$1"
    local object_id="$2"

    local secret_body
    secret_body=$(cat <<SECRETJSON
{
    "passwordCredential": {
        "displayName": "avis-prototype-secret",
        "endDateTime": "2026-12-31T23:59:59Z"
    }
}
SECRETJSON
)

    local response
    response=$(curl -s -X POST \
        -H "Authorization: Bearer ${token}" \
        -H "Content-Type: application/json" \
        -d "${secret_body}" \
        "https://graph.microsoft.com/v1.0/applications/${object_id}/addPassword")

    local secret_value
    secret_value=$(echo "${response}" | python3 -c "
import sys, json
data = json.load(sys.stdin)
if 'error' in data:
    print('ERROR:' + data['error'].get('message', 'Unknown error'), file=sys.stderr)
    sys.exit(1)
print(data.get('secretText', ''))
" 2>/dev/null)

    if [ -z "${secret_value}" ]; then
        log_error "Failed to create client secret."
        log_error "Response: ${response}"
        return 1
    fi

    echo "${secret_value}"
}

# ============================================================================
# Store Values in Key Vault
# ============================================================================

store_in_keyvault() {
    local secret_name="$1"
    local secret_value="$2"
    local content_type="${3:-text/plain}"

    # Switch back to main subscription context for Key Vault access
    if [ -n "${MAIN_SUBSCRIPTION_ID:-}" ]; then
        az account set --subscription "${MAIN_SUBSCRIPTION_ID}" 2>/dev/null || true
    fi

    az keyvault secret set \
        --vault-name "${KEY_VAULT_NAME}" \
        --name "${secret_name}" \
        --value "${secret_value}" \
        --content-type "${content_type}" \
        --tags Environment=dev Purpose=buyer-authentication Project=avis-prototype Stage=configuration ManagedBy=script \
        -o none
}

# ============================================================================
# Main
# ============================================================================

main() {
    log_info "=== B2C App Registration Setup ==="
    log_info "B2C Tenant: ${B2C_TENANT_DOMAIN}"
    log_info "Key Vault: ${KEY_VAULT_NAME}"
    log_info "APIM URL: ${APIM_GATEWAY_URL}"

    # Save current subscription for Key Vault operations
    export MAIN_SUBSCRIPTION_ID
    MAIN_SUBSCRIPTION_ID=$(az account show --query id -o tsv 2>/dev/null || echo "")

    # Resolve B2C tenant ID
    local b2c_tenant_id
    b2c_tenant_id=$(az rest \
        --method GET \
        --url "https://management.azure.com/tenants?api-version=2020-01-01" \
        --query "value[?tenantId && domains[?contains(@, '${B2C_TENANT_DOMAIN}')]].tenantId | [0]" \
        -o tsv 2>/dev/null || echo "")

    if [ -z "${b2c_tenant_id}" ]; then
        log_error "Cannot resolve B2C tenant ID for ${B2C_TENANT_DOMAIN}."
        log_error "Ensure the B2C tenant has been provisioned and is accessible."
        exit 1
    fi

    log_info "B2C Tenant ID: ${b2c_tenant_id}"

    # Get Graph token for B2C tenant
    local graph_token
    graph_token=$(get_graph_token "${b2c_tenant_id}")

    if [ -z "${graph_token}" ]; then
        log_error "Cannot obtain Graph API token for B2C tenant."
        log_error "Ensure you have admin rights in the B2C tenant."
        log_error "Try: az login --tenant ${B2C_TENANT_DOMAIN}"
        exit 1
    fi

    log_info "Successfully obtained Graph API token for B2C tenant."

    # Check for existing app registration
    local app_client_id
    app_client_id=$(check_existing_app "${graph_token}")

    if [ -n "${app_client_id}" ]; then
        log_info "App registration '${APP_DISPLAY_NAME}' already exists."
        log_info "Client ID: ${app_client_id}"
    else
        log_info "Creating app registration '${APP_DISPLAY_NAME}'..."
        app_client_id=$(create_app_registration "${graph_token}")
        log_info "App registration created. Client ID: ${app_client_id}"

        # Brief pause for Graph API propagation
        sleep 5
    fi

    # Get object ID for secret creation
    local app_object_id
    app_object_id=$(get_app_object_id "${graph_token}")

    if [ -z "${app_object_id}" ]; then
        log_error "Cannot retrieve app object ID."
        exit 1
    fi

    log_info "App Object ID: ${app_object_id}"

    # Create client secret
    log_info "Creating client secret..."
    local client_secret
    client_secret=$(create_client_secret "${graph_token}" "${app_object_id}")
    log_info "Client secret created."

    # Store client ID and secret in Key Vault
    log_info "Storing B2C client ID in Key Vault..."
    store_in_keyvault "b2c-client-id" "${app_client_id}"

    log_info "Storing B2C client secret in Key Vault..."
    store_in_keyvault "b2c-client-secret" "${client_secret}"

    log_info "Storing B2C tenant ID in Key Vault..."
    store_in_keyvault "b2c-tenant-id" "${b2c_tenant_id}"

    log_info "=== B2C App Registration Setup Complete ==="
    log_info "Client ID: ${app_client_id}"
    log_info "Secrets stored in Key Vault: b2c-client-id, b2c-client-secret, b2c-tenant-id"

    # Output JSON for downstream consumption
    cat <<OUTJSON
{
    "b2cAppClientId": "${app_client_id}",
    "b2cTenantId": "${b2c_tenant_id}",
    "b2cAppObjectId": "${app_object_id}"
}
OUTJSON
}

main "$@"