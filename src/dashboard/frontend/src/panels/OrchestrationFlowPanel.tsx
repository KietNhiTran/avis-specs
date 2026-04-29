/* Orchestration Flow Panel (#68) — visualizes conversation traces across agents. */

import { useCallback, useState } from 'react'
import { fetchRecentSessions, fetchTrace } from '../api'
import { Panel } from '../components/Panel'
import { usePolling } from '../hooks/usePolling'
import type { OrchestrationTraceResponse } from '../types'

/* Colour map for cloud_RoleName nodes */
const ROLE_COLORS: Record<string, string> = {
  'avis-orchestrator': '#3b82f6',
  'avis-climate-agent': '#22c55e',
  'avis-market-agent': '#f59e0b',
  'avis-dashboard': '#8b5cf6',
}

function TraceView({ trace }: { trace: OrchestrationTraceResponse }) {
  /* Group spans by cloud role → build a simple node-edge layout */
  const roles = [...new Set(trace.spans.map((s) => s.cloudRoleName).filter(Boolean))]
  const requests = trace.spans.filter((s) => s.itemType === 'request')
  const deps = trace.spans.filter((s) => s.itemType === 'dependency')

  return (
    <div className="trace-view">
      <div className="trace-nodes">
        {roles.map((role) => {
          const bg = ROLE_COLORS[role] ?? '#6b7280'
          const spans = requests.filter((s) => s.cloudRoleName === role)
          const maxDur = Math.max(...spans.map((s) => s.durationMs), 0)
          const hasError = spans.some((s) => !s.success)

          return (
            <div
              key={role}
              className={`trace-node ${hasError ? 'trace-node-error' : ''}`}
              style={{ borderColor: bg }}
            >
              <div className="trace-node-header" style={{ backgroundColor: bg }}>{role}</div>
              <div className="trace-node-body">
                {spans.map((s, i) => (
                  <div key={i} className="trace-span">
                    <span className="span-name">{s.name}</span>
                    <span className={`span-duration ${s.durationMs > 3000 ? 'slow' : ''}`}>
                      {s.durationMs.toFixed(0)}ms
                    </span>
                    {!s.success && <span className="span-error">✕ {s.resultCode}</span>}
                  </div>
                ))}
                <div className="trace-node-total">Max: {maxDur.toFixed(0)}ms</div>
              </div>
            </div>
          )
        })}
      </div>

      {deps.length > 0 && (
        <div className="trace-deps">
          <h4>Dependency Calls</h4>
          <table className="data-table compact">
            <thead>
              <tr><th>From</th><th>Call</th><th>Duration</th><th>Status</th></tr>
            </thead>
            <tbody>
              {deps.map((d, i) => (
                <tr key={i} className={!d.success ? 'row-error' : ''}>
                  <td>{d.cloudRoleName}</td>
                  <td>{d.name}</td>
                  <td className={d.durationMs > 3000 ? 'slow' : ''}>{d.durationMs.toFixed(0)}ms</td>
                  <td>{d.success ? '✓' : `✕ ${d.resultCode}`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export function OrchestrationFlowPanel() {
  const [minutes, setMinutes] = useState(30)
  const fetcher = useCallback(() => fetchRecentSessions(minutes), [minutes])
  const { data, error, loading, lastRefreshed, refresh } = usePolling(fetcher)

  const [selectedTrace, setSelectedTrace] = useState<OrchestrationTraceResponse | null>(null)
  const [traceLoading, setTraceLoading] = useState(false)

  const openTrace = async (operationId: string) => {
    setTraceLoading(true)
    try {
      const t = await fetchTrace(operationId)
      setSelectedTrace(t)
    } catch {
      setSelectedTrace(null)
    } finally {
      setTraceLoading(false)
    }
  }

  return (
    <Panel
      title="Orchestration Flow"
      loading={loading}
      error={error}
      lastRefreshed={lastRefreshed}
      onRefresh={refresh}
    >
      <div className="filter-bar">
        <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))}>
          <option value={15}>Last 15 min</option>
          <option value={30}>Last 30 min</option>
          <option value={60}>Last 1 hour</option>
        </select>
      </div>

      {data && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Operation ID</th>
              <th>Time</th>
              <th>Duration</th>
              <th>Success</th>
              <th>Agents</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {data.sessions.map((s) => (
              <tr key={s.operationId} className={!s.success ? 'row-error' : ''}>
                <td className="mono">{s.operationId.slice(0, 12)}…</td>
                <td>{new Date(s.timestamp).toLocaleTimeString()}</td>
                <td className={s.durationMs > 3000 ? 'slow' : ''}>{s.durationMs.toFixed(0)}ms</td>
                <td>{s.success ? '✓' : '✕'}</td>
                <td>{s.agentsInvolved.join(', ')}</td>
                <td>
                  <button className="link-btn" onClick={() => openTrace(s.operationId)}>
                    View Trace →
                  </button>
                </td>
              </tr>
            ))}
            {data.sessions.length === 0 && (
              <tr><td colSpan={6} className="empty-state">No sessions in this time range.</td></tr>
            )}
          </tbody>
        </table>
      )}

      {/* Trace detail modal */}
      {(selectedTrace || traceLoading) && (
        <div className="modal-overlay" onClick={() => setSelectedTrace(null)}>
          <div className="modal modal-wide" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Trace: {selectedTrace?.operationId ?? '…'}</h3>
              <button onClick={() => setSelectedTrace(null)}>✕</button>
            </div>
            {traceLoading ? (
              <div className="loading-skeleton">Loading trace…</div>
            ) : selectedTrace ? (
              <TraceView trace={selectedTrace} />
            ) : null}
          </div>
        </div>
      )}
    </Panel>
  )
}
