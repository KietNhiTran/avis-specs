/* System Health Panel (#64) — shows Container App and dependency health from App Insights. */

import { useCallback } from 'react'
import { fetchHealthOverview } from '../api'
import { Panel } from '../components/Panel'
import { HealthBadge } from '../components/StatusBadge'
import { usePolling } from '../hooks/usePolling'

export function SystemHealthPanel() {
  const fetcher = useCallback(() => fetchHealthOverview(), [])
  const { data, error, loading, lastRefreshed, refresh } = usePolling(fetcher)

  return (
    <Panel
      title="System Health"
      loading={loading}
      error={error}
      lastRefreshed={lastRefreshed}
      onRefresh={refresh}
    >
      {data && (
        <>
          <h3>Container Apps</h3>
          <div className="card-grid">
            {data.services.map((svc) => (
              <div key={svc.name} className={`card health-${svc.status}`}>
                <div className="card-header">
                  <strong>{svc.name}</strong>
                  <HealthBadge status={svc.status} />
                </div>
                <div className="health-metrics">
                  <div>
                    <span className="metric-label">p50</span>
                    <span className="metric-value">{svc.latencyP50Ms?.toFixed(0) ?? '—'}ms</span>
                  </div>
                  <div>
                    <span className="metric-label">p95</span>
                    <span className="metric-value">{svc.latencyP95Ms?.toFixed(0) ?? '—'}ms</span>
                  </div>
                  <div>
                    <span className="metric-label">p99</span>
                    <span className="metric-value">{svc.latencyP99Ms?.toFixed(0) ?? '—'}ms</span>
                  </div>
                  <div>
                    <span className="metric-label">Err%</span>
                    <span className="metric-value">{svc.errorRate?.toFixed(1) ?? '—'}%</span>
                  </div>
                  <div>
                    <span className="metric-label">Req/min</span>
                    <span className="metric-value">{svc.requestsPerMinute?.toFixed(1) ?? '—'}</span>
                  </div>
                </div>
              </div>
            ))}
            {data.services.length === 0 && <p className="empty-state">No service data available yet.</p>}
          </div>

          <h3>Dependencies</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>Target</th>
                <th>Type</th>
                <th>Status</th>
                <th>Success %</th>
                <th>Avg Duration</th>
              </tr>
            </thead>
            <tbody>
              {data.dependencies.map((dep) => (
                <tr key={`${dep.type}-${dep.name}`}>
                  <td>{dep.name}</td>
                  <td>{dep.type}</td>
                  <td><HealthBadge status={dep.status} /></td>
                  <td>{dep.successRate?.toFixed(1) ?? '—'}%</td>
                  <td>{dep.avgDurationMs?.toFixed(0) ?? '—'}ms</td>
                </tr>
              ))}
              {data.dependencies.length === 0 && (
                <tr><td colSpan={5} className="empty-state">No dependency data yet.</td></tr>
              )}
            </tbody>
          </table>
        </>
      )}
    </Panel>
  )
}
