// ============================================================================
// AVIS Asia Prototype — Stamp Infrastructure Orchestrator
// ============================================================================
//
// Entry point for deploying all stamp infrastructure modules.
// Individual modules can also be deployed standalone via their own main.bicep.
//
// Modules:
//   - modules/stamp/foundation/  (Stage 1: Identities, Key Vault, Monitoring)
//   - modules/stamp/data/        (Stage 2: Cosmos DB, AI Search, Storage)
//   - modules/stamp/ai-services/ (Stage 3: Azure AI Foundry V2)
//   - modules/stamp/compute/     (Stage 4: ACR, Container Apps, APIM) — future
//   - modules/stamp/configuration/ (Stage 5: APIM APIs, KV secrets)  — future
//
// Deployment: az deployment sub create --location southeastasia \
//               --template-file infra/main.bicep \
//               --parameters infra/main.bicepparam
// ============================================================================

targetScope = 'subscription'

@description('Project identifier used in resource naming')
param project string = 'avis'

@description('Deployment environment')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Primary Azure region for all resources')
param location string = 'southeastasia'

@description('Short region code for naming convention')
param regionShort string = 'sea'

// ============================================================================
// Note: Each stamp module is independently deployable.
// Use this file for full-stack deployment or deploy individual modules:
//   az deployment sub create --template-file infra/modules/stamp/foundation/main.bicep ...
//   az deployment group create --template-file infra/modules/stamp/data/main.bicep ...
//   az deployment group create --template-file infra/modules/stamp/ai-services/main.bicep ...
// ============================================================================
