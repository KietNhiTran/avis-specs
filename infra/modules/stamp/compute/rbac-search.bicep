// ============================================================================
// Module: RBAC Role Assignments for Container Apps → Azure AI Search
// ============================================================================

@description('Azure AI Search service name')
param searchServiceName string

@description('Container App principal IDs (array)')
param principalIds array

// RBAC Role Definition ID: Search Index Data Reader
var searchIndexDataReaderRoleId = '1407120a-92aa-4202-b7e9-c0e197c71c8f'

// Reference existing Azure AI Search service
resource searchService 'Microsoft.Search/searchServices@2024-06-01-preview' existing = {
  name: searchServiceName
}

// Create role assignments for each principal
resource searchReaderAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (principalId, i) in principalIds: {
  name: guid(searchService.id, principalId, searchIndexDataReaderRoleId)
  scope: searchService
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', searchIndexDataReaderRoleId)
    principalId: principalId
    principalType: 'ServicePrincipal'
    description: 'Container App: Search Index Data Reader'
  }
}]

output roleAssignmentIds array = [for i in range(0, length(principalIds)): searchReaderAssignments[i].id]
