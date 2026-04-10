# P1 Backlog: Private Endpoints for Azure OpenAI and AI Speech

**Priority:** P1 (High)
**Status:** Backlog
**Target:** Production deployment
**Created:** 2026-04-09
**Owner:** Infrastructure Team

## Summary

Add private endpoints and VNet integration for Azure OpenAI and Azure AI Speech resources to eliminate public internet exposure and enforce network-level security controls.

## Context

**Current state (Prototype):**
- Azure OpenAI: `publicNetworkAccess: Enabled`
- Azure AI Speech: `publicNetworkAccess: Enabled`
- Network ACLs: `defaultAction: Allow`

**Rationale for current state:**
- Prototype development requires rapid iteration
- VNet design not yet finalized
- Container Apps Environment VNet integration pending (Stage 4)

**Production requirement:**
- All AI service endpoints must be private
- Network isolation via Azure Private Link
- No public internet exposure for Cognitive Services

## Acceptance Criteria

### AC1: Azure OpenAI Private Endpoint
- [ ] Azure OpenAI account has `publicNetworkAccess: Disabled`
- [ ] Private endpoint created in VNet subnet (e.g., `snet-ai-services`)
- [ ] Private DNS zone `privatelink.openai.azure.com` configured
- [ ] Container Apps Environment VNet-integrated into same VNet
- [ ] Test: Container Apps can resolve OpenAI private endpoint DNS
- [ ] Test: LLM completion call succeeds via private endpoint
- [ ] Verify: Public internet cannot reach OpenAI endpoint (403/404)

### AC2: Azure AI Speech Private Endpoint
- [ ] Azure AI Speech account has `publicNetworkAccess: Disabled`
- [ ] Private endpoint created in VNet subnet (e.g., `snet-ai-services`)
- [ ] Private DNS zone `privatelink.cognitiveservices.azure.com` configured
- [ ] Container Apps Environment VNet-integrated into same VNet
- [ ] Test: Container Apps can resolve Speech private endpoint DNS
- [ ] Test: STT/TTS/Speaker Verification calls succeed via private endpoint
- [ ] Verify: Public internet cannot reach Speech endpoint (403/404)

### AC3: Network Security Groups
- [ ] NSG created for AI services subnet
- [ ] Inbound rule: Allow traffic from Container Apps subnet only
- [ ] Outbound rule: Deny all (except Azure backbone for diagnostics)
- [ ] NSG flow logs enabled to Log Analytics

### AC4: VNet Design
- [ ] VNet CIDR: `10.0.0.0/16` (or aligned with existing)
- [ ] Subnet: `snet-ai-services` (e.g., `10.0.2.0/24`)
- [ ] Subnet: `snet-container-apps` (e.g., `10.0.1.0/23`)
- [ ] Subnet delegation for Container Apps if required
- [ ] Service endpoints disabled (using private endpoints instead)

### AC5: Bicep Updates
- [ ] Update `modules/openai.bicep`: add private endpoint resource
- [ ] Update `modules/speech.bicep`: add private endpoint resource
- [ ] Create `modules/vnet.bicep`: VNet + subnets + NSGs
- [ ] Create `modules/private-dns.bicep`: Private DNS zones
- [ ] Update `main.bicep`: orchestrate private endpoint deployment
- [ ] Parameter: `enablePublicAccess` (default: false for prod)

### AC6: Container Apps VNet Integration
- [ ] Container Apps Environment deployed with VNet integration
- [ ] Internal-only ingress for Orchestrator, Climate, Market, Voice Gateway
- [ ] External ingress for Dashboard via Application Gateway (separate workitem)
- [ ] Update RBAC: Container Apps MI can resolve private DNS

### AC7: Monitoring and Diagnostics
- [ ] Private endpoint diagnostic settings → Log Analytics
- [ ] NSG flow logs → Log Analytics
- [ ] Alert: Public access attempts (if any)
- [ ] Dashb Dashboard: Network topology visualization

