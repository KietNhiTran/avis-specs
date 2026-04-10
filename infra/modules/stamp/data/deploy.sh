#!/bin/bash
# ============================================================================
# Stage 2: Data Layer — Deployment Script
# AVIS Asia Prototype
#
# Deploys: Cosmos DB, Azure Storage Account, Azure AI Search with RBAC + diagnostics
# Prerequisites: Stage 1 (Foundation) must be deployed first
#
# Usage:
#   ./deploy.sh                    # Full deployment
#   DRY_RUN=true ./deploy.sh       # What-if analysis only
#   DEPLOYER_PRINCIPAL_ID=<id> ./deploy.sh  # Override deployer identity
# ============================================================================
set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE_NAME="data"
DEPLOYMENT_NAME="${STAGE_NAME}-$(date +%Y%m%d-%H%M%S)"
RESOURCE_GROUP="zd-rg-avis-dev-sea"
MONITORING_RG="pm-rg-avis-dev-sea"
TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
PARAMS_FILE="${SCRIPT_DIR}/main.bicepparam"
FOUNDATION_OUTPUTS_FILE="${SCRIPT_DIR}/../foundation/foundation-outputs.json"
OUTPUT_FILE="${SCRIPT_DIR}/data-outputs.json"
DRY_RUN="${DRY_RUN:-false}"

# ---------------------------------------------------------------------------
# Colours for output
# ---------------------------------------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# ---------------------------------------------------------------------------
# Logging helpers
# ---------------------------------------------------------------------------
log_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[OK]${NC} $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }

# ---------------------------------------------------------------------------
# Error handling / cleanup
# ---------------------------------------------------------------------------
cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        echo ""
        log_error "========================================="
        log_error "Deployment FAILED (exit code: ${exit_code})"
        log_error "Deployment name: ${DEPLOYMENT_NAME}"
        log_error "========================================="
        echo ""
        log_error "Troubleshooting commands:"
        echo "  az deployment group show \\"
        echo "    --resource-group ${RESOURCE_GROUP} \\"
        echo "    --name ${DEPLOYMENT_NAME} \\"
        echo "    --query properties.error"
        echo ""
        echo "  az deployment operation group list \\"
        echo "    --resource-group ${RESOURCE_GROUP} \\"
        echo "    --name ${DEPLOYMENT_NAME} \\"
        echo "    --query \"[?properties.statusCode!='OK']\" -o table"
    fi
}
trap cleanup EXIT

# ---------------------------------------------------------------------------
# 1. Prerequisites check
# ---------------------------------------------------------------------------
echo ""
log_info "============================================"
log_info "Stage 2: Data Layer — Deployment"
log_info "============================================"
echo ""

log_info "Checking prerequisites..."

# Azure CLI installed
if ! command -v az &> /dev/null; then
    log_error "Azure CLI (az) is not installed."
    log_error "Install: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli"
    exit 1
fi
log_success "Azure CLI found"

# Azure login check
if ! az account show &> /dev/null 2>&1; then
    log_error "Not logged in to Azure. Run 'az login' first."
    exit 1
fi

CURRENT_SUB=$(az account show --query name -o tsv)
CURRENT_SUB_ID=$(az account show --query id -o tsv)
log_success "Logged in to Azure subscription: ${CURRENT_SUB} (${CURRENT_SUB_ID})"

# Bicep CLI check
if ! az bicep version &> /dev/null 2>&1; then
    log_warn "Bicep CLI not found. Installing..."
    az bicep install
fi
log_success "Bicep CLI available"

# Template files exist
if [ ! -f "${TEMPLATE_FILE}" ]; then
    log_error "Template file not found: ${TEMPLATE_FILE}"
    exit 1
fi
log_success "Template file found: ${TEMPLATE_FILE}"

if [ ! -f "${PARAMS_FILE}" ]; then
    log_error "Parameter file not found: ${PARAMS_FILE}"
    exit 1
fi
log_success "Parameter file found: ${PARAMS_FILE}"

# ---------------------------------------------------------------------------
# 2. Verify Stage 1 resources exist
# ---------------------------------------------------------------------------
echo ""
log_info "Verifying Stage 1 (Foundation) resources..."

