#!/usr/bin/env bash
# ============================================================================
# Stage 3: AI Services — Deployment Script
# ============================================================================
# Deploys the AVIS Asia prototype AI Services infrastructure:
#   - Azure OpenAI (Model Router + text-embedding deployments)
#   - Azure AI Speech (vi-VN STT/TTS/Speaker Verification)
#   - Key Vault secret for AI Speech subscription key
#   - RBAC role assignments for managed identities
#
# Prerequisites:
#   - Azure CLI installed and logged in (az login)
#   - Subscription selected (az account set --subscription <id>)
#   - Stage 1 (Foundation) must be deployed first
#
# Usage:
#   ./deploy.sh              # Full deployment
#   ./deploy.sh --dry-run    # What-if preview only
#   ./deploy.sh --help       # Show usage
# ============================================================================
set -euo pipefail

# ============================================================================
# Constants
# ============================================================================
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly STAGE_NAME="stage-3-ai-services"
readonly TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
readonly PARAMS_FILE="${SCRIPT_DIR}/main.bicepparam"
readonly OUTPUT_FILE="${SCRIPT_DIR}/stage-3-outputs.json"
readonly RESOURCE_GROUP="zd-rg-avis-dev-sea"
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
  echo "Prerequisites:"
  echo "  - Stage 1 (Foundation) must be deployed"
  echo "  - Resource group '${RESOURCE_GROUP}' must exist"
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
# Colored logging
# ============================================================================
log_info() {
  echo -e "\033[0;36m[INFO]\033[0m $*"
}

log_ok() {
  echo -e "\033[0;32m[OK]\033[0m $*"
}

log_warn() {
  echo -e "\033[0;33m[WARN]\033[0m $*"
}

log_error() {
  echo -e "\033[0;31m[ERROR]\033[0m $*"
}

# ============================================================================
# Pre-flight checks
# ============================================================================
echo "============================================================"
echo "${STAGE_NAME}: Pre-flight checks"
echo "============================================================"

# 1. Verify Azure CLI is installed
if ! command -v az &>/dev/null; then
  log_error "Azure CLI (az) not found in PATH"
  echo "  Install from: https://docs.microsoft.com/cli/azure/install-azure-cli"
  exit 1
fi
log_ok "Azure CLI: $(az version --query '\"azure-cli\"' -o tsv)"

# 2. Verify logged in to Azure
if ! az account show &>/dev/null; then
  log_error "Not logged in to Azure"
  echo "  Run: az login"
  exit 1
fi
log_ok "Azure login: $(az account show --query 'user.name' -o tsv)"

# 3. Verify subscription context
SUBSCRIPTION_NAME="$(az account show --query 'name' -o tsv)"
SUBSCRIPTION_ID="$(az account show --query 'id' -o tsv)"
log_ok "Subscription: ${SUBSCRIPTION_NAME} (${SUBSCRIPTION_ID})"

# 4. Verify jq is installed (for JSON parsing)
if ! command -v jq &>/dev/null; then
  log_error "jq not found in PATH — required for JSON parsing"
  echo "  Install from: https://stedolan.github.io/jq/download/"
  exit 1
fi
log_ok "jq: $(jq --version)"

# 5. Verify Bicep CLI is available
if ! az bicep version &>/dev/null; then
  log_error "Bicep CLI not available"
  echo "  Install: az bicep install"
  exit 1
fi
log_ok "Bicep: $(az bicep version)"

# 6. Verify template files exist
if [[ ! -f "${TEMPLATE_FILE}" ]]; then
  log_error "Template file not found: ${TEMPLATE_FILE}"
  exit 1
fi
log_ok "Template file: ${TEMPLATE_FILE}"

if [[ ! -f "${PARAMS_FILE}" ]]; then
  log_error "Parameters file not found: ${PARAMS_FILE}"
  exit 1
fi
log_ok "Parameters file: ${PARAMS_FILE}"

# 7. Verify resource group exists (from Stage 1)
if ! az group show --name "${RESOURCE_GROUP}" &>/dev/null; then
  log_error "Resource group '${RESOURCE_GROUP}' not found"
  echo "  Stage 1 (Foundation) must be deployed first"
  echo "  Run: cd ../stage-1-foundation && ./deploy.sh"
  exit 1
fi
log_ok "Resource group: ${RESOURCE_GROUP} exists"

