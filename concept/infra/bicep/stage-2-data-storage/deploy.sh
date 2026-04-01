#!/usr/bin/env bash
# ============================================================================
# Stage 2: Data Storage — Deployment Script
#
# Deploys Azure Cosmos DB (Serverless, NoSQL API) and Azure AI Search (Basic)
# into the application resource group created in Stage 1.
#
# Prerequisites:
#   - Azure CLI logged in (az login)
#   - Stage 1 outputs saved at ../outputs/stage-1-outputs.json
#   - jq installed (for JSON parsing)
#   - Bicep CLI available (bundled with Azure CLI)
#
# Usage:
#   ./deploy.sh              # Full deployment
#   ./deploy.sh --dry-run    # What-if preview only
#
# Environment variables (set by this script from Stage 1 outputs):
#   APP_RESOURCE_GROUP_NAME, LOG_ANALYTICS_WORKSPACE_ID,
#   MANAGED_IDENTITY_PRINCIPAL_ID, MANAGED_IDENTITY_NAME,
#   MANAGED_IDENTITY_RESOURCE_ID, KEY_VAULT_NAME,
#   MONITORING_RESOURCE_GROUP_NAME
# ============================================================================
set -euo pipefail

# ---------------------------------------------------------------------------
# Error handler with cleanup
# ---------------------------------------------------------------------------
cleanup() {
  local exit_code=$?
  if [[ $exit_code -ne 0 ]]; then
    echo ""
    echo "=========================================================="
    echo "ERROR: Stage 2 Data Storage deployment failed"
    echo "  Exit code: ${exit_code}"
    echo "  Failed at line: ${BASH_LINENO[0]:-unknown}"
    echo "=========================================================="
    echo ""
    echo "Troubleshooting steps:"
    echo "  1. Review the error message above for details"
    echo "  2. Verify Stage 1 outputs: cat ../outputs/stage-1-outputs.json"
    echo "  3. Verify Azure login: az account show"
    echo "  4. Check resource group: az group show --name \"\${APP_RESOURCE_GROUP_NAME:-unknown}\""
    echo "  5. List failed deployments:"
    echo "     az deployment group list --resource-group \"\${APP_RESOURCE_GROUP_NAME:-unknown}\" --filter \"provisioningState eq 'Failed'\" --output table"
    echo "  6. Show deployment error details:"
    echo "     az deployment group show --resource-group \"\${APP_RESOURCE_GROUP_NAME:-unknown}\" --name \"\${DEPLOYMENT_NAME:-unknown}\" --query 'properties.error' --output json"
  fi
  exit $exit_code
}
trap cleanup EXIT

# ---------------------------------------------------------------------------
# Parse command-line arguments
# ---------------------------------------------------------------------------
DRY_RUN="false"
for arg in "$@"; do
  case $arg in
    --dry-run)
      DRY_RUN="true"
      shift
      ;;
    --help|-h)
      echo "Usage: $0 [--dry-run]"
      echo ""
      echo "Options:"
      echo "  --dry-run    Run what-if preview without deploying"
      echo "  --help       Show this help message"
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $arg"
      echo "Usage: $0 [--dry-run]"
      exit 1
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUTS_DIR="${SCRIPT_DIR}/../outputs"
STAGE1_OUTPUTS="${OUTPUTS_DIR}/stage-1-outputs.json"
STAGE2_OUTPUTS="${OUTPUTS_DIR}/stage-2-outputs.json"

echo "============================================"
echo "Stage 2: Data Storage Deployment"
echo "============================================"
echo "  Mode: $(if [[ "$DRY_RUN" == "true" ]]; then echo 'What-if (dry run)'; else echo 'Deploy'; fi)"
echo "  Script dir: ${SCRIPT_DIR}"
echo "  Timestamp: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo ""

# ---------------------------------------------------------------------------
# Verify Azure CLI login
# ---------------------------------------------------------------------------
echo "==> Verifying Azure CLI login..."
if ! az account show --output none 2>/dev/null; then
  echo "ERROR: Not logged in to Azure CLI. Run 'az login' first."
  exit 1
