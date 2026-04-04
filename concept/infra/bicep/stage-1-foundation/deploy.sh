#!/usr/bin/env bash
# ============================================================================
# Stage 1: Foundation — Deployment Script
# ============================================================================
# Deploys the AVIS Asia prototype foundation infrastructure:
#   - Resource Groups (zd + pm zones in Southeast Asia, auxiliary in Australia East)
#   - User-Assigned Managed Identities (deployment + ACR pull)
#   - Log Analytics Workspace + Application Insights
#   - Key Vault with RBAC role assignments
#   - Storage Account for RAG document ingestion (with diagnostic logging)
#
# Prerequisites:
#   - Azure CLI installed and logged in (az login)
#   - Subscription selected (az account set --subscription <id>)
#   - DEPLOYER_PRINCIPAL_ID env var set (or auto-detected from signed-in user)
#
# Usage:
#   ./deploy.sh              # Full deployment
#   ./deploy.sh --dry-run    # What-if preview only
#   ./deploy.sh --help       # Show usage
#
# Environment Variables:
#   DEPLOYER_PRINCIPAL_ID    Object ID of deployer (auto-resolved if not set)
#   DEPLOYER_PRINCIPAL_TYPE  User or ServicePrincipal (default: User)
# ============================================================================
set -euo pipefail

# ============================================================================
# Constants
# ============================================================================
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly STAGE_NAME="stage-1-foundation"
readonly TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
readonly PARAMS_FILE="${SCRIPT_DIR}/main.bicepparam"
readonly OUTPUT_FILE="${SCRIPT_DIR}/stage-1-outputs.json"
readonly DEPLOYMENT_LOCATION="southeastasia"
DRY_RUN="false"

# ============================================================================
# Usage
# ============================================================================
usage() {
  echo "Usage: $0 [--dry-run] [--help]"
  echo ""
  echo "Options:"
  echo "  --dry-run    Run what-if preview without deploying"
  echo "  --help       Show this help message"
  echo ""
  echo "Environment Variables:"
  echo "  DEPLOYER_PRINCIPAL_ID    Object ID of the deployer (auto-detected if not set)"
  echo "  DEPLOYER_PRINCIPAL_TYPE  Principal type: User or ServicePrincipal (default: User)"
}

# ============================================================================
# Argument parsing
# ============================================================================
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN="true"
      shift
      ;;
    --help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1"
      usage
      exit 1
      ;;
  esac
done

# ============================================================================
# Error handling
# ============================================================================
cleanup() {
  local exit_code=$?
  if [[ ${exit_code} -ne 0 ]]; then
    echo ""
    echo "============================================================"
    echo "ERROR: ${STAGE_NAME} deployment failed (exit code: ${exit_code})"
    echo "  Failed at line: ${BASH_LINENO[0]:-unknown}"
    echo "  Template: ${TEMPLATE_FILE}"
    echo "  Check Azure portal Activity Log for deployment details."
    echo "============================================================"
  fi
  exit "${exit_code}"
}
trap cleanup EXIT

# ============================================================================
# Pre-flight checks
# ============================================================================
echo "============================================================"
echo "${STAGE_NAME}: Pre-flight checks"
echo "============================================================"

# 1. Verify Azure CLI is installed
if ! command -v az &>/dev/null; then
  echo "ERROR: Azure CLI (az) is not installed."
  echo "  Install from: https://aka.ms/install-azure-cli"
  exit 1
fi
echo "  Azure CLI: $(az version --query '\"azure-cli\"' -o tsv)"

# 2. Verify Azure CLI login
if ! az account show &>/dev/null; then
  echo "ERROR: Not logged in to Azure CLI. Run 'az login' first."
  exit 1
fi

SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
SUBSCRIPTION_NAME="$(az account show --query name -o tsv)"
echo "  Subscription: ${SUBSCRIPTION_NAME} (${SUBSCRIPTION_ID})"

# 3. Verify jq is installed (needed for output parsing)
if ! command -v jq &>/dev/null; then
  echo "ERROR: jq is not installed. Install jq for JSON output parsing."
  exit 1
fi

# 4. Verify Bicep CLI
if ! az bicep version &>/dev/null 2>&1; then
  echo "INFO: Installing Bicep CLI..."
  az bicep install
fi
echo "  Bicep: $(az bicep version 2>&1 | head -1)"