### AC8: Documentation
- [ ] Network architecture diagram with private endpoints
- [ ] Update Stage 3 README with VNet prerequisites
- [ ] Deployment runbook for VNet-integrated environment
- [ ] Troubleshooting guide: DNS resolution, connectivity issues

## Dependencies

- **Stage 4 (Compute Layer):** Container Apps Environment must be deployed first
- **VNet design:** Network CIDR allocation, subnet sizing
- **DNS strategy:** Private DNS zone management (Azure-managed vs. custom)
- **Firewall/NVA:** If using hub-spoke topology, firewall rules must allow AI service traffic

## Technical Design

### Private Endpoint Bicep Module (Sketch)

```bicep
// modules/private-endpoint.bicep
resource privateEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${serviceName}'
  location: location
  properties: {
    subnet: {
      id: subnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${serviceName}'
        properties: {
          privateLinkServiceId: serviceResourceId
          groupIds: [
            groupId  // 'openai' or 'cognitiveservices'
          ]
        }
      }
    ]
  }
}

resource privateDnsZoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = {
  parent: privateEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'config1'
        properties: {
          privateDnsZoneId: privateDnsZoneId
        }
      }
    ]
  }
}
```

### Deployment Order
1. VNet + subnets
2. Private DNS zones
3. Azure OpenAI + Azure AI Speech (still with public access enabled)
4. Private endpoints
5. Private DNS zone groups
6. Update Azure OpenAI + Speech: `publicNetworkAccess: Disabled`
7. Test connectivity
8. Enable NSG rules

## Testing Plan

1. **Pre-deployment test:**
   - Verify Container Apps can reach public endpoints
   - Record baseline latency

2. **Post-private-endpoint test:**
   - `nslookup <openai-name>.openai.azure.com` from Container App → resolves to private IP
   - `nslookup <speech-name>.cognitiveservices.azure.com` → resolves to private IP
   - LLM completion call → succeeds with private IP source
   - STT/TTS call → succeeds with private IP source
   - Public curl to OpenAI endpoint → 403 or timeout

3. **Performance test:**
   - Latency comparison: public vs. private endpoint
   - Expected: private endpoint has lower latency (same region, no internet hop)

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| DNS resolution failures | Test DNS configuration in pre-prod environment first |
| Container Apps cannot reach private endpoint | Use NSG flow logs + tcpdump to diagnose |
| Latency increase (unexpected) | Benchmark before/after; optimize VNet routing if needed |
| Deployment failure due to subnet size | Pre-allocate `/24` subnet (251 usable IPs) for AI services |
| Private DNS zone conflicts | Use Azure-managed private DNS zones (auto-registration) |

## Cost Impact

- **Private Endpoint:** ~$7.30/month per endpoint × 2 = ~$14.60/month
- **VNet:** No charge for VNet itself
- **Data transfer:** Ingress free; egress within region free; cross-region charged
- **NSG flow logs:** ~$0.50/GB (estimate 5-10 GB/month in dev)

**Total estimated cost increase:** ~$20-30/month for dev environment

## Timeline

- **Design + Bicep development:** 2 days
- **Testing in dev environment:** 1 day
- **Documentation:** 1 day
- **Total:** 4 days (1 sprint)

## References

- [Azure Private Link for Cognitive Services](https://learn.microsoft.com/azure/ai-services/cognitive-services-virtual-networks?tabs=portal#use-private-endpoints)
- [Container Apps VNet Integration](https://learn.microsoft.com/azure/container-apps/vnet-custom)
- [Private DNS Zones](https://learn.microsoft.com/azure/private-link/private-endpoint-dns)

## Related Work Items

- [ ] [P1] VNet design and CIDR allocation
- [ ] [P1] Container Apps Environment VNet integration (Stage 4)
- [ ] [P2] Application Gateway for Dashboard external ingress
- [ ] [P2] Hub-spoke topology with Azure Firewall (if multi-region)

---

**Note:** This backlog item must be completed **before production deployment**. It is acceptable to defer for prototype/POC phases.
