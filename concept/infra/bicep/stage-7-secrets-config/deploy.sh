#!/bin/bash
# ============================================================================
# Stage 7: Secrets Configuration — Deployment Script
# ============================================================================
# Populates Azure Key Vault with 15 secrets containing service endpoints,
# API keys, and configuration values required by Container Apps.
#
# Prerequisites:
#   - Azure CLI logged in (az login)
#   - Stages 1-6 deployed successfully
#   - Deploying principal has Key Vault Secrets Officer role on the Key Vault
#   - jq installed (for output parsing)
#
# Usage:
#   ./deploy.sh                  # Full deployment
#   DRY_RUN=true ./deploy.sh     # What-if analysis only
#
# Environment variables:
#   DRY_RUN    — Set to 'true' for what-if mode (default: false)
# ============================================================================
set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
PARAM_FILE="${SCRIPT_DIR}/main.bicepparam"
OUTPUT_FILE="${SCRIPT_DIR}/stage-7-outputs.json"
DEPLOYMENT_NAME="stage-7-secrets-config-$(date +%Y%m%d-%H%M%S)"
DRY_RUN="${DRY_RUN:-false}"

# Prior stage output file paths
STAGE1_OUTPUTS="${SCRIPT_DIR}/../stage-1-foundation/stage-1-outputs.json"
STAGE2_OUTPUTS="${SCRIPT_DIR}/../stage-2-data-storage/stage-2-outputs.json"
STAGE3_OUTPUTS="${SCRIPT_DIR}/../stage-3-ai-platform/stage-3-outputs.json"
STAGE5_OUTPUTS="${SCRIPT_DIR}/../stage-5-api-gateway/stage-5-outputs.json"
STAGE6_OUTPUTS="${SCRIPT_DIR}/../stage-6-container-apps-env/stage-6-outputs.json"

# ============================================================================
# Helper: Read value from prior stage output JSON
# Usage: read_output <file> <key> <default>
# Tries .key.value (ARM output format) then .key (flat format)
# ============================================================================
read_output() {
    local file="$1"
    local key="$2"
    local default_val="${3:-}"
    if [ -f "${file}" ]; then
        local val
        val=$(jq -r ".${key}.value // .${key} // empty" "${file}" 2>/dev/null || echo "")
        if [ -n "${val}" ] && [ "${val}" != "null" ]; then
            echo "${val}"
            return
        fi
    fi
    echo "${default_val}"
}

# Resolve resource group from Stage 1 outputs
RESOURCE_GROUP=$(read_output "${STAGE1_OUTPUTS}" "resourceGroupName" "zd-rg-avis-dev-ase")

# ============================================================================
# Logging Helpers
# ============================================================================
log_info()    { echo "[INFO]    $(date +%H:%M:%S) $*"; }
log_success() { echo "[SUCCESS] $(date +%H:%M:%S) $*"; }
log_warn()    { echo "[WARN]    $(date +%H:%M:%S) $*"; }
log_error()   { echo "[ERROR]   $(date +%H:%M:%S) $*" >&2; }

# ============================================================================
# Error Handling Trap
# ============================================================================
cleanup() {
    local exit_code=$?
    if [ ${exit_code} -ne 0 ]; then
        echo ""
        log_error "============================================"
        log_error "Stage 7: Secrets Configuration — FAILED"
        log_error "============================================"
        log_error "Exit code: ${exit_code}"
        log_error "Deployment: ${DEPLOYMENT_NAME}"
        log_error ""
        log_error "Troubleshooting steps:"
        log_error "  1. View deployment status:"
        log_error "     az deployment group show --resource-group ${RESOURCE_GROUP} --name ${DEPLOYMENT_NAME} --query properties.provisioningState -o tsv"
        log_error "  2. View failed operations:"
        log_error "     az deployment group operation list --resource-group ${RESOURCE_GROUP} --name ${DEPLOYMENT_NAME} --query \"[?properties.provisioningState=='Failed']\" -o table"
        log_error "  3. Verify deploying principal has Key Vault Secrets Officer role"
        log_error "  4. Verify all prior stages (1-6) deployed successfully"
        log_error "  5. Verify AI Search has local auth enabled (disableLocalAuth: false):"
        log_error "     az search service show --name <search-name> --resource-group ${RESOURCE_GROUP} --query disableLocalAuth -o tsv"
    fi
}
trap cleanup EXIT

# ============================================================================
# Banner
# ============================================================================
echo ""
echo "============================================"
echo " Stage 7: Secrets Configuration"
echo "============================================"
echo " Resource Group:  ${RESOURCE_GROUP}"
echo " Template:        ${TEMPLATE_FILE}"
echo " Parameters:      ${PARAM_FILE}"
echo " Output File:     ${OUTPUT_FILE}"
echo " Deployment:      ${DEPLOYMENT_NAME}"
echo " Dry Run:         ${DRY_RUN}"
echo "============================================"
echo ""

# ============================================================================
# Pre-Flight Checks
# ============================================================================
log_info "Running pre-flight checks..."

# 1. Azure CLI login
if ! az account show &>/dev/null; then
    log_error "Not logged in to Azure CLI. Run 'az login' first."
    exit 1
fi
SUBSCRIPTION_NAME=$(az account show --query name -o tsv)
log_success "Azure CLI authenticated (subscription: ${SUBSCRIPTION_NAME})"

# 2. jq availability
if ! command -v jq &>/dev/null; then
    log_error "jq is required but not installed. Install it: https://jqlang.github.io/jq/download/"
    exit 1
fi
log_success "jq available"

