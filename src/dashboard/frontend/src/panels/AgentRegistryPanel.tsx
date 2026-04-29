/* Agent Registry Panel (#65) — displays all registered agents with status badges. */

import { useCallback } from 'react'
import { fetchAgentRegistry } from '../api'
import { Panel } from '../components/Panel'
import { AgentBadge } from '../components/StatusBadge'
import { usePolling } from '../hooks/usePolling'

function timeAgo(iso: string): string {
  if (!iso) return '—'
  const diff = Date.now() - new Date(iso).getTime()
  const mins = Math.floor(diff / 60_000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  return `${hrs}h ${mins % 60}m ago`
}

export function AgentRegistryPanel() {
  const fetcher = useCallback(() => fetchAgentRegistry(), [])
  const { data, error, loading, lastRefreshed, refresh } = usePolling(fetcher)

  return (
    <Panel
      title="Agent Registry"
      loading={loading}
      error={error}
      lastRefreshed={lastRefreshed}
      onRefresh={refresh}
    >
      {data && (
        <div className="card-grid">
          {data.agents.map((agent) => {
            const stale = agent.lastHeartbeat &&
              (Date.now() - new Date(agent.lastHeartbeat).getTime()) > 5 * 60_000

            return (
              <div
                key={agent.id}
                className={`card ${agent.status === 'planned' ? 'card-planned' : ''} ${stale ? 'card-stale' : ''}`}
              >
                <div className="card-header">
                  <strong>{agent.name}</strong>
                  <AgentBadge status={agent.status} />
                </div>
                <p className="card-desc">{agent.description}</p>
                <div className="card-meta">
                  <span>v{agent.version}</span>
                  <span>ID: {agent.agentId}</span>
                </div>
                <div className="card-caps">
                  {agent.capabilities.map((c) => (
                    <span key={c} className="chip">{c}</span>
                  ))}
                </div>
                <div className="card-footer">
                  <span className={stale ? 'stale-warning' : ''}>
                    Last heartbeat: {timeAgo(agent.lastHeartbeat)}
                    {stale && ' ⚠ stale'}
                  </span>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </Panel>
  )
}
