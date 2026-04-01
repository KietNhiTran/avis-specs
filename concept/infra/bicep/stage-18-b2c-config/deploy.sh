#!/usr/bin/env bash
# ============================================================================
# Stage 18: Azure AD B2C Configuration — Deployment Script
# ============================================================================
# Orchestrates the full B2C setup:
#   1. Register the Microsoft.AzureActiveDirectory resource provider
#   2. Deploy B2C directory via Bicep (or handle existing tenant)
#   3. Deploy B2C endpoint configuration to Key Vault via Bicep
#   4. Create B2C app registration via Microsoft Graph API
#   5. Create B2C user flow (provides instructions — requires Portal)
#   6. Store all configuration values in Key Vault
#   7. Export outputs to JSON
#
# Environment variables:
#   AZURE_SUBSCRIPTION_ID — Target subscription (optional, uses current)
#   B2C_TENANT_NAME       — B2C tenant name (default: avisprototypeb2c)
#   KEY_VAULT_NAME        — Key Vault name (default: zd-kv-avis-dev-ase)
#   APP_RESOURCE_GROUP    — Resource group (default: zd-rg-avis-dev-ase)
#   APIM_GATEWAY_URL      — APIM URL (default: https://zd-apim-gateway-dev-ase.azure-api.net)
#   SKIP_B2C_DIRECTORY    — Set to 'true' to skip B2C tenant creation (use existing)
#   SKIP_APP_REGISTRATION — Set to 'true' to skip app registration step
# ============================================================================

set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================

STAGE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOYMENT_NAME="stage-18-b2c-config-$(date +%Y%m%d%H%M%S)"
OUTPUTS_FILE="${STAGE_DIR}/outputs.json"

# Configurable with defaults
SUBSCRIPTION_ID="${AZURE_SUBSCRIPTION_ID:-}"
B2C_TENANT_NAME="${B2C_TENANT_NAME:-avisprototypeb2c}"
KEY_VAULT_NAME="${KEY_VAULT_NAME:-zd-kv-avis-dev-ase}"
APP_RESOURCE_GROUP="${APP_RESOURCE_GROUP:-zd-rg-avis-dev-ase}"
APIM_GATEWAY_URL="${APIM_GATEWAY_URL:-https://zd-apim-gateway-dev-ase.azure-api.net}"
SKIP_B2C_DIRECTORY="${SKIP_B2C_DIRECTORY:-false}"
SKIP_APP_REGISTRATION="${SKIP_APP_REGISTRATION:-false}"

B2C_TENANT_DOMAIN="${B2C_TENANT_NAME}.onmicrosoft.com"

# ============================================================================
# Logging
# ============================================================================

log_info() {
    echo "[INFO] $(date '+%Y-%m-%d %H:%M:%S') $*"
}

log_warn() {
    echo "[WARN] $(date '+%Y-%m-%d %H:%M:%S') $*"
}

log_error() {
    echo "[ERROR] $(date '+%Y-%m-%d %H:%M:%S') $*" >&2
}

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
        log_section "DEPLOYMENT FAILED"
        log_error "Stage 18 deployment failed with exit code ${exit_code}."
        log_error "Review the output above for details."
        log_error ""
        log_error "Common issues:"
        log_error "  - B2C tenant creation requires specific permissions"
        log_error "  - Graph API access requires admin consent in B2C tenant"
        log_error "  - B2C tenant name may already be taken globally"
        log_error ""
        log_error "For manual setup, run: bash ${STAGE_DIR}/setup-b2c-app.sh"
    fi

    # Restore original subscription context
    if [ -n "${ORIGINAL_SUBSCRIPTION_ID:-}" ]; then
        az account set --subscription "${ORIGINAL_SUBSCRIPTION_ID}" 2>/dev/null || true
    fi

    exit $exit_code
}

trap cleanup EXIT

# ============================================================================
# Step 1: Prerequisites
# ============================================================================

check_prerequisites() {
    log_section "Step 1: Prerequisites Check"

    # Check Azure CLI login
    if ! az account show &>/dev/null; then
        log_error "Not logged in to Azure CLI. Run 'az login' first."
        exit 1
    fi

    # Save and set subscription
    ORIGINAL_SUBSCRIPTION_ID=$(az account show --query id -o tsv)

    if [ -n "${SUBSCRIPTION_ID}" ]; then
        log_info "Setting subscription to ${SUBSCRIPTION_ID}"
        az account set --subscription "${SUBSCRIPTION_ID}"
    else
        SUBSCRIPTION_ID="${ORIGINAL_SUBSCRIPTION_ID}"
    fi

    log_info "Using subscription: ${SUBSCRIPTION_ID}"

    # Check python3 availability (needed for JSON parsing)
    if ! command -v python3 &>/dev/null; then
        log_error "python3 is required for JSON parsing. Please install it."
        exit 1
    fi

    # Check curl availability
    if ! command -v curl &>/dev/null; then
        log_error "curl is required for Graph API calls. Please install it."
        exit 1
    fi

    # Verify resource provider registration
    local rp_state
    rp_state=$(az provider show \
        --namespace Microsoft.AzureActiveDirectory \
        --query "registrationState" \
        -o tsv 2>/dev/null || echo "NotRegistered")

    if [ "${rp_state}" != "Registered" ]; then
        log_info "Registering Microsoft.AzureActiveDirectory resource provider..."
        az provider register --namespace Microsoft.AzureActiveDirectory
        log_info "

---
**Governance warnings:**
- Possible credential/secret in output — use managed identity instead of connection strings or keys.