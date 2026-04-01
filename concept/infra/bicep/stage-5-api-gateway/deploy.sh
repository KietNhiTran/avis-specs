#!/bin/bash
# ============================================================================
# Stage 5: API Gateway — Deployment Script
# Deploys Azure API Management (Developer tier)
#
# ⚠️  WARNING: APIM Developer tier takes 30–45 minutes to provision.
#     Plan deployment pipeline timing accordingly.
#
# Usage:
#   ./deploy.sh                                     # Full deployment
#   DRY_RUN=true ./deploy.sh                        # What-if analysis only
#   APIM_PUBLISHER_EMAIL=you@example.com ./deploy.sh # Custom publisher email
#
# Prerequisites:
#   - Stage 1 (Foundation) deployed with outputs in ../stage-1-foundation/stage-1-outputs.json
#   - Stage 3 (AI Platform) deployed with outputs in ../stage-3-ai-platform/stage-3-outputs.json
#   - Azure CLI logged in with appropriate permissions
#   - jq installed for JSON output parsing
# ============================================================================

set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly STAGE_NAME="stage-5-api-gateway"
readonly TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
readonly PARAMS_FILE="${SCRIPT_DIR}/main.bicepparam"
readonly DEPLOYMENT_NAME="${STAGE_NAME}-$(date +%Y%m%d-%H%M%S)"

# Defaults — override via environment variables
RESOURCE_GROUP="${RESOURCE_GROUP:-zd-rg-avis-dev-ase}"
LOCATION="${LOCATION:-australiaeast}"
DRY_RUN="${DRY_RUN:-false}"

# Prior stage output files
readonly STAGE1_OUTPUTS_FILE="${SCRIPT_DIR}/../stage-1-foundation/stage-1-outputs.json"
readonly STAGE3_OUTPUTS_FILE="${SCRIPT_DIR}/../stage-3-ai-platform/stage-3-outputs.json"

# This stage output file
readonly OUTPUT_FILE="${SCRIPT_DIR}/stage-5-outputs.json"

# ============================================================================
# Error handling and cleanup
# ============================================================================

cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        echo ""
        echo "============================================"
        echo "ERROR: Stage 5 deployment FAILED (exit code: ${exit_code})"
        echo "============================================"
        echo "  Deployment name:  ${DEPLOYMENT_NAME}"
        echo "  Resource group:   ${RESOURCE_GROUP}"
        echo ""
        echo "Troubleshooting commands:"
        echo "  az deployment group show \\"
        echo "    --resource-group ${RESOURCE_GROUP} \\"
        echo "    --name ${DEPLOYMENT_NAME} \\"
        echo "    --query '{state: properties.provisioningState, error: properties.error}'"
        echo ""
        echo "  az deployment operation group list \\"
        echo "    --resource-group ${RESOURCE_GROUP} \\"
        echo "    --name ${DEPLOYMENT_NAME} \\"
        echo "    --query \"[?properties.provisioningState=='Failed'].{resource: properties.targetResource.resourceName, error: properties.statusMessage.error.message}\""
        echo ""
        echo "NOTE: APIM Developer tier takes 30-45 minutes to provision."
        echo "If the deployment timed out, check progress with:"
        echo "  az apim show --name zd-apim-gateway-dev-ase --resource-group ${RESOURCE_GROUP} --query provisioningState"
        echo "============================================"
    fi
    exit $exit_code
}

trap cleanup EXIT

# ============================================================================
# Utility functions
# ============================================================================

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

check_azure_login() {
    log "Checking Azure login status..."
    if ! az account show &>/dev/null; then
        echo "ERROR: Not logged into Azure. Run 'az login' first."
        exit 1
    fi
    local account_name
    account_name=$(az account show --query name -o tsv)
    local subscription_id
    subscription_id=$(az account show --query id -o tsv)
    log "Azure subscription: ${account_name} (${subscription_id})"
}

check_dependencies() {
    log "Checking required tools..."
    local missing=0
    for cmd in az jq; do
        if ! command -v "${cmd}" &>/dev/null; then
            echo "ERROR: Required tool '${cmd}' is not installed."
            missing=1
        fi
    done
    if [ "${missing}" -eq 1 ]; then
        exit 1
    fi
    log "All required tools found."
}

validate_file_exists() {
    local file_path="$1"
    local description="$2"
    if [ ! -f "${file_path}" ]; then
        echo "ERROR: ${description} not found: ${file_path}"
        echo "Ensure the prerequisite stage has been deployed and outputs captured."
        exit 1
    fi
}

get_output() {
    local file="$1"
    local key="$2"
    local value
    # Try nested .key.value format first (az deployment output), then flat .key
    value=$(jq -r ".${key}.value // .${key} // empty" "${file}" 2>/dev/null || true)
    if [ -z "${value}" ] || [ "${value}" = "null" ]; then
        echo "ERROR: Required output '${key}' not found in ${file}"
        echo "Available keys: $(jq -r 'keys[]' "${file}" 2>/dev/null || echo 'none')"
        exit 1
    fi
    echo "${value}"
}

# ============================================================================
# Pre-flight checks
# ============================================================================

