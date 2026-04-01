#!/usr/bin/env bash
set -euo pipefail

###############################################################################
# Stage 9: AI Search Index Schema Deployment
#
# Creates/updates the rice-knowledge index on the Azure AI Search service
# deployed in Stage 2. Uses managed identity (Azure) or az login (local).
#
# Prerequisites:
#   - Azure CLI logged in
#   - Python 3.10+
#   - Stage 2 deployed (AI Search service exists)
#   - Identity with 'Search Service Contributor' role on the search service
###############################################################################

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE_NAME="ai-search-index"
OUTPUT_FILE="${SCRIPT_DIR}/stage-outputs.json"

# --------------------------------------------------------------------------- #
# Error handling
# --------------------------------------------------------------------------- #
cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        echo "[ERROR] $(date -u +%Y-%m-%dT%H:%M:%SZ) Stage '${STAGE_NAME}' failed with exit code ${exit_code}" >&2
        # Write failure output
        cat > "${OUTPUT_FILE}" <<FAIL_EOF
{
    "stage": "${STAGE_NAME}",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "status": "failed",
    "exitCode": ${exit_code}
}
FAIL_EOF
    fi
    # Deactivate virtualenv if active
    if [ -n "${VIRTUAL_ENV:-}" ]; then
        deactivate 2>/dev/null || true
    fi
    exit $exit_code
}
trap cleanup EXIT

