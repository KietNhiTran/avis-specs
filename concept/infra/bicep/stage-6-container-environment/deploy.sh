#!/bin/bash
# ============================================================================
# Stage 6: Container Apps Environment — Deployment Script
# Deploys the shared Container Apps managed environment for AVIS agents
# ============================================================================
set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE_NAME="stage-6-container-environment"
DEPLOYMENT_NAME="stage-6-cae-$(date +%Y%m%d-%H%M%S)"
TEMPLATE_FILE="${SCRIPT_DIR}/main.bicep"
PARAMS_FILE="${SCRIPT_DIR}/main.bicepparam"
OUTPUT_FILE="${SCRIPT_DIR}/stage-6-outputs.json"
STAGE1_OUTPUTS="${SCRIPT_DIR}/../stage-1-foundation/stage-1-outputs.json"
DRY_RUN="${DRY_RUN:-false}"

# ============================================================================
# Cleanup / Error Handling
# ============================================================================
cleanup() {
    local exit_code=$?
    if [ ${exit_code} -ne 0 ]; then
        echo ""
        echo "============================================"
        echo "ERROR: ${STAGE_NAME} deployment failed (exit code: ${exit_code})"
        echo "Deployment name: ${DEPLOYMENT_NAME}"
        echo "Check deployment logs with:"
        echo "  az deployment group show --resource-group \${APP_RG} --name ${DEPLOYMENT_NAME}"
        echo "============================================"
    fi
    exit ${exit_code}
}
trap cleanup EXIT

# ============================================================================
# Helper: Extract value from JSON outputs file
# Supports both Bicep output format { "key": { "value": "..." } }
# and flat format { "key": "..." }
# ============================================================================
extract_output() {
    local file="$1"
    local key="$2"
    local value

    # Try Bicep nested format first: .key.value
    value=$(jq -r ".${key}.value // empty" "${file}" 2>/dev/null)
    if [ -n "${value}" ] && [ "${value}" != "null" ]; then
        echo "${value}"
        return 0
    fi

    # Fall back to flat format: .key
    value=$(jq -r ".${key} // empty" "${file}" 2>/dev/null)
    if [ -n "${value}" ] && [ "${value}" != "null" ]; then
        echo "${value}"
        return 0
    fi

    echo ""
    return 1
}

# ============================================================================
# Pre-flight Checks
# ============================================================================
echo "============================================"
echo "Stage 6: Container Apps Environment"
echo "============================================"
echo ""

# 1. Check Azure CLI login
echo "[1/7] Checking Azure CLI login..."
if ! az account show &>/dev/null; then
    echo "ERROR: Not logged into Azure CLI. Run 'az login' first."
    exit 1
fi
SUBSCRIPTION_NAME=$(az account show --query name -o tsv)
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
echo "  Subscription: ${SUBSCRIPTION_NAME} (${SUBSCRIPTION_ID})"

# 2. Check Bicep CLI
echo "[2/7] Checking Bicep CLI..."
if ! az bicep version &>/dev/null; then
    echo "  Installing Bicep CLI..."
    az bicep install
fi
BICEP_VERSION=$(az bicep version --only-show-errors 2>&1 | head -1)
echo "  Bicep: ${BICEP_VERSION}"

# 3. Check jq
echo "[3/7] Checking jq..."
if ! command -v jq &>/dev/null; then
    echo "ERROR: jq is required but not installed."
    exit 1
fi
echo "  jq: $(jq --version)"

# 4. Load Stage 1 outputs
echo "[4/7] Loading Stage 1 outputs..."
if [ ! -f "${STAGE1_OUTPUTS}" ]; then
    echo "ERROR: Stage 1 outputs not found at: ${STAGE1_OUTPUTS}"
    echo "  Run Stage 1 (Foundation) deployment first."
    exit 1
fi
echo "  Found: ${STAGE1_OUTPUTS}"

APP_RG=$(extract_output "${STAGE1_OUTPUTS}" "applicationResourceGroupName")
MONITORING_RG=$(extract_output "${STAGE1_OUTPUTS}" "monitoringResourceGroupName")
LOG_ANALYTICS_NAME=$(extract_output "${STAGE1_OUTPUTS}" "logAnalyticsWorkspaceName")

if [ -z "${APP_RG}" ]; then
    echo "ERROR: Could not extract 'applicationResourceGroupName' from Stage 1 outputs."
    exit 1
fi
if [ -z "${MONITORING_RG}" ]; then
    echo "ERROR: Could not extract 'monitoringResourceGroupName' from Stage 1 outputs."
    exit 1
fi
if [ -z "${LOG_ANALYTICS_NAME}" ]; then
    echo "ERROR: Could not extract 'logAnalyticsWorkspaceName' from Stage 1 outputs."
    exit 1
fi

echo "  Application RG:    ${APP_RG}"
echo "  Monitoring RG:     ${MONITORING_RG}"
echo "  Log Analytics:     ${LOG_ANALYTICS_NAME}"

# 5. Verify application resource group exists
echo "[5/7] Verifying application resource group..."
if ! az group show --name "${APP_RG}" &>/dev/null; then
    echo "ERROR: Application resource group '${APP_RG}' does not exist."
    echo "  Run Stage 1 (Foundation) deployment first."
    exit 1
fi
echo "  Resource group '${APP_RG}' exists."

# 6. Verify monitoring resource group exists
echo "[6/7] Verifying monitoring resource group..."
if ! az group show --name "${MONITORING_RG}" &>/dev/null; then
    echo "ERROR: Monitoring resource group '${MONITORING_RG}' does not exist."
    echo "  Run Stage 1 (Foundation) deployment first."
    exit 1
fi
echo "  Resource group '${MONITORING_RG}' exists."

