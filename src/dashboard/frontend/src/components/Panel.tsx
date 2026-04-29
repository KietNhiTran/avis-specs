/* Panel wrapper — card layout with title, loading/error states, and refresh info. */

interface PanelProps {
  title: string
  loading?: boolean
  error?: string | null
  lastRefreshed?: Date | null
  onRefresh?: () => void
  badge?: React.ReactNode
  children: React.ReactNode
}

export function Panel({ title, loading, error, lastRefreshed, onRefresh, badge, children }: PanelProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>{title} {badge}</h2>
        <div className="panel-meta">
          {lastRefreshed && (
            <span className="last-refreshed">
              Last refreshed: {lastRefreshed.toLocaleTimeString()}
            </span>
          )}
          {onRefresh && (
            <button className="btn-refresh" onClick={onRefresh} disabled={loading}>
              ↻ Refresh
            </button>
          )}
        </div>
      </div>
      {loading && !error && <div className="loading-skeleton">Loading…</div>}
      {error && (
        <div className="error-state">
          <p>⚠ {error}</p>
          {onRefresh && <button onClick={onRefresh}>Retry</button>}
        </div>
      )}
      {!loading && !error && children}
    </section>
  )
}
