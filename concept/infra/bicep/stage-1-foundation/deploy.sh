#!/bin/bash
# ============================================================================
# Stage 1: Foundation — Deployment Script
# Deploys resource groups, managed identity, monitoring, Key Vault, RBAC,
# and seeds the App Insights connection string into Key Vault.
#
# Prerequisites:
#   - Azure CLI installed and logged in
#   - DEPLOYER_PRINCIPAL_ID environment variable set (or auto-detected)
#   - Bicep CLI installed (bundled with Azure CLI >= 2.20)
#
# Usage:
#   ./deploy.sh                    # Full deployment
#   ./deploy.sh --dry-run          # What-if preview only
#   ./deploy.sh --destroy          # Delete resource groups
# ============================================================================
set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
PARAMS_FILE="${SCRIPT_DIR}/main.bicepparam"
DEPLOYMENT_LOCATION="southeastasia"
DEPLOYMENT_NAME="stage1-foundation-$(date +%Y%m%d-%H%M%S)"
OUTPUTS_FILE="${SCRIPT_DIR}/stage-1-outputs.json"
DRY_RUN=false
DESTROY=false

# ============================================================================
# Parse arguments
# ============================================================================
for arg in "$@"; do
  case $arg in
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    --destroy)
      DESTROY=true
      shift
      ;;
    *)
      echo "Unknown argument: $arg"
      echo "Usage: $0 [--dry-run] [--destroy]"
      exit 1
      ;;
  esac
done

# ============================================================================
# Error handling
# ============================================================================
cleanup() {
  local exit_code=$?
  if [ $exit_code -ne 0 ]; then
    echo ""
    echo "=========================================="
    echo "ERROR: Deployment failed with exit code ${exit_code}"
    echo "Deployment name: ${DEPLOYMENT_NAME}"
    echo "=========================================="
    echo ""
    echo "To debug, run:"
    echo "  az deployment sub show --name ${DEPLOYMENT_NAME} --query properties.error"
    echo ""
  fi
}
trap cleanup EXIT

# ============================================================================
# Preflight checks
# ============================================================================
echo "============================================"
echo "Stage 1: Foundation — Preflight Checks"
echo "============================================"

# Check Azure CLI login
echo "Checking Azure CLI login status..."
if ! az account show --output none 2>/dev/null; then
  echo "ERROR: Not logged into Azure CLI. Run 'az login' first."
  exit 1
fi

SUBSCRIPTION_NAME=$(az account show --query name --output tsv)
SUBSCRIPTION_ID=$(az account show --query id --output tsv)
echo "Subscription: ${SUBSCRIPTION_NAME} (${SUBSCRIPTION_ID})"

# Check Bicep CLI
echo "Checking Bicep CLI..."
if ! az bicep version --output none 2>/dev/null; then
  echo "Installing Bicep CLI..."
  az bicep install
fi
BICEP_VERSION=$(az bicep version --query tag --output tsv 2>/dev/null || echo "unknown")
echo "Bicep version: ${BICEP_VERSION}"

# Auto-detect deployer principal ID if not set
if [ -z "${DEPLOYER_PRINCIPAL_ID:-}" ]; then
  echo "DEPLOYER_PRINCIPAL_ID not set — auto-detecting from current Azure CLI session..."
  DEPLOYER_PRINCIPAL_ID=$(az ad signed-in-user show --query id --output tsv 2>/dev/null || true)
  if [ -z "${DEPLOYER_PRINCIPAL_ID}" ]; then
    echo "WARNING: Could not auto-detect deployer principal ID."
    echo "This may be a service principal login. Trying objectId from account..."
    DEPLOYER_PRINCIPAL_ID=$(az account show --query user.name --output tsv 2>/dev/null || true)
    if [ -z "${DEPLOYER_PRINCIPAL_ID}" ]; then
      echo "ERROR: Cannot determine deployer principal ID."
      echo "Set DEPLOYER_PRINCIPAL_ID environment variable manually."
      exit 1
    fi
  fi
  export DEPLOYER_PRINCIPAL_ID
  echo "Deployer principal ID: ${DEPLOYER_PRINCIPAL_ID}"
else
  echo "Deployer principal ID: ${DEPLOYER_PRINCIPAL_ID}"
fi

# Validate template
echo ""
echo "Validating Bicep template..."
az bicep build --file "${TEMPLATE_FILE}" --stdout > /dev/null
echo "Template validation passed."