# Application resource group
if ! az group show --name "${RESOURCE_GROUP}" &> /dev/null 2>&1; then
    log_error "Resource group '${RESOURCE_GROUP}' not found. Deploy Stage 1 first."
    exit 1
fi
log_success "Resource group '${RESOURCE_GROUP}' exists"

# Monitoring resource group
if ! az group show --name "${MONITORING_RG}" &> /dev/null 2>&1; then
    log_error "Monitoring resource group '${MONITORING_RG}' not found. Deploy Stage 1 first."
    exit 1
fi
log_success "Monitoring resource group '${MONITORING_RG}' exists"

# User-assigned managed identity
if ! az identity show --resource-group "${RESOURCE_GROUP}" --name "zd-id-avis-dev-sea" &> /dev/null 2>&1; then
    log_error "Managed identity 'zd-id-avis-dev-sea' not found in '${RESOURCE_GROUP}'. Deploy Stage 1 first."
    exit 1
fi
log_success "Managed identity 'zd-id-avis-dev-sea' exists"

# Log Analytics workspace
if ! az monitor log-analytics workspace show --resource-group "${MONITORING_RG}" --workspace-name "pm-log-avis-dev-sea" &> /dev/null 2>&1; then
    log_error "Log Analytics workspace 'pm-log-avis-dev-sea' not found in '${MONITORING_RG}'. Deploy Stage 1 first."
    exit 1
fi
log_success "Log Analytics workspace 'pm-log-avis-dev-sea' exists"

# Check for foundation outputs file (informational)
if [ -f "${FOUNDATION_OUTPUTS_FILE}" ]; then
    log_success "Foundation outputs file found: ${FOUNDATION_OUTPUTS_FILE}"
else
    log_warn "Foundation outputs file not found at: ${FOUNDATION_OUTPUTS_FILE}"
    log_warn "Using default parameter values from main.bicepparam"
fi

# ---------------------------------------------------------------------------
# 3. Resolve deployer principal ID
# ---------------------------------------------------------------------------
echo ""
DEPLOYER_PRINCIPAL_ID="${DEPLOYER_PRINCIPAL_ID:-}"
if [ -z "${DEPLOYER_PRINCIPAL_ID}" ]; then
    log_info "Resolving deployer principal ID from current Azure CLI session..."
    DEPLOYER_PRINCIPAL_ID=$(az ad signed-in-user show --query id -o tsv 2>/dev/null || echo "")
    if [ -n "${DEPLOYER_PRINCIPAL_ID}" ]; then
        DEPLOYER_PRINCIPAL_TYPE="${DEPLOYER_PRINCIPAL_TYPE:-User}"
        log_success "Deployer principal ID (user): ${DEPLOYER_PRINCIPAL_ID}"
    else
        # Not a user login — try service principal (OIDC / client-credentials)
        log_info "Signed-in user not available — attempting service principal detection..."
        SP_APP_ID=$(az account show --query user.name -o tsv 2>/dev/null || echo "")
        if [ -n "${SP_APP_ID}" ] && [ "${SP_APP_ID}" != "null" ]; then
            # Resolve the SP (enterprise-app) object ID from the client/app ID.
            # IMPORTANT: Do NOT use `az ad app show` — that returns the Application
            # object ID which is rejected by role assignments with
            # "PrincipalTypeNotSupported".
            DEPLOYER_PRINCIPAL_ID=$(az ad sp show --id "${SP_APP_ID}" --query id -o tsv 2>/dev/null || echo "")
        fi
        if [ -n "${DEPLOYER_PRINCIPAL_ID}" ]; then
            DEPLOYER_PRINCIPAL_TYPE="${DEPLOYER_PRINCIPAL_TYPE:-ServicePrincipal}"
            log_success "Deployer principal ID (service principal): ${DEPLOYER_PRINCIPAL_ID}"
        else
            log_warn "Could not resolve deployer principal ID (may be a service principal)."
            log_warn "Deployer RBAC assignment will be skipped. Set DEPLOYER_PRINCIPAL_ID env var to override."
        fi
    fi
