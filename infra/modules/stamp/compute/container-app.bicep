// ============================================================================
// Module: Azure Container App (Parameterized)
// ============================================================================
// Reusable module for deploying a single Container App with configurable:
//   - Image reference (ACR + image name + tag)
//   - Ingress (internal vs external, target port)
//   - Resource limits (CPU, memory)
//   - Replica counts (min, max)
//   - Health probes (liveness, readiness)
//   - Environment variables
//
// Each Container App gets a system-assigned managed identity for RBAC.
// ============================================================================

@description('Name of the Container App')
param containerAppName string

@description('Azure region for the Container App')
param location string

@description('Tags to apply to the Container App')
param tags object

@description('Container Apps Environment resource ID')
param environmentId string

@description('Container image reference (e.g., myacr.azurecr.io/myapp:v1)')
param imageReference string

@description('Ingress configuration')
param ingress object = {
  external: false
  targetPort: 8000
  transport: 'http'
  allowInsecure: false
}

@description('CPU allocation (in cores, e.g., 0.5)')
param cpu string = '0.5'

@description('Memory allocation (e.g., "1.0Gi")')
param memory string = '1.0Gi'

@description('Minimum number of replicas')
@minValue(0)
@maxValue(10)
param minReplicas int = 0

@description('Maximum number of replicas')
@minValue(1)
@maxValue(10)
param maxReplicas int = 1

@description('Environment variables for the container')
param environmentVariables array = []

@description('Enable liveness probe')
param enableLivenessProbe bool = true

@description('Liveness probe path')
param livenessProbePath string = '/healthz'

@description('Enable readiness probe')
param enableReadinessProbe bool = true

@description('Readiness probe path')
param readinessProbePath string = '/readyz'

@description('User-assigned managed identity resource ID for ACR image pulls (optional)')
param acrPullIdentityId string = ''

@description('ACR name for registry server reference (optional)')
param acrName string = ''

@description('Container App secrets (optional, array of {name, value} or {name, keyVaultUrl, identity})')
param secrets array = []

// ============================================================================
// Container App
// ============================================================================

resource containerApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: containerAppName
  location: location
  tags: tags
  identity: !empty(acrPullIdentityId) ? {
    type: 'SystemAssigned,UserAssigned'
    userAssignedIdentities: {
      '${acrPullIdentityId}': {}
    }
  } : {
    type: 'SystemAssigned'
  }
  properties: {
    environmentId: environmentId
    workloadProfileName: 'Consumption'
    configuration: {
      secrets: !empty(secrets) ? secrets : []
      ingress: ingress.external || (!ingress.external) ? {
        external: ingress.external
        targetPort: ingress.targetPort
        transport: ingress.?transport ?? 'http'
        allowInsecure: ingress.?allowInsecure ?? false
      } : null
      registries: !empty(acrPullIdentityId) && !empty(acrName) ? [
        {
          server: '${acrName}.azurecr.io'
          identity: acrPullIdentityId
        }
      ] : []
    }
    template: {
      containers: [
        {
          name: containerAppName
          image: imageReference
          resources: {
            cpu: json(cpu)
            memory: memory
          }
          env: environmentVariables
          probes: concat(
            enableLivenessProbe ? [
              {
                type: 'Liveness'
                httpGet: {
                  path: livenessProbePath
                  port: ingress.targetPort
                  scheme: 'HTTP'
                }
                initialDelaySeconds: 10
                periodSeconds: 10
                failureThreshold: 3
              }
            ] : [],
            enableReadinessProbe ? [
              {
                type: 'Readiness'
                httpGet: {
                  path: readinessProbePath
                  port: ingress.targetPort
                  scheme: 'HTTP'
                }
                initialDelaySeconds: 5
                periodSeconds: 5
                failureThreshold: 3
              }
            ] : []
          )
        }
      ]
      scale: {
        minReplicas: minReplicas
        maxReplicas: maxReplicas
      }
    }
  }
}

// ============================================================================
// Outputs
// ============================================================================

@description('Container App resource ID')
output containerAppId string = containerApp.id

@description('Container App name')
output containerAppName string = containerApp.name

@description('Container App system-assigned managed identity principal ID')
output principalId string = containerApp.identity.principalId

@description('Container App FQDN (if ingress is enabled)')
output fqdn string = ingress.external || (!ingress.external) ? containerApp.properties.configuration.ingress.fqdn : ''

@description('Container App latest revision name')
output latestRevisionName string = containerApp.properties.latestRevisionName
