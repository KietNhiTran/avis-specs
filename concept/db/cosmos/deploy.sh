#!/usr/bin/env bash
# ============================================================
# AVIS Asia — Stage 8: Cosmos DB Schema Provisioning
#
# Creates the 'avis-db' database and all containers in the
# Cosmos DB account deployed in Stage 2.
#
# Prerequisites:
#   - Azure CLI logged in with sufficient permissions
#   - Stage 2 outputs available (Cosmos DB account exists)
#   - User-assigned MI has Cosmos DB Built-in Data Contributor
#     role (assigned in Stage 2)
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE_NAME="cosmos-db-schema"
OUTPUT_FILE="${SCRIPT_DIR}/stage-output.json"

# ─── Error handling ─────────────────────────────────────────
cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        echo "ERROR: Stage '${STAGE_NAME}' failed with exit code ${exit_code}" >&2
    fi
    exit $exit_code
}
trap cleanup EXIT

# ─── Azure login check ─────────────────────────────────────
echo "=== Stage 8: ${STAGE_NAME} ==="
echo "Checking Azure CLI login status…"

if ! az account show --output none 2>/dev/null; then
    echo "ERROR: Not logged in to Azure CLI. Run 'az login' first." >&2
    exit 1
fi

SUBSCRIPTION_ID=$(az account show --query id --output tsv)
ACCOUNT_NAME=$(az account show --query user.name --output tsv)
echo "Logged in as: ${ACCOUNT_NAME}"
echo "Subscription: ${SUBSCRIPTION_ID}"

# ─── Configuration ──────────────────────────────────────────
RESOURCE_GROUP="${RESOURCE_GROUP:-zd-rg-avis-dev-ase}"
COSMOS_ACCOUNT="${COSMOS_ACCOUNT:-zd-cosmos-avis-dev-ase}"

echo ""
echo "Configuration:"
echo "  Resource Group:  ${RESOURCE_GROUP}"
echo "  Cosmos Account:  ${COSMOS_ACCOUNT}"
echo ""

# ─── Validate Cosmos DB account exists ──────────────────────
echo "Validating Cosmos DB account exists…"
COSMOS_ENDPOINT=$(az cosmosdb show \
    --name "${COSMOS_ACCOUNT}" \
    --resource-group "${RESOURCE_GROUP}" \
    --query "documentEndpoint" \
    --output tsv 2>/dev/null) || {
    echo "ERROR: Cosmos DB account '${COSMOS_ACCOUNT}' not found in resource group '${RESOURCE_GROUP}'." >&2
    echo "Ensure Stage 2 (Data Storage) has been deployed successfully." >&2
    exit 1
}
echo "Cosmos DB endpoint: ${COSMOS_ENDPOINT}"

# ─── Install Python dependencies ────────────────────────────
echo ""
echo "Installing Python dependencies…"
if [ ! -d "${SCRIPT_DIR}/.venv" ]; then
    python3 -m venv "${SCRIPT_DIR}/.venv"
fi
source "${SCRIPT_DIR}/.venv/bin/activate"
pip install --quiet --upgrade pip
pip install --quiet -r "${SCRIPT_DIR}/requirements.txt"

# ─── Run schema provisioner ─────────────────────────────────
echo ""
echo "Running Cosmos DB schema provisioner…"
echo "  Endpoint: ${COSMOS_ENDPOINT}"
echo "  Database: avis-db"
echo ""

export COSMOS_ENDPOINT="${COSMOS_ENDPOINT}"
export COSMOS_DATABASE="avis-db"
# AZURE_CLIENT_ID is set externally when running with user-assigned MI
# When running locally, DefaultAzureCredential uses az login

python3 "${SCRIPT_DIR}/main.py"

# ─── Verify containers ──────────────────────────────────────
echo ""
echo "Verifying created containers…"

EXPECTED_CONTAINERS=("farmer-profiles" "buyer-profiles" "conversations" "matching-records" "alert-records" "agent-registry")
VERIFIED_COUNT=0

for CONTAINER_NAME in "${EXPECTED_CONTAINERS[@]}"; do
    EXISTS=$(az cosmosdb sql container show \
        --account-name "${COSMOS_ACCOUNT}" \
        --resource-group "${RESOURCE_GROUP}" \
        --database-name "avis-db" \
        --name "${CONTAINER_NAME}" \
        --query "name" \
        --output tsv 2>/dev/null) || true

    if [ "${EXISTS}" = "${CONTAINER_NAME}" ]; then
        echo "  ✓ ${CONTAINER_NAME}"
        VERIFIED_COUNT=$((VERIFIED_COUNT + 1))
    else
        echo "  ✗ ${CONTAINER_NAME} — NOT FOUND" >&2
    fi
done

echo ""
echo "Verified ${VERIFIED_COUNT}/${#EXPECTED_CONTAINERS[@]} containers"

if [ "${VERIFIED_COUNT}" -ne "${#EXPECTED_CONTAINERS[@]}" ]; then
    echo "ERROR: Not all containers were created successfully." >&2
    exit 1
fi

# ─── Export stage outputs ────────────────────────────────────
echo ""
echo "Exporting stage outputs to ${OUTPUT_FILE}…"

# Gather container details for output
CONTAINERS_JSON="["
FIRST=true
for CONTAINER_NAME in "${EXPECTED_CONTAINERS[@]}"; do
    CONTAINER_INFO=$(az cosmosdb sql container show \
        --account-name "${COSMOS_ACCOUNT}" \
        --resource-group "${RESOURCE_GROUP}" \
        --database-name "avis-db" \
        --name "${CONTAINER_NAME}" \
        --query "{name: name, partitionKey: resource.partitionKey.paths[0], defaultTtl: resource.defaultTtl}" \
        --output json 2>/dev/null)

    if [ "${FIRST}" = true ]; then
        FIRST=false
    else
        CONTAINERS_JSON="${CONTAINERS_JSON},"
    fi
    CONTAINERS_JSON="${CONTAINERS_JSON}${CONTAINER_INFO}"
done
CONTAINERS_JSON="${CONTAINERS_JSON}]"

cat > "${OUTPUT_FILE}" <<EOF
{
  "stage": "${STAGE_NAME}",
  "status": "succeeded",
  "cosmos_account": "${COSMOS_ACCOUNT}",
  "cosmos_endpoint": "${COSMOS_ENDPOINT}",
  "database_name": "avis-db",
  "containers": ${CONTAINERS_JSON},
  "container_count": ${#EXPECTED_CONTAINERS[@]}
}
EOF

echo "Stage outputs written to ${OUTPUT_FILE}"
echo ""
echo "=== Stage 8: ${STAGE_NAME} — COMPLETE ==="