else
    log_info "Using provided deployer principal ID: ${DEPLOYER_PRINCIPAL_ID}"
fi
# Default to 'User' when principal ID was provided externally without a type.
# When auto-detected above, the type is already set (User or ServicePrincipal).
DEPLOYER_PRINCIPAL_TYPE="${DEPLOYER_PRINCIPAL_TYPE:-User}"

# ---------------------------------------------------------------------------
# 4. Validate Bicep template
# ---------------------------------------------------------------------------
echo ""
log_info "Validating Bicep template..."
az bicep build --file "${TEMPLATE_FILE}" --stdout > /dev/null 2>&1
log_success "Bicep template compiled successfully"

# ---------------------------------------------------------------------------
# 5. Build deployment parameter overrides
# ---------------------------------------------------------------------------
OVERRIDE_PARAMS=()
if [ -n "${DEPLOYER_PRINCIPAL_ID}" ]; then
    OVERRIDE_PARAMS+=(--parameters "deployerPrincipalId=${DEPLOYER_PRINCIPAL_ID}")
fi

# ---------------------------------------------------------------------------
# 6. Deploy (what-if or execute)
# ---------------------------------------------------------------------------
echo ""
if [ "${DRY_RUN}" = "true" ]; then
    log_info "Running what-if analysis (DRY_RUN=true)..."
    log_info "Deployment name: ${DEPLOYMENT_NAME}"
    echo ""

    az deployment group what-if \
        --resource-group "${RESOURCE_GROUP}" \
        --template-file "${TEMPLATE_FILE}" \
        --parameters "${PARAMS_FILE}" \
        "${OVERRIDE_PARAMS[@]+"${OVERRIDE_PARAMS[@]}"}" \
        --name "${DEPLOYMENT_NAME}"

    echo ""
    log_success "What-if analysis complete. No resources were modified."
    log_info "Remove DRY_RUN=true to execute the deployment."
    exit 0
fi

log_info "Starting deployment..."
log_info "  Deployment name : ${DEPLOYMENT_NAME}"
log_info "  Resource group  : ${RESOURCE_GROUP}"
log_info "  Template        : ${TEMPLATE_FILE}"
log_info "  Parameters      : ${PARAMS_FILE}"
echo ""

az deployment group create \
    --resource-group "${RESOURCE_GROUP}" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters "${PARAMS_FILE}" \
    "${OVERRIDE_PARAMS[@]+"${OVERRIDE_PARAMS[@]}"}" \
    --name "${DEPLOYMENT_NAME}" \
    --verbose

echo ""
log_success "Deployment '${DEPLOYMENT_NAME}' completed successfully"

# ---------------------------------------------------------------------------
# 7. Capture outputs
# ---------------------------------------------------------------------------
echo ""
log_info "Capturing deployment outputs to ${OUTPUT_FILE}..."

az deployment group show \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${DEPLOYMENT_NAME}" \
    --query properties.outputs \
    -o json > "${OUTPUT_FILE}"

log_success "Outputs saved to ${OUTPUT_FILE}"
echo ""
log_info "Deployment outputs:"
cat "${OUTPUT_FILE}" | python3 -m json.tool 2>/dev/null || cat "${OUTPUT_FILE}"

# ---------------------------------------------------------------------------
# 8. Post-deployment verification
# ---------------------------------------------------------------------------
echo ""
log_info "============================================"
log_info "Post-deployment verification"
log_info "============================================"

STORAGE_NAME=$(az deployment group show \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${DEPLOYMENT_NAME}" \
    --query 'properties.outputs.storageAccountName.value' \
    -o tsv 2>/dev/null || echo "")

if [ -z "${STORAGE_NAME}" ]; then
    log_warn "Could not read storage account name from deployment outputs. Skipping verification."
    exit 0
fi

log_info "Verifying storage account: ${STORAGE_NAME}"
echo ""

# Check: shared key access disabled [ST-001]
SHARED_KEY=$(az storage account show \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${STORAGE_NAME}" \
    --query 'allowSharedKeyAccess' \
    -o tsv 2>/dev/null || echo "unknown")

if [ "${