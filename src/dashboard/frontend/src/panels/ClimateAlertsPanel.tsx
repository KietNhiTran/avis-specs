/* Climate Alerts Panel (#66) — displays alerts with severity badges and human-in-the-loop review. */

import { useCallback, useState } from 'react'
import { fetchAlerts, reviewAlert } from '../api'
import { Panel } from '../components/Panel'
import { SeverityBadge } from '../components/StatusBadge'
import { usePolling } from '../hooks/usePolling'
import type { ReviewAction } from '../types'

export function ClimateAlertsPanel() {
  const [regionFilter, setRegionFilter] = useState('')
  const [severityFilter, setSeverityFilter] = useState<number | undefined>()

  const fetcher = useCallback(
    () => fetchAlerts(regionFilter || undefined, severityFilter),
    [regionFilter, severityFilter],
  )
  const { data, error, loading, lastRefreshed, refresh } = usePolling(fetcher)

  const handleReview = async (alertId: string, regionId: string, action: ReviewAction) => {
    try {
      await reviewAlert(alertId, regionId, action)
      refresh()
    } catch (e) {
      alert(`Review failed: ${e instanceof Error ? e.message : 'unknown'}`)
    }
  }

  const criticalBadge = data && data.unreviewedCriticalCount > 0 ? (
    <span className="critical-count-badge">{data.unreviewedCriticalCount}</span>
  ) : null

  return (
    <Panel
      title="Climate Alerts"
      loading={loading}
      error={error}
      lastRefreshed={lastRefreshed}
      onRefresh={refresh}
      badge={criticalBadge}
    >
      <div className="filter-bar">
        <input
          type="text"
          placeholder="Filter by region ID…"
          value={regionFilter}
          onChange={(e) => setRegionFilter(e.target.value)}
        />
        <select
          value={severityFilter ?? ''}
          onChange={(e) => setSeverityFilter(e.target.value ? Number(e.target.value) : undefined)}
        >
          <option value="">All severities</option>
          <option value="4">🔴 Critical (4)</option>
          <option value="3">🟠 High (3)</option>
          <option value="2">🟡 Moderate (2)</option>
          <option value="1">🟢 Low (1)</option>
        </select>
      </div>

      {data && (
        <div className="alert-list">
          {data.alerts.map((a) => (
            <div
              key={a.id}
              className={`alert-card severity-${a.severity} ${a.severity === 4 && !a.reviewAction ? 'alert-unreviewed' : ''}`}
            >
              <div className="alert-header">
                <SeverityBadge severity={a.severity} />
                <strong>{a.titleEn || a.title}</strong>
                <span className="alert-region">{a.regionId}</span>
              </div>
              <p>{a.descriptionEn || a.description}</p>
              <details>
                <summary>Remediation</summary>
                <pre className="remediation">{a.remediationEn || a.remediation}</pre>
              </details>
              <div className="alert-meta">
                <span>Triggered: {new Date(a.triggeredAt).toLocaleString()}</span>
                <span>Affected farmers: {a.affectedFarmerIds.length}</span>
              </div>

              {/* Review state */}
              {a.reviewAction ? (
                <div className="review-done">
                  ✓ Reviewed: <strong>{a.reviewAction}</strong> by {a.reviewedBy} at{' '}
                  {a.reviewTimestamp ? new Date(a.reviewTimestamp).toLocaleString() : '—'}
                </div>
              ) : a.severity === 4 ? (
                <div className="review-actions">
                  <button className="btn-ack" onClick={() => handleReview(a.id, a.regionId, 'acknowledge')}>
                    ✓ Acknowledge
                  </button>
                  <button className="btn-escalate" onClick={() => handleReview(a.id, a.regionId, 'escalate')}>
                    ⬆ Escalate
                  </button>
                  <button className="btn-dismiss" onClick={() => handleReview(a.id, a.regionId, 'dismiss')}>
                    ✕ Dismiss
                  </button>
                </div>
              ) : null}
            </div>
          ))}
          {data.alerts.length === 0 && <p className="empty-state">No alerts found.</p>}
        </div>
      )}
    </Panel>
  )
}