# ============================================================================
# Validate Bicep template
# ============================================================================
echo ""
echo "============================================================"
echo "${STAGE_NAME}: Validating Bicep template"
echo "============================================================"
log_info "Running: az bicep build --file ${TEMPLATE_FILE}"

if ! az bicep build --file "${TEMPLATE_FILE}"; then
  log_error "Bicep template validation failed"
  echo "  Fix syntax errors in ${TEMPLATE_FILE} and re-run"
  exit 1
fi
log_ok "Bicep template is valid"

# ============================================================================
# What-if preview (if --dry-run)
# ============================================================================
if [[ "${DRY_RUN}" == "true" ]]; then
  echo ""
  echo "============================================================"
  echo "${STAGE_NAME}: What-if preview (dry run)"
  echo "============================================================"
  log_info "Running: az deployment group what-if"
  az deployment group what-if \
    --resource-group "${RESOURCE_GROUP}" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters "${PARAMS_FILE}"

  log_ok "Dry run completed — no resources were deployed"
  exit 0
fi

# ============================================================================
# Deploy
# ============================================================================
echo ""
echo "============================================================"
echo "${STAGE_NAME}: Deploying to resource group ${RESOURCE_GROUP}"
echo "============================================================"
DEPLOYMENT_NAME="${STAGE_NAME}-$(date +%Y%m%d-%H%M%S)"
log_info "Deployment name: ${DEPLOYMENT_NAME}"

az deployment group create \
  --name "${DEPLOYMENT_NAME}" \
  --resource-group "${RESOURCE_GROUP}" \
  --template-file "${TEMPLATE_FILE}" \
  --parameters "${PARAMS_FILE}" \
  --output json \
  > "${OUTPUT_FILE}"

# ============================================================================
# Post-deployment validation
# ============================================================================
echo ""
echo "============================================================"
echo "${STAGE_NAME}: Post-deployment validation"
echo "============================================================"

# Extract outputs
OPENAI_NAME="$(jq -r '.properties.outputs.openaiAccountName.value' "${OUTPUT_FILE}")"
SPEECH_NAME="$(jq -r '.properties.outputs.speechAccountName.value' "${OUTPUT_FILE}")"
MODEL_ROUTER_DEPLOYMENT="$(jq -r '.properties.outputs.modelRouterDeploymentName.value' "${OUTPUT_FILE}")"
EMBEDDING_DEPLOYMENT="$(jq -r '.properties.outputs.embeddingDeploymentName.value' "${OUTPUT_FILE}")"
SPEECH_SECRET_NAME="$(jq -r '.properties.outputs.speechSecretName.value' "${OUTPUT_FILE}")"

log_ok "Azure OpenAI: ${OPENAI_NAME}"
log_ok "  - Model Router deployment: ${MODEL_ROUTER_DEPLOYMENT}"
log_ok "  - Embedding deployment: ${EMBEDDING_DEPLOYMENT}"
log_ok "Azure AI Speech: ${SPEECH_NAME}"
log_ok "Speech key secret: ${SPEECH_SECRET_NAME}"

# Verify resources exist
log_info "Verifying Azure OpenAI account exists..."
if az cognitiveservices account show --name "${OPENAI_NAME}" --resource-group "${RESOURCE_GROUP}" &>/dev/null; then
  log_ok "Azure OpenAI account confirmed"
else
  log_warn "Azure OpenAI account not found (may still be provisioning)"
fi

log_info "Verifying Azure AI Speech account exists..."
if az cognitiveservices account show --name "${SPEECH_NAME}" --resource-group "${RESOURCE_GROUP}" &>/dev/null; then
  log_ok "Azure AI Speech account confirmed"
else
  log_warn "Azure AI Speech account not found (may still be provisioning)"
fi

# ============================================================================
# Summary
# ============================================================================
echo ""
echo "============================================================"
echo "${STAGE_NAME}: Deployment complete"
echo "============================================================"
log_ok "Deployment name: ${DEPLOYMENT_NAME}"
log_ok "Outputs saved to: ${OUTPUT_FILE}"
echo ""
echo "Next steps:"
echo "  1. Deploy Stage 4 (Compute Layer) to create Container Apps"
echo "  2. Update Stage 3 parameters with Container App principal IDs"
echo "  3. Re-run Stage 3 deployment to assign RBAC roles"
echo ""
echo "To view deployment outputs:"
echo "  cat ${OUTPUT_FILE} | jq '.properties.outputs'"
echo "============================================================"
