/* --- API response types matching the FastAPI backend models --- */

export type HealthStatus = 'healthy' | 'degraded' | 'unavailable'
export type AgentStatus = 'active' | 'degraded' | 'unavailable' | 'planned'
export type ReviewAction = 'acknowledge' | 'escalate' | 'dismiss'

/* Agent Registry (#65) */
export interface AgentRegistryItem {
  id: string
  agentId: string
  name: string
  description: string
  version: string
  status: AgentStatus
  capabilities: string[]
  endpoint: string
  protocol: string
  registeredAt: string
  lastHeartbeat: string
}

export interface AgentRegistryResponse {
  agents: AgentRegistryItem[]
  count: number
}

/* Climate Alerts (#66) */
export interface AlertItem {
  id: string
  regionId: string
  alertType: string
  severity: number
  severityLabel: string
  title: string
  titleEn: string
  description: string
  descriptionEn: string
  remediation: string
  remediationEn: string
  sourceReferences: string[]
  affectedFarmerIds: string[]
  triggeredAt: string
  expiresAt: string
  status: string
  createdAt: string
  reviewedBy?: string | null
  reviewAction?: string | null
  reviewTimestamp?: string | null
}

export interface AlertsResponse {
  alerts: AlertItem[]
  count: number
  unreviewedCriticalCount: number
}

/* Conversations & Matching (#67) */
export interface ConversationSummary {
  id: string
  farmerId: string
  regionId: string
  startedAt: string
  lastMessageAt: string
  status: string
  turnCount: number
}

export interface ConversationsResponse {
  conversations: ConversationSummary[]
  count: number
}

export interface MatchingItem {
  id: string
  matchId: string
  farmerId: string
  buyerId: string
  regionId: string
  varietyName: string
  matchScore: number
  consentStatus: string
  status: string
  createdAt: string
  lastUpdated: string
}

export interface MatchingResponse {
  matches: MatchingItem[]
  count: number
}

export interface FarmerHistoryResponse {
  farmerId: string
  conversations: ConversationSummary[]
  matches: MatchingItem[]
}

/* System Health (#64) */
export interface ServiceHealth {
  name: string
  status: HealthStatus
  latencyP50Ms: number | null
  latencyP95Ms: number | null
  latencyP99Ms: number | null
  errorRate: number | null
  requestsPerMinute: number | null
  lastChecked: string
}

export interface DependencyHealth {
  name: string
  type: string
  status: HealthStatus
  successRate: number | null
  avgDurationMs: number | null
}

export interface HealthOverviewResponse {
  services: ServiceHealth[]
  dependencies: DependencyHealth[]
  lastRefreshed: string
}

/* Orchestration Flow (#68) */
export interface OrchestrationSession {
  operationId: string
  farmerId: string
  timestamp: string
  durationMs: number
  success: boolean
  agentsInvolved: string[]
}

export interface TraceSpan {
  timestamp: string
  itemType: string
  name: string
  cloudRoleName: string
  durationMs: number
  success: boolean
  resultCode: string
}

export interface OrchestrationTraceResponse {
  operationId: string
  spans: TraceSpan[]
}

export interface RecentSessionsResponse {
  sessions: OrchestrationSession[]
  count: number
}