# 7. Verify Log Analytics workspace exists
echo "[7/7] Verifying Log Analytics workspace..."
if ! az monitor log-analytics workspace show \
    --resource-group "${MONITORING_RG}" \
    --workspace-name "${LOG_ANALYTICS_NAME}" &>/dev/null; then
    echo "ERROR: Log Analytics workspace '${LOG_ANALYTICS_NAME}' not found in '${MONITORING_RG}'."
    echo "  Run Stage 1 (Foundation) deployment first."
    exit 1
fi
echo "  Log Analytics workspace '${LOG_ANALYTICS_NAME}' exists."

# ============================================================================
# Validate Bicep Template
# ============================================================================
echo ""
echo "============================================"
echo "Validating Bicep template..."
echo "============================================"

az bicep build --file "${TEMPLATE_FILE}" --stdout > /dev/null
echo "  Template syntax is valid."

az deployment group validate \
    --resource-group "${APP_RG}" \
    --template-file "${TEMPLATE_FILE}" \
    --parameters "${PARAMS_FILE}" \
    --parameters \
        applicationResourceGroupName="${APP_RG}" \
        monitoringResourceGroupName="${MONITORING_RG}" \
        logAnalyticsWorkspaceName="${LOG_ANALYTICS_NAME}" \
    --name "validate-${DEPLOYMENT_NAME}" \
    --no-prompt \
    -o none
echo "  Template validation passed."

# ============================================================================
# Deploy or What-If
# ============================================================================
echo ""
if [ "${DRY_RUN}" = "true" ]; then
    echo "============================================"
    echo "DRY RUN: Running what-if analysis..."
    echo "============================================"

    az deployment group what-if \
        --resource-group "${APP_RG}" \
        --template-file "${TEMPLATE_FILE}" \
        --parameters "${PARAMS_FILE}" \
        --parameters \
            applicationResourceGroupName="${APP_RG}" \
            monitoringResourceGroupName="${MONITORING_RG}" \
            logAnalyticsWorkspaceName="${LOG_ANALYTICS_NAME}" \
        --name "${DEPLOYMENT_NAME}"

    echo ""
    echo "============================================"
    echo "DRY RUN complete. No resources were modified."
    echo "============================================"
else
    echo "============================================"
    echo "Deploying Container Apps Environment..."
    echo "  Deployment: ${DEPLOYMENT_NAME}"
    echo "  Resource Group: ${APP_RG}"
    echo "============================================"
    echo ""
    echo "NOTE: Container Apps Environment provisioning typically takes 2-5 minutes."
    echo ""

    az deployment group create \
        --resource-group "${APP_RG}" \
        --template-file "${TEMPLATE_FILE}" \
        --parameters "${PARAMS_FILE}" \
        --parameters \
            applicationResourceGroupName="${APP_RG}" \
            monitoringResourceGroupName="${MONITORING_RG}" \
            logAnalyticsWorkspaceName="${LOG_ANALYTICS_NAME}" \
        --name "${DEPLOYMENT_NAME}" \
        --no-prompt \
        --verbose

    echo ""
    echo "============================================"
    echo "Capturing deployment outputs..."
    echo "============================================"

    az deployment group show \
        --resource-group "${APP_RG}" \
        --name "${DEPLOYMENT_NAME}" \
        --query properties.outputs \
        -o json > "${OUTPUT_FILE}"

    echo "  Outputs saved to: ${OUTPUT_FILE}"
    echo ""
    echo "  Outputs:"
    jq -r 'to_entries[] | "    \(.key): \(.value.value)"' "${OUTPUT_FILE}"

    # ========================================================================
    # Post-Deployment Verification
    # ========================================================================
    echo ""
    echo "============================================"
    echo "Post-deployment verification..."
    echo "============================================"

    CAE_NAME=$(extract_output "${OUTPUT_FILE}" "containerAppsEnvironmentName")

    if [ -z "${CAE_NAME}" ]; then
        echo "WARNING: Could not extract Container Apps Environment name from outputs."
        echo "  Skipping verification. Check outputs file: ${OUTPUT_FILE}"
    else
        echo "  Verifying Container Apps Environment: ${CAE_NAME}"

        PROVISIONING_STATE=$(az containerapp env show \
            --name "${CAE_NAME}" \
            --resource-group "${APP_RG}" \
            --query "properties.provisioningState" \
            -o tsv 2>/dev/null || echo "Unknown")

        echo "  Provisioning State: ${PROVISIONING_STATE}"

        if [ "${PROVISIONING_STATE}" != "Succeeded" ]; then
            echo "WARNING: Container Apps Environment provisioning state is '${PROVISIONING_STATE}', expected 'Succeeded'."
            echo "  The environment may still be provisioning. Check status with:"
            echo "    az containerapp env show --name ${CAE_NAME} --resource-group ${APP_RG}"
        else
            echo "  Container Apps Environment provisioned successfully."
        fi

        # Show environment details
        echo ""
        echo "  Environment Details:"
        az containerapp env show \
            --name "${CAE_NAME}" \
            --resource-group "${APP_RG}" \
            --query "{name:name, location:location, provisioningState:properties.provisioningState, defaultDomain:properties.defaultDomain, staticIp:properties.staticIp}" \
            -o table 2>/dev/null || echo "  Could not retrieve environment details."
    fi

    echo ""
    echo "============================================"
    echo "Stage 6: Container Apps Environment — COMPLETE"
    echo "============================================"
    echo ""
    echo "  Deployment:    ${DEPLOYMENT_NAME}"
    echo "  Resource Group: ${APP_RG}"
    echo "  Outputs File:  ${OUTPUT_FILE}"
    echo ""
    echo "  Next: Deploy Stage 7 (Container Apps)"
    echo "============================================"
fi