fi
SUBSCRIPTION_NAME=$(az account show --query name --output tsv)
SUBSCRIPTION_ID=$(az account show --query id --output tsv)
echo "    Subscription: ${SUBSCRIPTION_NAME} (${SUBSCRIPTION_ID})"
echo ""

# ---------------------------------------------------------------------------
# Verify jq is installed
# ---------------------------------------------------------------------------
echo "==> Verifying required tools..."
if ! command -v jq &>/dev/null; then
  echo "ERROR: 'jq' is required but not installed."
  echo "  Install: brew install jq (macOS) or sudo apt-get install jq (Ubuntu)"
  exit 1
fi
echo "    jq: $(jq --version)"
echo "    az: $(az version --query '\"azure-cli\"' --output tsv)"
echo ""

# ---------------------------------------------------------------------------
# Load and validate Stage 1 outputs
# ---------------------------------------------------------------------------
if [[ ! -f "$STAGE1_OUTPUTS" ]]; then
  echo "ERROR: Stage 1 outputs not found at: ${STAGE1_OUTPUTS}"
  echo "       Deploy Stage 1 first, then ensure outputs are saved."
  echo "       Expected file: ../outputs/stage-1-outputs.json"
  exit 1
fi

echo "==> Loading Stage 1 outputs from ${STAGE1_OUTPUTS}..."

export APP_RESOURCE_GROUP_NAME
APP_RESOURCE_GROUP_NAME=$(jq -r '.appResourceGroupName' "$STAGE1_OUTPUTS")

export LOG_ANALYTICS_WORKSPACE_ID
LOG_ANALYTICS_WORKSPACE_ID=$(jq -r '.logAnalyticsWorkspaceId' "$STAGE1_OUTPUTS")

export MANAGED_IDENTITY_PRINCIPAL_ID
MANAGED_IDENTITY_PRINCIPAL_ID=$(jq -r '.managedIdentityPrincipalId' "$STAGE1_OUTPUTS")

export MANAGED_IDENTITY_NAME
MANAGED_IDENTITY_NAME=$(jq -r '.managedIdentityName' "$STAGE1_OUTPUTS")

export MANAGED_IDENTITY_RESOURCE_ID
MANAGED_IDENTITY_RESOURCE_ID=$(jq -r '.managedIdentityResourceId' "$STAGE1_OUTPUTS")

export KEY_VAULT_NAME
KEY_VAULT_NAME=$(jq -r '.keyVaultName' "$STAGE1_OUTPUTS")

export MONITORING_RESOURCE_GROUP_NAME
MONITORING_RESOURCE_GROUP_NAME=$(jq -r '.monitoringResourceGroupName' "$STAGE1_OUTPUTS")

# Validate no sentinel or null values leaked through
echo "==> Validating Stage 1 outputs..."
VALIDATION_FAILED="false"
for var_name in APP_RESOURCE_GROUP_NAME LOG_ANALYTICS_WORKSPACE_ID MANAGED_IDENTITY_PRINCIPAL_ID \
                MANAGED_IDENTITY_NAME MANAGED_IDENTITY_RESOURCE_ID KEY_VAULT_NAME \
                MONITORING_RESOURCE_GROUP_NAME; do
  val="${!var_name}"
  if [[ -z "$val" || "$val" == "null" || "$val" == "REQUIRED_FROM_STAGE_1" ]]; then
    echo "    FAIL: ${var_name} is missing or invalid: '${val}'"
    VALIDATION_FAILED="true"
  else
    echo "    OK: ${var_name}=${val}"
  fi
done

if [[ "$VALIDATION_FAILED" == "true" ]]; then
  echo ""
  echo "ERROR: One or more Stage 1 outputs are invalid."
  echo "       Re-run Stage 1 deployment and verify outputs are correct."
  exit 1
fi
echo ""

# ---------------------------------------------------------------------------
# Verify resource group exists
# ---------------------------------------------------------------------------
echo "==> Verifying resource group '${APP_RESOURCE_GROUP_NAME}' exists..."
if ! az group show --name "$APP_RESOURCE_GROUP_NAME" --output none 2>/dev/null; then
  echo "ERROR: Resource group '${APP_RESOURCE_GROUP_NAME}' does not exist."
  echo "       Deploy Stage 1 (Foundation) first."
  exit 1
fi