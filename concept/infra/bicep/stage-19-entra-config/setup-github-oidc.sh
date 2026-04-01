#!/usr/bin/env bash
# ============================================================================
# Stage 19a: GitHub Actions OIDC — Workload Identity Setup
# ============================================================================
# Creates the avis-github-deploy app registration with federated credentials
# for GitHub Actions OIDC authentication. Assigns Contributor + AcrPush on
# the subscription.
#
# Run this BEFORE any infra deployment — it only needs Entra ID.
#
# Prerequisites:
#   - az login (with Application Administrator or Global Administrator role)
#
# Environment variables:
#   GITHUB_REPO  — GitHub repo in owner/repo format (required)
# ============================================================================

set -euo pipefail

# ============================================================================
# Configuration
# ============================================================================

STAGE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUTS_FILE="${STAGE_DIR}/outputs-github.json"

GITHUB_REPO="${GITHUB_REPO:-}"
GITHUB_APP_NAME="avis-github-deploy"

# ============================================================================
# Logging
# ============================================================================

log_info()    { echo "[INFO]  $(date '+%Y-%m-%d %H:%M:%S') $*"; }
log_warn()    { echo "[WARN]  $(date '+%Y-%m-%d %H:%M:%S') $*"; }
log_error()   { echo "[ERROR] $(date '+%Y-%m-%d %H:%M:%S') $*" >&2; }
log_section() {
    echo ""
    echo "============================================================================"
    echo " $*"
    echo "============================================================================"
}

# ============================================================================
# Error Handling
# ============================================================================

cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        log_section "SETUP FAILED"
        log_error "GitHub OIDC setup failed with exit code ${exit_code}."
        log_error "Review the output above for details."
    fi
    exit $exit_code
}
trap cleanup EXIT

# ============================================================================
# Preflight
# ============================================================================

log_section "Stage 19a: GitHub Actions OIDC Setup"

TENANT_ID=$(az account show --query tenantId -o tsv 2>/dev/null || true)
if [ -z "$TENANT_ID" ]; then
    log_error "Not logged in. Run: az login"
    exit 1
fi
SUBSCRIPTION_ID=$(az account show --query id -o tsv)
log_info "Tenant:       ${TENANT_ID}"
log_info "Subscription: ${SUBSCRIPTION_ID}"

if [ -z "$GITHUB_REPO" ]; then
    log_error "GITHUB_REPO is required (e.g. GITHUB_REPO=myorg/avis-prototype)."
    exit 1
fi
log_info "GitHub repo:  ${GITHUB_REPO}"

# ============================================================================
# Helpers
# ============================================================================

find_app() {
    az ad app list --display-name "$1" --query "[0].appId" -o tsv 2>/dev/null || echo ""
}

find_app_object_id() {
    az ad app list --display-name "$1" --query "[0].id" -o tsv 2>/dev/null || echo ""
}

find_sp() {
    az ad sp show --id "$1" --query id -o tsv 2>/dev/null || echo ""
}

# ============================================================================
# 1. App Registration
# ============================================================================

log_section "1. App Registration: ${GITHUB_APP_NAME}"

GITHUB_CLIENT_ID=$(find_app "$GITHUB_APP_NAME")

if [ -n "$GITHUB_CLIENT_ID" ]; then
    log_info "App '${GITHUB_APP_NAME}' already exists: ${GITHUB_CLIENT_ID}"
else
    log_info "Creating app registration: ${GITHUB_APP_NAME}"
    GITHUB_CLIENT_ID=$(az ad app create \
        --display-name "$GITHUB_APP_NAME" \
        --sign-in-audience "AzureADMyOrg" \
        --query appId -o tsv)
    log_info "Created app: ${GITHUB_CLIENT_ID}"
fi

# Ensure service principal exists
GITHUB_SP_OBJECT_ID=$(find_sp "$GITHUB_CLIENT_ID")
if [ -z "$GITHUB_SP_OBJECT_ID" ]; then
    GITHUB_SP_OBJECT_ID=$(az ad sp create --id "$GITHUB_CLIENT_ID" --query id -o tsv)
    log_info "Service principal created: ${GITHUB_SP_OBJECT_ID}"
else
    log_info "Service principal exists: ${GITHUB_SP_OBJECT_ID}"
fi

# ============================================================================
# 2. Federated Credentials (OIDC)
# ============================================================================

log_section "2. Federated Credentials"

GITHUB_APP_OBJECT_ID=$(find_app_object_id "$GITHUB_APP_NAME")