# ============================================================================
# Destroy mode
# ============================================================================
if [ "$DESTROY" = true ]; then
  echo ""
  echo "============================================"
  echo "DESTROY MODE — Deleting resource groups"
  echo "============================================"
  echo ""
  echo "WARNING: This will delete ALL resources in:"
  echo "  - zd-rg-avis-dev-ase"
  echo "  - pm-rg-avis-dev-ase"
  echo ""
  read -r -p "Are you sure? Type 'yes' to confirm: " CONFIRM
  if [ "$CONFIRM" != "yes" ]; then
    echo "Aborted."
    exit 0
  fi

  echo "Deleting zd-rg-avis-dev-ase..."
  az group delete --name "zd-rg-avis-dev-ase" --yes --no-wait 2>/dev/null || echo "Resource group not found or already deleted."

  echo "Deleting pm-rg-avis-dev-ase..."
  az group delete --name "pm-rg-avis-dev-ase" --yes --no-wait 2>/dev/null || echo "Resource group not found or already deleted."

  echo ""
  echo "Resource group deletion initiated (async). Monitor in Azure Portal."
  exit 0
fi

# ============================================================================
# Deployment
# ============================================================================
echo ""
echo "============================================"
if [ "$DRY_RUN" = true ]; then
  echo "Stage 1: Foundation — What-If Preview"
else
  echo "Stage 1: Foundation — Deploying"
fi
echo "============================================"
echo "Deployment name: ${DEPLOYMENT_NAME}"
echo "Location:        ${DEPLOYMENT_LOCATION}"
echo "Template:        ${TEMPLATE_FILE}"
echo "Parameters:      ${PARAMS_FILE}"
echo ""

if [ "$DRY_RUN" = true ]; then
  az deployment sub what-if \
    --location "${DEPLOYMENT_LOCATION}" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters "${PARAMS_FILE}" \
    --name "${DEPLOYMENT_NAME}"

  echo ""
  echo "============================================"
  echo "What-if preview complete. No changes applied."
  echo "============================================"
  exit 0
fi

# Execute deployment
az deployment sub create \
  --location "${DEPLOYMENT_LOCATION}" \
  --template-file "${TEMPLATE_FILE}" \
  --parameters "${PARAMS_FILE}" \
  --name "${DEPLOYMENT_NAME}" \
  --verbose

echo ""
echo "============================================"
echo "Stage 1: Foundation — Capturing Outputs"
echo "============================================"

# Capture outputs to JSON for downstream stages
az deployment sub show \
  --name "${DEPLOYMENT_NAME}" \
  --query properties.outputs \
  --output json > "${OUTPUTS_FILE}"

echo "Outputs saved to: ${OUTPUTS_FILE}"

# ============================================================================
# Post-deployment verification
# ============================================================================
echo ""
echo "============================================"
echo "Stage 1: Foundation — Verification"
echo "============================================"

echo ""
echo "--- Resource Groups ---"
az group show --name "zd-rg-avis-dev-ase" --query "{name:name, location:location, provisioningState:properties.provisioningState}" --output table 2>/dev/null || echo "WARN: App resource group not found"
az group show --name "pm-rg-avis-dev-ase" --query "{name:name, location:location, provisioningState:properties.provisioningState}" --output table 2>/dev/null || echo "WARN: Monitoring resource group not found"

echo ""
echo "--- Managed Identity ---"
az identity show --name "zd-id-avis-dev-ase" --resource-group "zd-rg-avis-dev-ase" --query "{name:name, clientId:clientId, principalId:principalId}" --output table 2>/dev/null || echo "WARN: Managed identity not found"

echo ""
echo "--- Log Analytics Workspace ---"
az monitor log-analytics workspace show --workspace-name "pm-log-avis-dev-ase" --resource-group "pm-rg-avis-dev-ase" --query "{name:name, sku:sku.name, retentionDays:retentionInDays}" --output table 2>/dev/null || echo "WARN: Log Analytics workspace not found"

echo ""
echo "--- Application Insights ---"
az monitor app-insights component show --app "pm-appi-avis-dev-ase" --resource-group "pm-rg-avis-dev-ase" --query "{name:name, kind:kind, ingestionMode:ingestionMode}" --output table 2>/dev/null || echo "WARN: Application Insights not found"

echo ""
echo "--- Key Vault ---"
az keyvault show --name "zd-kv-avis-dev-ase" --query "{name:name, enableRbacAuthorization:properties.enableRbacAuthorization, softDeleteEnabled:properties.enableSoftDelete, purgeProtection:properties.enablePurgeProtection}" --output table 2>/dev/null || echo "WARN

---
**Governance warnings:**
- Possible credential/secret in output — use managed identity instead of connection strings or keys.