# --------------------------------------------------------------------------- #
# Logging helpers
# --------------------------------------------------------------------------- #
log_info()  { echo "[INFO]  $(date -u +%Y-%m-%dT%H:%M:%SZ) $*"; }
log_warn()  { echo "[WARN]  $(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >&2; }
log_error() { echo "[ERROR] $(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >&2; }

# --------------------------------------------------------------------------- #
# Prerequisites check
# --------------------------------------------------------------------------- #
log_info "=== Stage 9: AI Search Index Schema Deployment ==="
log_info "Checking prerequisites..."

if ! command -v az &>/dev/null; then
    log_error "Azure CLI is required but not found. Install from https://aka.ms/installazurecli"
    exit 1
fi

if ! az account show &>/dev/null; then
    log_error "Not logged in to Azure CLI. Run 'az login' first."
    exit 1
fi

SUBSCRIPTION_ID=$(az account show --query "id" -o tsv)
SUBSCRIPTION_NAME=$(az account show --query "name" -o tsv)
log_info "Azure subscription: ${SUBSCRIPTION_NAME} (${SUBSCRIPTION_ID})"

if ! command -v python3 &>/dev/null; then
    log_error "Python 3 is required but not found."
    exit 1
fi
log_info "Python: $(python3 --version)"

if ! command -v jq &>/dev/null; then
    log_error "jq is required but not found. Install with: apt-get install jq"
    exit 1
fi

# --------------------------------------------------------------------------- #
# Resolve AI Search endpoint from prior stage outputs or Azure
# --------------------------------------------------------------------------- #
log_info "Resolving AI Search service endpoint..."

# Allow override from environment
AI_SEARCH_ENDPOINT="${AI_SEARCH_ENDPOINT:-}"
AI_SEARCH_NAME="${AI_SEARCH_NAME:-}"
AZURE_CLIENT_ID="${AZURE_CLIENT_ID:-}"
RESOURCE_GROUP="${RESOURCE_GROUP:-zd-rg-avis-dev-ase}"

# Try loading from Stage 2 outputs (multiple possible paths)
STAGE2_CANDIDATES=(
    "${SCRIPT_DIR}/../../data/stage-outputs.json"
    "${SCRIPT_DIR}/../../../infra/data/stage-outputs.json"
    "${SCRIPT_DIR}/../../../infra/data-storage/stage-outputs.json"
)

for candidate in "${STAGE2_CANDIDATES[@]}"; do
    if [ -f "${candidate}" ] && [ -z "${AI_SEARCH_ENDPOINT}" ]; then
        log_info "Found Stage 2 outputs at: ${candidate}"
        AI_SEARCH_ENDPOINT=$(jq -r '.searchServiceEndpoint // .aiSearchEndpoint // .ai_search_endpoint // empty' "${candidate}" 2>/dev/null || echo "")
        AI_SEARCH_NAME=$(jq -r '.searchServiceName // .aiSearchName // .ai_search_name // empty' "${candidate}" 2>/dev/null || echo "")
        break
    fi
done

# Try loading managed identity client ID from Stage 1 outputs
STAGE1_CANDIDATES=(
    "${SCRIPT_DIR}/../../foundation/stage-outputs.json"
    "${SCRIPT_DIR}/../../../infra/foundation/stage-outputs.json"
)

for candidate in "${STAGE1_CANDIDATES[@]}"; do
    if [ -f "${candidate}" ] && [ -z "${AZURE_CLIENT_ID}" ]; then
        log_info "Found Stage 1 outputs at: ${candidate}"
        AZURE_CLIENT_ID=$(jq -r '.managedIdentityClientId // .userAssignedIdentityClientId // empty' "${candidate}" 2>/dev/null || echo "")
        break
    fi
done

# Fallback: query Azure directly
if [ -z "${AI_SEARCH_ENDPOINT}" ]; then
    log_warn "Stage 2 outputs not found — querying Azure for AI Search service..."
    AI_SEARCH_NAME="${AI_SEARCH_NAME:-zd-srch-avis-dev-ase}"

    SEARCH_HOST=$(az search service show \
        --name "${AI_SEARCH_NAME}" \
        --resource-group "${RESOURCE_GROUP}" \
        --query "hostName" -o tsv 2>/dev/null || echo "")

    if [ -n "${SEARCH_HOST}" ]; then
        AI_SEARCH_ENDPOINT="https://${SEARCH_HOST}"
    else
        log_error "Could not determine AI Search endpoint."
        log_error "Set AI_SEARCH_ENDPOINT env var, or ensure Stage 2 outputs exist at one of:"
        for c in "${STAGE2_CANDIDATES[@]}"; do echo "  - ${c}"; done
        exit 1
    fi
fi

log_info "AI Search endpoint: ${AI_SEARCH_ENDPOINT}"
log_info "Managed identity client ID: ${AZURE_CLIENT_ID:-<not set — using az login>}"

# --------------------------------------------------------------------------- #
# Set up Python virtual environment
# --------------------------------------------------------------------------- #
log_info "Setting up Python virtual environment..."

VENV_DIR="${SCRIPT_DIR}/.venv"
if [ ! -d "${VENV_DIR}" ]; then
    python3 -m venv "${VENV_DIR}"
    log_info "Created virtual environment at ${VENV_DIR}"
fi

# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"

log_info "Installing dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -r "${SCRIPT_DIR}/requirements.txt"

# --------------------------------------------------------------------------- #
# Run index schema deployment
# --------------------------------------------------------------------------- #
log_info "Deploying AI Search index schema..."

export AI_SEARCH_ENDPOINT="${AI_SEARCH_ENDPOINT}"
export AI_SEARCH_INDEX_NAME="${AI_SEARCH_INDEX_NAME:-rice-knowledge}"
export AZURE_CLIENT_ID="${AZURE_CLIENT_ID}"
export LOG_LEVEL="${LOG_LEVEL:-INFO}"

# Run the Python tool — logs go to stderr, JSON summary to stdout
DEPLOYMENT_OUTPUT=$(cd "${SCRIPT_DIR}" && python3 -m src.main)
DEPLOY_EXIT=$?

if [ $DEPLOY_EXIT -ne 0 ]; then
    log_error "Python schema deployment exited with code ${DEPLOY_EXIT}"
    exit $DEPLOY_EXIT
fi

log_info "Schema deployment output:"
echo "${DEPLOYMENT_OUTPUT}" | jq . 2>/dev/null || echo "${DEPLOYMENT_OUTPUT}"

# --------------------------------------------------------------------------- #
# Export stage outputs
# --------------------------------------------------------------------------- #
log_info "Exporting stage outputs to ${OUTPUT_FILE}..."

INDEX_NAME=$(echo "${DEPLOYMENT_OUTPUT}" | jq -r '.index_name // "rice-knowledge"')
FIELD_COUNT=$(echo "${DEPLOYMENT_OUTPUT}" | jq -r '.field_count // 0')
VECTOR_FIELD_COUNT=$(echo "${DEPLOYMENT_OUTPUT}" | jq -r '.vector_field_count // 0')
FIELD_NAMES=$(echo "${DEPLOYMENT_OUTPUT}" | jq -c '.field_names // []')
VECTOR_FIELDS=$(echo "${DEPLOYMENT_OUTPUT}" | jq -c '.vector_fields // []')
HAS_VECTOR=$(echo "${DEPLOYMENT_OUTPUT}" | jq -r '.has_vector_search // false')

cat > "${OUTPUT_FILE}" <<EOF
{
    "stage": "${STAGE_NAME}",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "status": "succeeded",
    "indexName": "${INDEX_NAME}",
    "searchServiceEndpoint": "${AI_SEARCH_ENDPOINT}