log "============================================"
log "Stage 5: API Gateway — Deployment"
log "============================================"
log ""

check_azure_login
check_dependencies

# Validate Bicep template compiles
log "Validating Bicep template syntax..."
if ! az bicep build --file "${TEMPLATE_FILE}" --stdout > /dev/null 2>&1; then
    echo "ERROR: Bicep template compilation failed:"
    az bicep build --file "${TEMPLATE_FILE}"
    exit 1
fi
log "Template validation passed."

# Verify resource group exists (created in Stage 1)
log "Verifying resource group '${RESOURCE_GROUP}' exists..."
if ! az group show --name "${RESOURCE_GROUP}" &>/dev/null; then
    echo "ERROR: Resource group '${RESOURCE_GROUP}' not found."
    echo "Ensure Stage 1 (Foundation) has been deployed."
    exit 1
fi
log "Resource group verified."

# ============================================================================
# Load prior stage outputs and export as environment variables
# ============================================================================

log ""
log "Loading cross-stage dependencies..."
log ""

log "Loading Stage 1 (Foundation) outputs..."
validate_file_exists "${STAGE1_OUTPUTS_FILE}" "Stage 1 outputs"

export STAGE1_RESOURCE_GROUP_NAME
STAGE1_RESOURCE_GROUP_NAME=$(get_output "${STAGE1_OUTPUTS_FILE}" "resourceGroupName")
log "  resourceGroupName: ${STAGE1_RESOURCE_GROUP_NAME}"

export STAGE1_LOG_ANALYTICS_WORKSPACE_ID
STAGE1_LOG_ANALYTICS_WORKSPACE_ID=$(get_output "${STAGE1_OUTPUTS_FILE}" "logAnalyticsWorkspaceId")
log "  logAnalyticsWorkspaceId: (loaded)"

export STAGE1_APP_INSIGHTS_ID
STAGE1_APP_INSIGHTS_ID=$(get_output "${STAGE1_OUTPUTS_FILE}" "appInsightsId")
log "  appInsightsId: (loaded)"

export STAGE1_APP_INSIGHTS_INSTRUMENTATION_KEY
STAGE1_APP_INSIGHTS_INSTRUMENTATION_KEY=$(get_output "${STAGE1_OUTPUTS_FILE}" "appInsightsInstrumentationKey")
log "  appInsightsInstrumentationKey: (loaded, sensitive — not displayed)"

export STAGE1_KEY_VAULT_NAME
STAGE1_KEY_VAULT_NAME=$(get_output "${STAGE1_OUTPUTS_FILE}" "keyVaultName")
log "  keyVaultName: ${STAGE1_KEY_VAULT_NAME}"

log ""
log "Loading Stage 3 (AI Platform) outputs..."
validate_file_exists "${STAGE3_OUTPUTS_FILE}" "Stage 3 outputs"

export STAGE3_AI_FOUNDRY_HUB_NAME
STAGE3_AI_FOUNDRY_HUB_NAME=$(get_output "${STAGE3_OUTPUTS_FILE}" "aiFoundryHubName")
log "  aiFoundryHubName: ${STAGE3_AI_FOUNDRY_HUB_NAME}"

log ""
log "All cross-stage parameters loaded successfully."

# Set publisher email — require explicit value or use default
export APIM_PUBLISHER_EMAIL="${APIM_PUBLISHER_EMAIL:-admin@avis-prototype.dev}"
log "Publisher email: ${APIM_PUBLISHER_EMAIL}"

# ============================================================================
# Deploy
# ============================================================================

if [ "${DRY_RUN}" = "true" ]; then
    log ""
    log "Running what-if analysis (DRY_RUN=true)..."
    log ""

    az deployment group what-if \
        --resource-group "${RESOURCE_GROUP}" \
        --name "${DEPLOYMENT_NAME}" \
        --template-file "${TEMPLATE_FILE}" \
        --parameters "${PARAMS_FILE}"

    log ""
    log "What-if analysis complete. No resources were modified."
    log "To deploy for real, run: ./deploy.sh (without DRY_RUN=true)"
    exit 0
fi

log ""
log "Starting APIM deployment..."
log "============================================"
log "⚠️  APIM Developer tier takes 30–45 minutes to provision."
log "    Do not interrupt this deployment."
log "============================================"
log "Deployment name: ${DEPLOYMENT_NAME}"
log ""

az deployment group create \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${DEPLOYMENT_NAME}" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters "${PARAMS_FILE}" \
    --verbose

log ""
log "Deployment command completed successfully."

# ============================================================================
# Capture outputs to JSON for downstream stages
# ============================================================================

log "Capturing deployment outputs to ${OUTPUT_FILE}..."

az deployment group show \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${DEPLOYMENT_NAME}" \
    --query properties.outputs \
    --output json > "${OUTPUT_FILE}"

if [ ! -s "${OUTPUT_FILE}" ]; then
    echo "WARNING: Output file is empty. Attempting to retrieve outputs by resource group..."
    # Fallback: try listing the deployment by name pattern
    az deployment group show \
        --resource-group "${RESOURCE_GROUP