#!/usr/bin/env bash
# ============================================================================
# Stage 19b: Entra ID Dashboard & Security Groups
# ============================================================================
# Creates the ops dashboard app registration, security groups, and stores
# secrets in Key Vault.
#
# Run this AFTER infra stages 1-7 are deployed (Key Vault must exist).
#
# Prerequisites:
#   - az login (with Application Administrator or Global Administrator role)
#   - Key Vault zd-kv-avis-dev-ase must exist (stage 1)
#   - Resource group zd-rg-avis-dev-ase must exist (stage 1)
#
# Environment variables:
#   RESOURCE_GROUP         — (default: zd-rg-avis-dev-ase)
#   KEY_VAULT_NAME         — (default: zd-kv-avis-dev-ase)
#   CAE_DEFAULT_DOMAIN     — Container Apps Environment default domain (optional)
#   SKIP_DASHBOARD_APP     — Set to 'true' to skip dashboard app registration
#   SKIP_SECURITY_GROUPS   — Set to 'true' to skip security group creation
# ============================================================================

set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================

STAGE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUTS_FILE="${STAGE_DIR}/outputs-dashboard.json"

RESOURCE_GROUP="${RESOURCE_GROUP:-zd-rg-avis-dev-ase}"
KEY_VAULT_NAME="${KEY_VAULT_NAME:-zd-kv-avis-dev-ase}"
CAE_DEFAULT_DOMAIN="${CAE_DEFAULT_DOMAIN:-}"
SKIP_DASHBOARD_APP="${SKIP_DASHBOARD_APP:-false}"
SKIP_SECURITY_GROUPS="${SKIP_SECURITY_GROUPS:-false}"

DASHBOARD_APP_NAME="avis-ops-dashboard"
OPS_GROUP_NAME="avis-ops-team"
DEV_GROUP_NAME="avis-developers"

# ============================================================================
# Logging
# ============================================================================

log_info()    { echo "[INFO]  $(date '+%Y-%m-%d %H:%M:%S') $*"; }
log_warn()    { echo "[WARN]  $(date '+%Y-%m-%d %H:%M:%S') $*"; }
log_error()   { echo "[ERROR] $(date '+%Y-%m-%d %H:%M:%S') $*" >&2; }
log_section() {
    echo ""
    echo "============================================================================"
    echo " $*"
    echo "============================================================================"
}

# ============================================================================
# Error Handling
# ============================================================================

cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        log_section "SETUP FAILED"
        log_error "Stage 19b setup failed with exit code ${exit_code}."
        log_error "Review the output above for details."
    fi
    exit $exit_code
}
trap cleanup EXIT

# ============================================================================
# Preflight
# ============================================================================

log_section "Stage 19b: Dashboard & Security Groups"

TENANT_ID=$(az account show --query tenantId -o tsv 2>/dev/null || true)
if [ -z "$TENANT_ID" ]; then
    log_error "Not logged in. Run: az login"
    exit 1
fi
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
log_info "Tenant:       ${TENANT_ID}"
log_info "Subscription: ${SUBSCRIPTION_ID}"

# Verify Key Vault exists
if ! az keyvault show --name "$KEY_VAULT_NAME" --output none 2>/dev/null; then
    log_error "Key Vault '${KEY_VAULT_NAME}' not found. Deploy infra stages 1-7 first."
    exit 1
fi
log_info "Key Vault:    ${KEY_VAULT_NAME}"

# ============================================================================
# Helpers
# ============================================================================

find_app() {
    az ad app list --display-name "$1" --query "[0].appId" -o tsv 2>/dev/null || echo ""
}

find_group() {
    az ad group list --display-name "$1" --query "[0].id" -o tsv 2>/dev/null || echo ""
}

# ============================================================================
# 1. Dashboard App Registration (avis-ops-dashboard)
# ============================================================================

DASHBOARD_CLIENT_ID=""

if [ "$SKIP_DASHBOARD_APP" = "true" ]; then
    log_info "Skipping dashboard app registration (SKIP_DASHBOARD_APP=true)"
