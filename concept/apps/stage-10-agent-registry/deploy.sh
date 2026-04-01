#!/usr/bin/env bash
# =============================================================================
# Deploy Stage 10: Agent Registry App
#
# Builds the container image, pushes to ACR, and deploys/updates the
# Container App in the existing Container Apps Environment.
# =============================================================================
set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
STAGE_NAME="stage-10-agent-registry"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_FILE="${SCRIPT_DIR}/outputs.json"
IMAGE_NAME="avis/agent-registry"
IMAGE_TAG="${IMAGE_TAG:-dev-latest}"
TARGET_PORT=8080

# Resource names — sourced from prior stage outputs or parameterised
RESOURCE_GROUP="${RESOURCE_GROUP:-zd-rg-avis-dev-ase}"
ACR_NAME="${ACR_NAME:-zdacravisdevase}"
CAE_NAME="${CAE_NAME:-zd-cae-agents-dev-ase}"
CONTAINER_APP_NAME="${CONTAINER_APP_NAME:-zd-ca-registry-dev-ase}"
IDENTITY_RESOURCE_ID="${IDENTITY_RESOURCE_ID:-}"
IDENTITY_CLIENT_ID="${IDENTITY_CLIENT_ID:-}"
COSMOS_DB_ENDPOINT="${COSMOS_DB_ENDPOINT:-}"
KV_NAME="${KV_NAME:-zd-kv-avis-dev-ase}"
LOCATION="${LOCATION:-australiaeast}"

# Tags
TAG_ENVIRONMENT="${TAG_ENVIRONMENT:-dev}"
TAG_PROJECT="${TAG_PROJECT:-avis-prototype}"
TAG_STAGE="${TAG_STAGE:-apps}"
TAG_MANAGED_BY="${TAG_MANAGED_BY:-bicep}"
TAG_PURPOSE="agent-registry"

# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------
cleanup() {
    local exit_code=$?
    if [[ $exit_code -ne 0 ]]; then
        echo "❌ Deployment failed at stage: ${STAGE_NAME} (exit code: ${exit_code})"
        echo "   Check the logs above for details."
    fi
}
trap cleanup EXIT

# ---------------------------------------------------------------------------
# Preflight checks
# ---------------------------------------------------------------------------
echo "🔍 Preflight checks for ${STAGE_NAME}..."

# Check Azure CLI login
if ! az account show --output none

---
**Governance warnings:**
- Possible incomplete echo statement in deploy script — verify all strings are properly closed.