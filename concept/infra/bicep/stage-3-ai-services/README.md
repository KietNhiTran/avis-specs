# Stage 3: AI Services

## Overview

This stage deploys the AI Services infrastructure for the AVIS Asia prototype, including Azure OpenAI, Azure AI Speech, and related configurations.

## Resources Deployed

### Azure OpenAI Account
- **Name:** `zd-oai-avis-dev-sea`
- **Location:** Australia East (regional availability)
- **SKU:** S0
- **Authentication:** Entra RBAC only (local auth disabled)
- **Managed Identity:** System-assigned

### Model Deployments

#### 1. Model Router (GPT-4o)
- **Deployment name:** `model-router`
- **Model:** `gpt-4o` (version: 2024-08-06)
- **Capacity:** 30K TPM (tokens per minute)
- **SKU:** Standard
- **Auto-upgrade:** Enabled (when new default version available)

#### 2. Text Embedding
- **Deployment name:** `text-embedding-ada-002`
- **Model:** `text-embedding-ada-002` (version: 2)
- **Capacity:** 120K TPM
- **SKU:** Standard
- **Purpose:** RAG document embedding for AI Search indexing

### Azure AI Speech
- **Name:** `zd-spch-avis-dev-sea`
- **Location:** Southeast Asia
- **SKU:** S0 (Standard)
- **Authentication:** Local auth enabled (required by Speaker Verification SDK)
- **Managed Identity:** System-assigned
- **Capabilities:**
  - Speech-to-Text (STT) with Vietnamese (vi-VN) support
  - Text-to-Speech (TTS) with Vietnamese voices
  - Speaker Verification for biometric authentication

### Key Vault Secret
- **Secret name:** `speech-subscription-key`
- **Value:** AI Speech primary subscription key
- **Purpose:** Authentication for Speaker Verification SDK calls
- **Access:** Container Apps via managed identity + Key Vault Secrets User role

## RBAC Role Assignments

The following role assignments are created (when principal IDs are provided):

### Cognitive Services OpenAI User (on Azure OpenAI)
- Orchestrator Container App MI
- Climate Agent Container App MI
- Market Agent Container App MI
- APIM managed identity
- AI Search managed identity (for embedding generation during indexing)

### Cognitive Services User (on Azure AI Speech)
- Voice Gateway Container App MI

## Prerequisites

- Stage 1 (Foundation) must be deployed
- Resource group `zd-rg-avis-dev-sea` must exist
- Log Analytics workspace `pm-log-avis-dev-sea` must exist
- Key Vault `zd-kv-avis-dev-sea` must exist

## Deployment

### Full Deployment
```bash
./deploy.sh
```

### Dry Run (What-if Preview)
```bash
./deploy.sh --dry-run
```

## Post-Deployment Steps

1. Deploy Stage 4 (Compute Layer) to create Container Apps and APIM
2. Retrieve Container App and APIM managed identity principal IDs
3. Update `main.bicepparam` with the principal IDs
4. Re-run Stage 3 deployment to apply RBAC role assignments

## Architecture Decisions

### OpenAI Location Strategy
Azure OpenAI is deployed to **Australia East** rather than Southeast Asia due to:
- Stable GPT-4o model availability
- Lower latency to Southeast Asia compared to other regions with GPT-4o
- Fallback strategy: `australiaeast` → `eastus2` → `swedencentral`

### Speech SDK Local Auth Requirement
Azure AI Speech has **local authentication enabled** (subscription key) despite the platform's preference for Entra RBAC because:
- The Azure AI Speaker Verification SDK does not currently support Azure AD authentication
- The subscription key is stored securely in Key Vault (not hardcoded)
- Container Apps retrieve the key at runtime via managed identity + RBAC
- This is documented as a known limitation with a P1 backlog item to migrate to AAD when SDK support is available

See: `docs/decisions/2026-04-09-speech-sdk-local-auth-requirement.md`

### Public Network Access
Both Azure OpenAI and Azure AI Speech have **public network access enabled** for prototype development. Private endpoints and VNet integration are documented as P1 backlog items for production deployment.

## Validation

After deployment, verify:

1. **Azure OpenAI deployments:**
   ```bash
   az cognitiveservices account deployment list \
     --resource-group zd-rg-avis-dev-sea \
     --name zd-oai-avis-dev-sea
   ```

2. **Azure AI Speech resource:**
   ```bash
   az cognitiveservices account show \
     --resource-group zd-rg-avis-dev-sea \
     --name zd-spch-avis-dev-sea
   ```

3. **Key Vault secret:**
   ```bash
   az keyvault secret show \
     --vault-name zd-kv-avis-dev-sea \
     --name speech-subscription-key
   ```

## Outputs

The deployment produces the following outputs (saved to `stage-3-outputs.json`):

- `openaiAccountName`: Azure OpenAI account name
- `openaiAccountId`: Azure OpenAI resource ID
- `openaiEndpoint`: Azure OpenAI endpoint URL
- `modelRouterDeploymentName`: Model Router deployment name
- `embeddingDeploymentName`: Text embedding deployment name
- `speechAccountName`: Azure AI Speech account name
- `speechAccountId`: Azure AI Speech resource ID
- `speechEndpoint`: Azure AI Speech endpoint URL
- `speechRegion`: Azure AI Speech region
- `speechSecretName`: Key Vault secret name for Speech key

## Idempotency

The deployment is fully idempotent. Running the deployment multiple times will not create duplicate resources or fail due to existing resources. RBAC role assignments use deterministic GUIDs based on resource ID + principal ID + role ID.

## Tags

All resources are tagged with:
- `Environment`: dev
- `Project`: avis-prototype
- `Stage`: ai-services
- `ManagedBy`: bicep
- `Purpose`: prototype
- `Zone`: zd

## Next Stage

Proceed to **Stage 4: Compute Layer** to deploy:
- Azure Container Registry
- Container Apps Environment
- Container Apps (Orchestrator, Climate, Market, Voice Gateway, Dashboard)
- Azure API Management