else
    log_section "1. Dashboard App Registration"

    DASHBOARD_CLIENT_ID=$(find_app "$DASHBOARD_APP_NAME")

    if [ -n "$DASHBOARD_CLIENT_ID" ]; then
        log_info "App '${DASHBOARD_APP_NAME}' already exists: ${DASHBOARD_CLIENT_ID}"
    else
        log_info "Creating app registration: ${DASHBOARD_APP_NAME}"

        # Build redirect URIs
        REDIRECT_URIS="http://localhost:3000/auth/callback"
        if [ -n "$CAE_DEFAULT_DOMAIN" ]; then
            REDIRECT_URIS="${REDIRECT_URIS} https://zd-ca-dashboard-dev-ase.${CAE_DEFAULT_DOMAIN}/auth/callback"
        fi

        DASHBOARD_CLIENT_ID=$(az ad app create \
            --display-name "$DASHBOARD_APP_NAME" \
            --sign-in-audience "AzureADMyOrg" \
            --web-redirect-uris $REDIRECT_URIS \
            --query appId -o tsv)

        log_info "Created app: ${DASHBOARD_CLIENT_ID}"

        # Create service principal
        az ad sp create --id "$DASHBOARD_CLIENT_ID" --output none 2>/dev/null || true
        log_info "Service principal created"
    fi

    log_info "Dashboard app registration complete"

    # Store in Key Vault
    log_info "Storing ops-dashboard-client-id in Key Vault..."
    az keyvault secret set \
        --vault-name "$KEY_VAULT_NAME" \
        --name "ops-dashboard-client-id" \
        --value "$DASHBOARD_CLIENT_ID" \
        --output none

    log_info "Storing entra-tenant-id in Key Vault..."
    az keyvault secret set \
        --vault-name "$KEY_VAULT_NAME" \
        --name "entra-tenant-id" \
        --value "$TENANT_ID" \
        --output none

    log_info "Secrets stored in Key Vault"
fi

# ============================================================================
# 2. Security Groups
# ============================================================================

OPS_GROUP_ID=""
DEV_GROUP_ID=""

if [ "$SKIP_SECURITY_GROUPS" = "true" ]; then
    log_info "Skipping security group creation (SKIP_SECURITY_GROUPS=true)"
else
    log_section "3. Security Groups"

    # avis-ops-team
    OPS_GROUP_ID=$(find_group "$OPS_GROUP_NAME")
    if [ -n "$OPS_GROUP_ID" ]; then
        log_info "Group '${OPS_GROUP_NAME}' already exists: ${OPS_GROUP_ID}"
    else
        OPS_GROUP_ID=$(az ad group create \
            --display-name "$OPS_GROUP_NAME" \
            --mail-nickname "$OPS_GROUP_NAME" \
            --query id -o tsv)
        log_info "Created group '${OPS_GROUP_NAME}': ${OPS_GROUP_ID}"
    fi

    # avis-developers
    DEV_GROUP_ID=$(find_group "$DEV_GROUP_NAME")
    if [ -n "$DEV_GROUP_ID" ]; then
        log_info "Group '${DEV_GROUP_NAME}' already exists: ${DEV_GROUP_ID}"
    else
        DEV_GROUP_ID=$(az ad group create \
            --display-name "$DEV_GROUP_NAME" \
            --mail-nickname "$DEV_GROUP_NAME" \
            --query id -o tsv)
        log_info "Created group '${DEV_GROUP_NAME}': ${DEV_GROUP_ID}"
    fi

    # Assign Reader role to ops team on resource group
    if [ -n "$OPS_GROUP_ID" ]; then
        log_info "Assigning Reader role to ${OPS_GROUP_NAME} on ${RESOURCE_GROUP}..."
        az role assignment create \
            --assignee-object-id "$OPS_GROUP_ID" \
            --assignee-principal-type "Group" \
            --role "Reader" \
            --scope "/subscriptions/${SUBSCRIPTION_ID}/resourceGroups/${RESOURCE_GROUP}" \
            --output none 2>/dev/null || log_warn "Reader role already assigned"
    fi

    log_info "Security groups complete"
fi

# ============================================================================
# 3. Output Summary
# ============================================================================

log_section "Summary"

cat > "$OUTPUTS_FILE" <<EOF
{
  "stage": "19b",
  "name": "Dashboard & Security Groups",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "tenant_id": "${TENANT_ID}",
  "subscription_id": "${SUBSCRIPTION_ID}",
  "dashboard_app": {
    "name": "${DASHBOARD_APP_NAME}",
    "client_id": "${DASHBOARD_CLIENT_ID}"
  },
  "security_groups": {
    "ops_team": "${OPS_GROUP_ID}",
    "developers": "${DEV_GROUP_ID}"
  },
  "key_vault_secrets": [
    "ops-dashboard-client-id",
    "entra-tenant-id"
  ]
}
EOF

log_info "Outputs written to ${OUTPUTS_FILE}"
echo ""
log_info "Stage 19b complete ✅"