# 5. Resolve deployer principal ID
if [[ -z "${DEPLOYER_PRINCIPAL_ID:-}" ]]; then
  echo "  DEPLOYER_PRINCIPAL_ID not set — resolving from signed-in user..."
  DEPLOYER_PRINCIPAL_ID="$(az ad signed-in-user show --query id -o tsv 2>/dev/null || true)"
  if [[ -n "${DEPLOYER_PRINCIPAL_ID}" ]]; then
    # Signed-in user detected — set type to User unless overridden
    DEPLOYER_PRINCIPAL_TYPE="${DEPLOYER_PRINCIPAL_TYPE:-User}"
    export DEPLOYER_PRINCIPAL_ID
  else
    # Not a user login — try service principal (OIDC / client-credentials)
    echo "  Signed-in user not available — attempting service principal detection..."
    SP_APP_ID="$(az account show --query user.name -o tsv 2>/dev/null || true)"
    if [[ -n "${SP_APP_ID}" && "${SP_APP_ID}" != "null" ]]; then
      # Resolve the SP (enterprise-app) object ID from the client/app ID.
      # IMPORTANT: Do NOT use `az ad app show` — that returns the Application
      # object ID which is rejected by role assignments with
      # "PrincipalTypeNotSupported".
      DEPLOYER_PRINCIPAL_ID="$(az ad sp show --id "${SP_APP_ID}" --query id -o tsv 2>/dev/null || true)"
    fi
    if [[ -z "${DEPLOYER_PRINCIPAL_ID}" ]]; then
      echo "ERROR: Could not resolve deployer principal ID."
      echo "  Set DEPLOYER_PRINCIPAL_ID environment variable manually:"
      echo "    For users:              export DEPLOYER_PRINCIPAL_ID=\$(az ad signed-in-user show --query id -o tsv)"
      echo "    For service principals: export DEPLOYER_PRINCIPAL_ID=\$(az ad sp show --id <CLIENT_ID> --query id -o tsv)"
      exit 1
    fi
    DEPLOYER_PRINCIPAL_TYPE="${DEPLOYER_PRINCIPAL_TYPE:-ServicePrincipal}"
    export DEPLOYER_PRINCIPAL_ID
  fi
fi
echo "  Deployer Principal ID: ${DEPLOYER_PRINCIPAL_ID}"

# Default to 'User' when principal ID was provided externally without a type.
# When auto-detected above, the type is already set (User or ServicePrincipal).
DEPLOYER_PRINCIPAL_TYPE="${DEPLOYER_PRINCIPAL_TYPE:-User}"
export DEPLOYER_PRINCIPAL_TYPE
echo "  Deployer Principal Type: ${DEPLOYER_PRINCIPAL_TYPE}"

# 6. Validate template syntax
echo "  Validating Bicep template..."
if ! az bicep build --file "${TEMPLATE_FILE}" --stdout > /dev/null 2>&1; then
  echo "ERROR: Bicep template validation failed."
  az bicep build --file "${TEMPLATE_FILE}"
  exit 1
fi
echo "  Template validation: PASSED"

echo ""

# ============================================================================
# Deployment
# ============================================================================
DEPLOYMENT_NAME="${STAGE_NAME}-$(date +%Y%m%d-%H%M%S)"

if [[ "${DRY_RUN}" == "true" ]]; then
  echo "============================================================"
  echo "${STAGE_NAME}: What-If Preview (dry run)"
  echo "  Deployment name: ${DEPLOYMENT_NAME}"
  echo "============================================================"
  echo ""

  az deployment sub what-if \
    --name "${DEPLOYMENT_NAME}" \
    --location "${DEPLOYMENT_LOCATION}" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters "${PARAMS_FILE}" \
    --parameters deployerPrincipalId="${DEPLOYER_PRINCIPAL_ID}" \
    --parameters deployerPrincipalType="${DEPLOYER_PRINCIPAL_TYPE}"

  echo ""
  echo "============================================================"
  echo "${STAGE_NAME}: What-If complete. No resources were modified."
  echo "  Re-run without --dry-run to deploy."
  echo "============================================================"
  exit 0
fi

echo "============================================================"
echo "${STAGE_NAME}: Deploying"
echo "  Deployment name: ${DEPLOYMENT_NAME}"
echo "  Location: ${DEPLOYMENT_LOCATION}"
echo "============================================================"
echo ""

