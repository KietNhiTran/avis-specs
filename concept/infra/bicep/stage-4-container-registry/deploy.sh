#!/bin/bash
# ============================================================================
# Stage 4: Container Registry — Deployment Script
#
# Deploys Azure Container Registry (Basic) with AcrPull RBAC for the shared
# user-assigned managed identity from Stage 1.
#
# Prerequisites:
#   - Azure CLI authenticated (az login)
#   - Stage 1 (Foundation) deployed — provides resource group, managed identity,
#     and Log Analytics workspace
#
# Usage:
#   ./deploy.sh              # Deploy
#   DRY_RUN=true ./deploy.sh # What-if analysis only
# ============================================================================

set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE_NAME="stage-4-container-registry"
RESOURCE_GROUP="zd-rg-avis-dev-ase"
MONITORING_RG="pm-rg-avis-dev-ase"
LOCATION="australiaeast"
TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
PARAMS_FILE="${SCRIPT_DIR}/main.bicepparam"
DEPLOYMENT_NAME="${STAGE_NAME}-$(date +%Y%m%d-%H%M%S)"
OUTPUT_FILE="${SCRIPT_DIR}/stage-4-outputs.json"
DRY_RUN="${DRY_RUN:-false}"

# Stage 1 outputs file (for cross-stage references)
STAGE_1_OUTPUTS="${SCRIPT_DIR}/../stage-1-foundation/stage-1-outputs.json"

# Temporary files to clean up
PARAMS_OVERRIDE_FILE=""

# ============================================================================
# Color output helpers
# ============================================================================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }

# ============================================================================
# Error handling and cleanup
# ============================================================================
cleanup() {
    local exit_code=$?
    if [ -n "${PARAMS_OVERRIDE_FILE}" ] && [ -f "${PARAMS_OVERRIDE_FILE}" ]; then
        rm -f "${PARAMS_OVERRIDE_FILE}"
        log_info "Cleaned up temporary parameter override file."
    fi
    if [ ${exit_code} -ne 0 ]; then
        log_error "Stage 4 deployment failed with exit code ${exit_code}."
        log_error "Check Azure portal or run: az deployment group show --resource-group ${RESOURCE_GROUP} --name ${DEPLOYMENT_NAME}"
    fi
    exit ${exit_code}
}

trap cleanup EXIT ERR

# ============================================================================
# Step 1: Verify Azure CLI login
# ============================================================================
log_info "Step 1: Verifying Azure CLI authentication..."
if ! az account show &>/dev/null; then
    log_error "Not logged in to Azure CLI. Run 'az login' first."
    exit 1
fi

CURRENT_SUB=$(az account show --query "name" -o tsv)
CURRENT_SUB_ID=$(az account show --query "id" -o tsv)
log_info "Using Azure subscription: ${CURRENT_SUB} (${CURRENT_SUB_ID})"

# ============================================================================
# Step 2: Verify resource group exists (from Stage 1)
# ============================================================================
log_info "Step 2: Verifying resource group '${RESOURCE_GROUP}' exists..."
if ! az group show --name "${RESOURCE_GROUP}" &>/dev/null; then
    log_error "Resource group '${RESOURCE_GROUP}' not found. Deploy Stage 1 (Foundation) first."
    exit 1
fi
log_success "Resource group '${RESOURCE_GROUP}' found."

# ============================================================================
# Step 3: Resolve cross-stage references from Stage 1
# ============================================================================
log_info "Step 3: Resolving cross-stage references from Stage 1..."

MANAGED_IDENTITY_NAME=""
LOG_ANALYTICS_WORKSPACE_ID=""
FOUNDATION_RG_NAME="${RESOURCE_GROUP}"

# Try Stage 1 outputs file first
if [ -f "${STAGE_1_OUTPUTS}" ]; then
    log_info "Reading Stage 1 outputs from ${STAGE_1_OUTPUTS}..."
    MANAGED_IDENTITY_NAME=$(jq -r '.managedIdentityName.value // .managedIdentityName // empty' "${STAGE_1_OUTPUTS}" 2>/dev/null || true)
    LOG_ANALYTICS_WORKSPACE_ID=$(jq -r '.logAnalyticsWorkspaceId.value // .logAnalyticsWorkspaceId // empty' "${STAGE_1_OUTPUTS}" 2>/dev/null || true)
    FOUNDATION_RG_NAME=$(jq -r '.resourceGroupName.value // .resourceGroupName // empty' "${STAGE_1_OUTPUTS}" 2>/dev/null || true)
    FOUNDATION_RG_NAME="${FOUNDATION_RG_NAME:-${RESOURCE_GROUP}}"
