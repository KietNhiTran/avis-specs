#!/usr/bin/env bash
# ============================================================================
# Stage 3: AI Platform — Deployment Script
#
# Deploys:
#   - AI Hub Storage Account (zdstaifdevase)
#   - AI Foundry Hub (zd-aifhub-avis-dev-ase)
#   - AI Foundry Project (zd-aif-avis-dev-ase)
#   - AI Speech Service (zd-spch-avis-dev-ase)
#   - RBAC role assignments for Hub MI and Agent MI
#   - Speech secrets stored in Key Vault
#   - Diagnostic settings for all resources
#
# Prerequisites:
#   - Azure CLI installed and logged in (az login)
#   - Stage 1 (Foundation) deployed successfully
#   - Stage 2 (Data Storage) deployed successfully
#
# Usage:
#   ./deploy.sh                    # Full deployment
#   DRY_RUN=true ./deploy.sh       # What-if preview only
# ============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE_NAME="stage-3-ai-platform"
DEPLOYMENT_LOCATION="australiaeast"
OUTPUT_FILE="${SCRIPT_DIR}/${STAGE_NAME}-outputs.json"
DRY_RUN="${DRY_RUN:-false}"

# ============================================================================
# Error handling
# ============================================================================
cleanup() {
  local exit_code=$?
  if [ ${exit_code} -ne 0 ]; then
    echo "" >&2
    echo "============================================" >&2
    echo "ERROR: ${STAGE_NAME} deployment failed!" >&2
    echo "Exit code: ${exit_code}" >&2
    echo "Failed at line: ${BASH_LINENO[0]}" >&2
    echo "============================================" >&2
    echo "" >&2
    echo "Troubleshooting steps:" >&2
    echo "  1. Check the error message above for details" >&2
    echo "  2. Verify Stage 1 (Foundation) outputs

---
**Governance warnings:**
- Possible credential/secret in output — use managed identity instead of connection strings or keys.