add_federated_credential() {
    local name="$1"
    local subject="$2"
    local description="$3"

    EXISTING=$(az ad app federated-credential list \
        --id "$GITHUB_APP_OBJECT_ID" \
        --query "[?name=='${name}'].name" -o tsv 2>/dev/null || echo "")

    if [ -n "$EXISTING" ]; then
        log_info "Federated credential '${name}' already exists — skipping"
        return
    fi

    log_info "Adding federated credential: ${name} (${subject})"
    az ad app federated-credential create \
        --id "$GITHUB_APP_OBJECT_ID" \
        --parameters "{
            \"name\": \"${name}\",
            \"issuer\": \"https://token.actions.githubusercontent.com\",
            \"subject\": \"${subject}\",
            \"audiences\": [\"api://AzureADTokenExchange\"],
            \"description\": \"${description}\"
        }" --output none
}

add_federated_credential \
    "github-main-branch" \
    "repo:${GITHUB_REPO}:ref:refs/heads/main" \
    "GitHub Actions — push to main"

add_federated_credential \
    "github-pull-requests" \
    "repo:${GITHUB_REPO}:pull_request" \
    "GitHub Actions — pull requests"

add_federated_credential \
    "github-env-dev" \
    "repo:${GITHUB_REPO}:environment:dev" \
    "GitHub Actions — dev environment deployments"

# ============================================================================
# 3. RBAC — Subscription scope
# ============================================================================

log_section "3. Role Assignments (subscription scope)"

SUBSCRIPTION_SCOPE="/subscriptions/${SUBSCRIPTION_ID}"

log_info "Assigning Contributor on subscription..."
az role assignment create \
    --assignee-object-id "$GITHUB_SP_OBJECT_ID" \
    --assignee-principal-type "ServicePrincipal" \
    --role "Contributor" \
    --scope "$SUBSCRIPTION_SCOPE" \
    --output none 2>/dev/null || log_warn "Contributor role already assigned or insufficient permissions"

log_info "Assigning AcrPush on subscription..."
az role assignment create \
    --assignee-object-id "$GITHUB_SP_OBJECT_ID" \
    --assignee-principal-type "ServicePrincipal" \
    --role "AcrPush" \
    --scope "$SUBSCRIPTION_SCOPE" \
    --output none 2>/dev/null || log_warn "AcrPush role already assigned or insufficient permissions"

# ============================================================================
# 4. Output
# ============================================================================

log_section "Summary"

cat > "$OUTPUTS_FILE" <<EOF
{
  "stage": "19a",
  "name": "GitHub Actions OIDC",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "tenant_id": "${TENANT_ID}",
  "subscription_id": "${SUBSCRIPTION_ID}",
  "github_deploy_app": {
    "name": "${GITHUB_APP_NAME}",
    "client_id": "${GITHUB_CLIENT_ID}",
    "service_principal_object_id": "${GITHUB_SP_OBJECT_ID}",
    "federated_credentials": [
      "repo:${GITHUB_REPO}:ref:refs/heads/main",
      "repo:${GITHUB_REPO}:pull_request",
      "repo:${GITHUB_REPO}:environment:dev"
    ],
    "rbac_scope": "subscription"
  }
}
EOF

log_info "Outputs written to ${OUTPUTS_FILE}"

echo ""
echo "┌──────────────────────────────────────────────────────────────────────┐"
echo "│ GitHub Secrets (for CI/CD — stage 20)                               │"
echo "├──────────────────────────────────────────────────────────────────────┤"
echo "│                                                                     │"
echo "│   AZURE_CLIENT_ID        = ${GITHUB_CLIENT_ID}"
echo "│   AZURE_TENANT_ID        = ${TENANT_ID}"
echo "│   AZURE_SUBSCRIPTION_ID  = ${SUBSCRIPTION_ID}"
echo "│                                                                     │"
echo "│ Set via CLI:                                                        │"
echo "│   gh secret set AZURE_CLIENT_ID -b '${GITHUB_CLIENT_ID}'           │"
echo "│   gh secret set AZURE_TENANT_ID -b '${TENANT_ID}'                  │"
echo "│   gh secret set AZURE_SUBSCRIPTION_ID -b '${SUBSCRIPTION_ID}'      │"
echo "│                                                                     │"
echo "│ Also create a 'dev' environment in Settings → Environments.         │"
echo "└──────────────────────────────────────────────────────────────────────┘"
echo ""
log_info "Stage 19a complete ✅"