else
    log_warn "Stage 1 outputs file not found at ${STAGE_1_OUTPUTS}. Attempting live Azure queries..."
fi

# Fallback: query Azure directly if not resolved from file
if [ -z "${MANAGED_IDENTITY_NAME}" ]; then
    log_info "Querying managed identity from resource group ${RESOURCE_GROUP}..."
    MANAGED_IDENTITY_NAME=$(az identity list \
        --resource-group "${RESOURCE_GROUP}" \
        --query "[?contains(name, 'id-avis')].name | [0]" -o tsv 2>/dev/null || true)
fi

if [ -z "${LOG_ANALYTICS_WORKSPACE_ID}" ]; then
    log_info "Querying Log Analytics workspace from resource group ${MONITORING_RG}..."
    LOG_ANALYTICS_WORKSPACE_ID=$(az monitor log-analytics workspace list \
        --resource-group "${MONITORING_RG}" \
        --query "[?contains(name, 'log-avis')].id | [0]" -o tsv 2>/dev/null || true)
fi

# Validate required values
if [ -z "${MANAGED_IDENTITY_NAME}" ]; then
    log_error "Could not resolve managed identity name. Ensure Stage 1 (Foundation) is deployed."
    log_error "Expected: user-assigned managed identity in resource group '${RESOURCE_GROUP}'."
    exit 1
fi

if [ -z "${LOG_ANALYTICS_WORKSPACE_ID}" ]; then
    log_warn "Could not resolve Log Analytics workspace ID. Diagnostic settings will be skipped."
    LOG_ANALYTICS_WORKSPACE_ID=""
fi

log_info "Resolved cross-stage parameters:"
log_info "  Foundation Resource Group:   ${FOUNDATION_RG_NAME}"
log_info "  Managed Identity Name:       ${MANAGED_IDENTITY_NAME}"
log_info "  Log Analytics Workspace ID:  ${LOG_ANALYTICS_WORKSPACE_ID:-<empty - diagnostics skipped>}"

# ============================================================================
# Step 4: Validate Bicep template syntax
# ============================================================================
log_info "Step 4: Validating Bicep template syntax..."
if ! az bicep build --file "${TEMPLATE_FILE}" --stdout > /dev/null 2>&1; then
    log_error "Bicep template compilation failed. Details:"
    az bicep build --file "${TEMPLATE_FILE}" 2>&1 || true
    exit 1
fi
log_success "Bicep template compiled successfully."

# ============================================================================
# Step 5: Build parameter override file
# ============================================================================
log_info "Step 5: Building parameter overrides..."

PARAMS_OVERRIDE_FILE=$(mktemp /tmp/stage4-params-XXXXXX.json)

cat > "${PARAMS_OVERRIDE_FILE}" <<PARAMS_EOF
{
  "\$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
  "contentVersion": "1.0.0.0",
  "parameters": {
    "location": {
      "value": "${LOCATION}"
    },
    "environment": {
      "value": "dev"
    },
    "project": {
      "value": "avis-prototype"
    },
    "projectShort": {
      "value": "avis"
    },
    "foundationResourceGroupName": {
      "value": "${FOUNDATION_RG_NAME}"
    },
    "managedIdentityName": {
      "value": "${MANAGED_IDENTITY_NAME}"
    },
    "logAnalyticsWorkspaceId": {
      "value": "${LOG_ANALYTICS_WORKSPACE_ID}"
    }
  }
}
PARAMS_EOF

log_success "Parameter override file created."

# ============================================================================
# Step 6: Run what-if analysis (or stop here for dry run)
# ============================================================================
log_info "Step 6: Running what-if analysis..."

az deployment group what-if \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${DEPLOYMENT_NAME}-whatif" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters @"${PARAMS_OVERRIDE_FILE}" \
    --no-pretty-print 2>&1 | head -100 || true

if [ "${DRY_RUN}" = "true" ]; then
    log_success "Dry run complete. No resources were modified."
    exit 0
fi

