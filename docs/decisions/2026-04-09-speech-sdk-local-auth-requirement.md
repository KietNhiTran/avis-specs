# Azure AI Speech SDK Local Auth Requirement

**Date:** 2026-04-09
**Status:** ~~Accepted~~ **Superseded** by [2026-04-10 — Voice Live API Replaces Standalone Speech Service](2026-04-10-voice-live-replace-speech-service.md)
**Decision Makers:** AVIS Infrastructure Team
**Related:** Stage 3 AI Services deployment

> **⚠️ This decision is superseded.** The standalone Azure AI Speech resource, Speaker Verification, and Voice Gateway Container App have been replaced by Voice Live API on Azure AI Foundry V2. The local auth workaround documented below is no longer needed — the platform has restored its zero-key security baseline. See the [superseding decision record](2026-04-10-voice-live-replace-speech-service.md) for details.

## Context

The AVIS prototype uses Azure AI Speech for three voice capabilities:
1. Speech-to-Text (STT) for Vietnamese farmer voice input transcription
2. Text-to-Speech (TTS) for Vietnamese voice response generation
3. Speaker Verification for biometric farmer authentication

The platform's security baseline mandates:
- **No local authentication** (subscription keys/access keys)
- **Entra RBAC only** for all Azure PaaS service authentication
- **Managed identities** for service-to-service communication

This pattern is successfully applied across:
- Azure OpenAI (`disableLocalAuth: true`)
- Cosmos DB (`disableLocalAuth: true`)
- Key Vault (`enableRbacAuthorization: true`)
- Azure Storage (`allowSharedKeyAccess: false`)

## Problem

The Azure AI **Speaker Verification SDK** (Python) does not currently support Azure Active Directory (Entra ID) authentication via managed identities. The SDK requires one of the following authentication methods:

1. **Subscription key** (local auth)
2. **Token-based authentication** (not supported for Speaker Verification endpoint)

This creates a conflict with the platform's security baseline of RBAC-only authentication.

### Attempted Solutions

1. **Managed Identity with SDK:** The Python SDK's `SpeechConfig` class does not accept `TokenCredential` or managed identity for Speaker Verification calls.

2. **Direct REST API calls with AAD token:** Speaker Verification API endpoints do not currently accept `Authorization: Bearer <AAD-token>` headers — they require `Ocp-Apim-Subscription-Key` header.

3. **Service Principal with certificate:** Still requires the subscription key at runtime.

## Decision

**We will enable local authentication on the Azure AI Speech resource and store the subscription key in Azure Key Vault**, with the following mitigations to maintain security posture:

### Implementation

1. **Azure AI Speech resource:**
   ```bicep
   disableLocalAuth: false  // Required by Speaker Verification SDK
   ```

2. **Key Vault secret:**
   - Secret name: `speech-subscription-key`
   - Value: Speech resource primary subscription key (via `listKeys()`)
   - Access: Container Apps via **managed identity** + `Key Vault Secrets User` RBAC role

3. **Container App (Voice Gateway) authentication flow:**
   ```
   Voice Gateway MI → Key Vault (RBAC) → Retrieve secret → Speaker Verification SDK call
   ```

4. **No hardcoded keys:**
   - Subscription key is **never** in code, configuration files, or environment variables
   - Key is retrieved dynamically at runtime from Key Vault
   - Bicep deploys the secret using `listKeys()` function (evaluated server-side)

### Security Mitigations

| Risk | Mitigation |
|------|------------|
| Key exposure in code | Key stored exclusively in Key Vault; accessed via MI + RBAC |
| Key leakage in logs | SDK configured with explicit logging controls; key redacted |
| Unauthorized key access | Key Vault RBAC limits access to Voice Gateway MI only |
| Key rotation complexity | Key Vault secret versioning; rotation script in backlog (P2) |
| Audit trail gaps | Key Vault diagnostic logs to Log Analytics; all access audited |

## Consequences

### Positive
- ✅ Unblocks Speaker Verification biometric authentication feature
- ✅ Maintains "no hardcoded secrets" principle
- ✅ Key access remains RBAC-controlled (via Key Vault)
- ✅ Full audit trail via Key Vault diagnostics
- ✅ Aligns with SDK current capabilities

### Negative
- ❌ Deviates from "no local auth" security baseline
- ❌ Subscription key could be stolen if Key Vault RBAC is misconfigured
- ❌ Manual key rotation required (not auto-rotated like managed identities)
- ❌ Additional operational overhead (monitoring key usage, rotation reminders)

### Neutral
- 🔄 Temporary solution until Azure AI Speech SDK adds AAD support
- 🔄 Pattern is consistent with other Azure services that require keys (e.g., Storage Account SAS tokens in specific scenarios)

## Alternatives Considered

### Option 1: Disable Speaker Verification Feature
- **Pros:** Maintains RBAC-only security baseline
- **Cons:** Loses biometric authentication; farmers must use SMS OTP (slower, less secure, higher telco cost)
- **Verdict:** ❌ Rejected — Speaker Verification is a core UX differentiator

### Option 2: Implement Custom Voice Biometric Service
- **Pros:** Full control over authentication; can use AAD
- **Cons:** Requires ML model training, hosting, compliance audit; 4-6 week timeline
- **Verdict:** ❌ Rejected — Not feasible for POC timeline

### Option 3: Use Cognitive Services Multi-Service Key
- **Pros:** Single key for multiple services
- **Cons:** Increases blast radius if key is compromised; still local auth
- **Verdict:** ❌ Rejected — Worse security posture than service-specific key

### Option 4: Wait for SDK AAD Support
- **Pros:** Aligns with long-term security roadmap
- **Cons:** Timeline unknown; blocks prototype delivery
- **Verdict:** ❌ Rejected — Delivery timeline takes priority

## Migration Path (P1 Backlog)

When Azure AI Speech SDK adds AAD authentication support:

1. Update Voice Gateway application code to use `DefaultAzureCredential`
2. Update `speech.bicep`: set `disableLocalAuth: true`
3. Remove Key Vault secret for Speech subscription key
4. Remove Key Vault Secrets User RBAC assignment from Voice Gateway MI
5. Add Cognitive Services User RBAC assignment (if not already present)
6. Validate Speaker Verification calls succeed with managed identity
7. Document migration in release notes

**Tracking:** [GitHub Issue #XXX] "Migrate Azure AI Speech to AAD auth when SDK supports it"

## References

- [Azure AI Speech SDK Authentication](https://learn.microsoft.com/azure/ai-services/speech-service/how-to-configure-authentication)
- [Speaker Verification REST API](https://learn.microsoft.com/azure/ai-services/speech-service/rest-speaker-recognition)
- [Azure Key Vault Best Practices](https://learn.microsoft.com/azure/key-vault/general/best-practices)
- AVIS Security Baseline: `docs/security/baseline.md`
- Stage 3 Bicep: `concept/infra/bicep/stage-3-ai-services/modules/speech.bicep`

## Review

This decision will be reviewed:
- **Quarterly** to check for SDK AAD support availability
- **Before production deployment** to reassess risk vs. timeline trade-off
- **After any security incident** involving Key Vault or Speech service access
