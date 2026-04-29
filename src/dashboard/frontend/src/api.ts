/* Thin API client — all calls go to the same origin (FastAPI backend). */

import type {
  AgentRegistryResponse,
  AlertsResponse,
  ConversationsResponse,
  FarmerHistoryResponse,
  HealthOverviewResponse,
  MatchingResponse,
  OrchestrationTraceResponse,
  RecentSessionsResponse,
  ReviewAction,
} from './types'

async function get<T>(url: string): Promise<T> {
  const res = await fetch(url)
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json() as Promise<T>
}

async function post<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json() as Promise<T>
}

/* #65 Agent Registry */
export const fetchAgentRegistry = () =>
  get<AgentRegistryResponse>('/api/v1/agents/registry')

/* #66 Climate Alerts */
export const fetchAlerts = (regionId?: string, severity?: number) => {
  const params = new URLSearchParams()
  if (regionId) params.set('regionId', regionId)
  if (severity) params.set('severity', String(severity))
  const qs = params.toString()
  return get<AlertsResponse>(`/api/v1/dashboard/alerts${qs ? '?' + qs : ''}`)
}

export const reviewAlert = (alertId: string, regionId: string, action: ReviewAction) =>
  post<unknown>(`/api/v1/dashboard/alerts/${alertId}/review?regionId=${encodeURIComponent(regionId)}`, { action })

/* #67 Conversations & Matching */
export const fetchConversations = () =>
  get<ConversationsResponse>('/api/v1/dashboard/conversations')

export const fetchMatchingActivity = () =>
  get<MatchingResponse>('/api/v1/dashboard/matching-activity')

export const fetchFarmerHistory = (farmerId: string) =>
  get<FarmerHistoryResponse>(`/api/v1/dashboard/farmers/${encodeURIComponent(farmerId)}/history`)

/* #64 System Health */
export const fetchHealthOverview = () =>
  get<HealthOverviewResponse>('/api/v1/health/overview')

/* #68 Orchestration Flow */
export const fetchRecentSessions = (minutes = 30) =>
  get<RecentSessionsResponse>(`/api/v1/dashboard/orchestration/recent?minutes=${minutes}`)

export const fetchTrace = (operationId: string) =>
  get<OrchestrationTraceResponse>(`/api/v1/dashboard/orchestration/trace/${encodeURIComponent(operationId)}`)