# ============================================================================
# Step 7: Deploy the Container Registry
# ============================================================================
log_info "Step 7: Deploying Container Registry to resource group '${RESOURCE_GROUP}'..."

az deployment group create \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${DEPLOYMENT_NAME}" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters @"${PARAMS_OVERRIDE_FILE}" \
    --verbose

log_success "Container Registry deployment completed."

# ============================================================================
# Step 8: Extract and persist outputs for downstream stages
# ============================================================================
log_info "Step 8: Extracting deployment outputs..."

DEPLOYMENT_OUTPUTS=$(az deployment group show \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${DEPLOYMENT_NAME}" \
    --query "properties.outputs" \
    -o json)

if [ -z "${DEPLOYMENT_OUTPUTS}" ] || [ "${DEPLOYMENT_OUTPUTS}" = "null" ]; then
    log_error "No outputs returned from deployment '${DEPLOYMENT_NAME}'."
    exit 1
fi

echo "${DEPLOYMENT_OUTPUTS}" > "${OUTPUT_FILE}"
log_success "Deployment outputs saved to ${OUTPUT_FILE}"

# ============================================================================
# Step 9: Verify deployment
# ============================================================================
log_info "Step 9: Verifying deployed resources..."

ACR_NAME=$(jq -r '.containerRegistryName.value // empty' "${OUTPUT_FILE}")
ACR_LOGIN_SERVER=$(jq -r '.containerRegistryLoginServer.value // empty' "${OUTPUT_FILE}")

if [ -n "${ACR_NAME}" ]; then
    log_info "Verifying Container Registry '${ACR_NAME}'..."

    # Verify registry exists and is accessible
    ACR_STATUS=$(az acr show --name "${ACR_NAME}" --query "provisioningState" -o tsv 2>/dev/null || echo "NOT_FOUND")
    if [ "${ACR_STATUS}" = "Succeeded" ]; then
        log_success "Container Registry '${ACR_NAME}' is healthy (status: ${ACR_STATUS})"
    else
        log_warn "Container Registry '${ACR_NAME}' status: ${ACR_STATUS}"
    fi

    # Verify admin is disabled
    ADMIN_ENABLED=$(az acr show --name "${ACR_NAME}" --query "adminUserEnabled" -o tsv 2>/dev/null || echo "unknown")
    if [ "${ADMIN_ENABLED}" = "false" ]; then
        log_success "Admin user is disabled (governance compliant)."
    else
        log_warn "Admin user is enabled — expected disabled for managed identity auth."
    fi

    # Verify SKU
    ACR_SKU=$(az acr show --name "${ACR_NAME}" --query "sku.name" -o tsv 2>/dev/null || echo "unknown")
    log_info "Registry SKU: ${ACR_SKU}"

    log_info "Login server: ${ACR_LOGIN_SERVER}"
else
    log_warn "Could not extract ACR name from outputs for verification."
fi

# Verify RBAC assignment exists
MI_PRINCIPAL_ID=$(jq -r '.managedIdentityPrincipalId.value // empty' "${OUTPUT_FILE}")
if [ -n "${MI_PRINCIPAL_ID}" ] && [ -n "${ACR_NAME}" ]; then
    ACR_ID=$(jq -r '.containerRegistryId.value // empty' "${OUTPUT_FILE}")
    ROLE_COUNT=$(az role assignment list \
        --assignee "${MI_PRINCIPAL_ID}" \
        --scope "${ACR_ID}" \
        --role "AcrPull" \
        --query "length(@)" -o tsv 2>/dev/null || echo "0")
    if [ "${ROLE_COUNT}" -gt 0 ]; then
        log_success "AcrPull role assignment verified for managed identity."
    else
        log_warn "AcrPull role assignment not found — Container Apps may fail to pull images."
    fi
fi

# ============================================================================
# Summary
# ============================================================================
echo ""
log_success "============================================"
log_success " Stage 4: Container Registry — Complete"
log_success "============================================"
log_info "Outputs file: ${OUTPUT_FILE}"
log_info ""
log_info "Key outputs:"
jq -r 'to_entries[] | "  \(.key): \(.value.value)"' "${OUTPUT_FILE}" 2>/dev/null || true
log_info ""
log_info "Next step: Deploy Stage 5 (Compute) using:"
log_info "  cd ../stage-5-compute && ./deploy.sh"
echo ""