# 3. Template file exists
if [ ! -f "${TEMPLATE_FILE}" ]; then
    log_error "Template file not found: ${TEMPLATE_FILE}"
    exit 1
fi
log_success "Template file found"

# 4. Parameter file exists
if [ ! -f "${PARAM_FILE}" ]; then
    log_error "Parameter file not found: ${PARAM_FILE}"
    exit 1
fi
log_success "Parameter file found"

# 5. Resource group exists (Stage 1)
if ! az group show --name "${RESOURCE_GROUP}" &>/dev/null; then
    log_error "Resource group '${RESOURCE_GROUP}' not found. Deploy Stage 1 first."
    exit 1
fi
log_success "Resource group '${RESOURCE_GROUP}' exists"

# 6. Key Vault exists (Stage 1)
KV_NAME=$(read_output "${STAGE1_OUTPUTS}" "keyVaultName" "zd-kv-avis-dev-ase")
if ! az keyvault show --name "${KV_NAME}" --resource-group "${RESOURCE_GROUP}" &>/dev/null; then
    log_error "Key Vault '${KV_NAME}' not found in '${RESOURCE_GROUP}'. Deploy Stage 1 first."
    exit 1
fi
log_success "Key Vault '${KV_NAME}' exists"

# 7. AI Search exists and local auth is enabled (Stage 2)
SEARCH_NAME=$(read_output "${STAGE2_OUTPUTS}" "searchServiceName" "zd-srch-avis-dev-ase")
if az search service show --name "${SEARCH_NAME}" --resource-group "${RESOURCE_GROUP}" &>/dev/null; then
    SEARCH_LOCAL_AUTH_DISABLED=$(az search service show \
        --name "${SEARCH_NAME}" \
        --resource-group "${RESOURCE_GROUP}" \
        --query "disableLocalAuth" -o tsv 2>/dev/null || echo "false")
    if [ "${SEARCH_LOCAL_AUTH_DISABLED}" = "true" ]; then
        log_error "AI Search '${SEARCH_NAME}' has disableLocalAuth=true."
        log_error "listAdminKeys() will fail. Either:"
        log_error "  1. Re-deploy Stage 2 with disableLocalAuth: false, or"
        log_error "  2. Remove search-admin-key secret and use MI for data seeding."
        exit 1
    fi
    log_success "AI Search '${SEARCH_NAME}' exists (local auth enabled)"
else
    log_warn "AI Search '${SEARCH_NAME}' not found. search-admin-key secret will fail at deploy time."
fi

# 8. Speech Service exists (Stage 3)
SPEECH_NAME=$(read_output "${STAGE3_OUTPUTS}" "speechServiceName" "zd-spch-avis-dev-ase")
if az cognitiveservices account show --name "${SPEECH_NAME}" --resource-group "${RESOURCE_GROUP}" &>/dev/null; then
    log_success "AI Speech '${SPEECH_NAME}' exists"
else
    log_warn "AI Speech '${SPEECH_NAME}' not found. speech-api-key secret will fail at deploy time."
fi

# 9. APIM exists (Stage 5)
APIM_NAME=$(read_output "${STAGE5_OUTPUTS}" "apimName" "zd-apim-gateway-dev-ase")
if az apim show --name "${APIM_NAME}" --resource-group "${RESOURCE_GROUP}" &>/dev/null; then
    log_success "API Management '${APIM_NAME}' exists"
else
    log_warn "API Management '${APIM_NAME}' not found. apim-gateway-url secret will fail at deploy time."
fi

# 10. Container Apps Environment exists (Stage 6)
CAE_NAME=$(read_output "${STAGE6_OUTPUTS}" "containerAppsEnvName" "zd-cae-agents-dev-ase")
if az containerapp env show --name "${CAE_NAME}" --resource-group "${RESOURCE_GROUP}" &>/dev/null; then
    log_success "Container Apps Environment '${CAE_NAME}' exists"
else
    log_warn "Container Apps Environment '${CAE_NAME}' not found. container-apps-env-domain secret will fail at deploy time."
fi

# 11. Monitoring resource group exists (Stage 1)
MON_RG=$(read_output "${STAGE1_OUTPUTS}" "monitoringResourceGroupName" "pm-rg-avis-dev-ase")
if ! az group show --name "${MON_RG}" &>/dev/null; then
    log_error "Monitoring resource group '${MON_RG}' not found. Deploy Stage 1 first."
    exit 1
fi
log_success "Monitoring resource group '${MON_RG}' exists"

echo ""
log_success "All pre-flight checks passed"

# ============================================================================
# Validate Bicep Template
# ============================================================================
echo ""
log_info "Validating Bicep template syntax..."
az bicep build --file "${TEMPLATE_FILE}" --stdout > /dev/null 2>&1
log_success "Bicep template compiled successfully"

# ============================================================================
# Deploy or What-If
# ============================================================================
echo ""

if [ "${DRY_RUN}" = "true" ]; then
    log_info "Running what-if analysis (DRY_RUN=true)..."
    echo ""

    az deployment group what-if \
        --resource-group "${RESOURCE_GROUP}" \
        --name "${DEPLOYMENT_NAME}" \
        --template-file "${TEMPLATE_FILE}" \
        --parameters "${PARAM_FILE}" \
        2>&1

    echo ""
    log_success "What-if analysis complete. No changes were made."
    # Clear the error trap on successful exit
    trap - EXIT
    exit 0
fi

log_info "Deploying Stage 7: Secrets Configuration..."

---
**Governance warnings:**
- Possible credential/secret in output — use managed identity instead of connection strings or keys.