az deployment sub create \
  --name "${DEPLOYMENT_NAME}" \
  --location "${DEPLOYMENT_LOCATION}" \
  --template-file "${TEMPLATE_FILE}" \
  --parameters "${PARAMS_FILE}" \
  --parameters deployerPrincipalId="${DEPLOYER_PRINCIPAL_ID}" \
  --parameters deployerPrincipalType="${DEPLOYER_PRINCIPAL_TYPE}" \
  --output table

echo ""

# ============================================================================
# Export outputs for downstream stages
# ============================================================================
echo "============================================================"
echo "${STAGE_NAME}: Exporting outputs"
echo "============================================================"

az deployment sub show \
  --name "${DEPLOYMENT_NAME}" \
  --query 'properties.outputs' \
  -o json > "${OUTPUT_FILE}"

echo "  Outputs written to: ${OUTPUT_FILE}"
echo ""

# ============================================================================
# Post-deployment verification
# ============================================================================
echo "============================================================"
echo "${STAGE_NAME}: Post-deployment verification"
echo "============================================================"

# Extract values from outputs
ZD_RG="$(jq -r '.zdResourceGroupName.value' "${OUTPUT_FILE}")"
PM_RG="$(jq -r '.pmResourceGroupName.value' "${OUTPUT_FILE}")"
KV_NAME="$(jq -r '.keyVaultName.value' "${OUTPUT_FILE}")"
LOG_NAME="$(jq -r '.logAnalyticsWorkspaceName.value' "${OUTPUT_FILE}")"
DEPLOY_ID_NAME="$(jq -r '.deploymentIdentityName.value' "${OUTPUT_FILE}")"
ACRPULL_ID_NAME="$(jq -r '.acrPullIdentityName.value' "${OUTPUT_FILE}")"
APPI_NAME="$(jq -r '.appInsightsName.value' "${OUTPUT_FILE}")"
AUE_RG="$(jq -r '.aueResourceGroupName.value' "${OUTPUT_FILE}")"
STORAGE_NAME="$(jq -r '.storageAccountName.value' "${OUTPUT_FILE}")"

# Verify resource groups
echo "  Checking resource group: ${ZD_RG}..."
ZD_RG_STATE="$(az group show --name "${ZD_RG}" --query 'properties.provisioningState' -o tsv)"
echo "    State: ${ZD_RG_STATE}"

echo "  Checking resource group: ${PM_RG}..."
PM_RG_STATE="$(az group show --name "${PM_RG}" --query 'properties.provisioningState' -o tsv)"
echo "    State: ${PM_RG_STATE}"

echo "  Checking resource group: ${AUE_RG}..."
AUE_RG_STATE="$(az group show --name "${AUE_RG}" --query 'properties.provisioningState' -o tsv)"
echo "    State: ${AUE_RG_STATE}"

# Verify Key Vault RBAC mode
echo "  Checking Key Vault: ${KV_NAME}..."
KV_RBAC="$(az keyvault show --name "${KV_NAME}" --resource-group "${ZD_RG}" --query 'properties.enableRbacAuthorization' -o tsv)"
echo "    RBAC Authorization: ${KV_RBAC}"

# Verify Storage Account
echo "  Checking Storage Account: ${STORAGE_NAME}..."
STORAGE_TLS="$(az storage account show --name "${STORAGE_NAME}" --resource-group "${ZD_RG}" --query 'minimumTlsVersion' -o tsv)"
echo "    Min TLS Version: ${STORAGE_TLS}"

echo ""
echo "============================================================"
echo "${STAGE_NAME}: Deployment complete"
echo "============================================================"
echo ""
echo "  Outputs file: ${OUTPUT_FILE}"
echo "  Resource Groups: ${ZD_RG}, ${PM_RG}, ${AUE_RG}"
echo "  Key Vault: ${KV_NAME}"
echo "  Storage Account: ${STORAGE_NAME}"
echo "  Log Analytics: ${LOG_NAME}"
echo "  App Insights: ${APPI_NAME}"
echo "  Deployment Identity: ${DEPLOY_ID_NAME}"
echo "  ACR Pull Identity: ${ACRPULL_ID_NAME}"
echo ""
echo "  Next: Run stage-2 deployment (Storage RBAC and extended diagnostics)"
echo ""
