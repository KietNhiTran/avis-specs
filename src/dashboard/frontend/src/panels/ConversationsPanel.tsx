/* Conversations & Matching Panel (#67) — conversations, matching activity, farmer drill-down. */

import { useCallback, useState } from 'react'
import { fetchConversations, fetchFarmerHistory, fetchMatchingActivity } from '../api'
import { Panel } from '../components/Panel'
import { ConsentBadge } from '../components/StatusBadge'
import { usePolling } from '../hooks/usePolling'
import type { FarmerHistoryResponse } from '../types'

export function ConversationsPanel() {
  const convoFetcher = useCallback(() => fetchConversations(), [])
  const matchFetcher = useCallback(() => fetchMatchingActivity(), [])
  const convos = usePolling(convoFetcher)
  const matches = usePolling(matchFetcher)

  const [selectedFarmer, setSelectedFarmer] = useState<string | null>(null)
  const [farmerHistory, setFarmerHistory] = useState<FarmerHistoryResponse | null>(null)
  const [historyLoading, setHistoryLoading] = useState(false)

  const openFarmerHistory = async (farmerId: string) => {
    setSelectedFarmer(farmerId)
    setHistoryLoading(true)
    try {
      const data = await fetchFarmerHistory(farmerId)
      setFarmerHistory(data)
    } catch {
      setFarmerHistory(null)
    } finally {
      setHistoryLoading(false)
    }
  }

  return (
    <>
      <Panel
        title="Recent Conversations"
        loading={convos.loading}
        error={convos.error}
        lastRefreshed={convos.lastRefreshed}
        onRefresh={convos.refresh}
      >
        {convos.data && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Farmer</th>
                <th>Region</th>
                <th>Started</th>
                <th>Last Message</th>
                <th>Status</th>
                <th>Turns</th>
              </tr>
            </thead>
            <tbody>
              {convos.data.conversations.map((c) => (
                <tr key={c.id}>
                  <td>
                    <button className="link-btn" onClick={() => openFarmerHistory(c.farmerId)}>
                      {c.farmerId}
                    </button>
                  </td>
                  <td>{c.regionId}</td>
                  <td>{new Date(c.startedAt).toLocaleString()}</td>
                  <td>{new Date(c.lastMessageAt).toLocaleString()}</td>
                  <td>{c.status}</td>
                  <td>{c.turnCount}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      <Panel
        title="Matching Activity"
        loading={matches.loading}
        error={matches.error}
        lastRefreshed={matches.lastRefreshed}
        onRefresh={matches.refresh}
      >
        {matches.data && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Match</th>
                <th>Farmer</th>
                <th>Buyer</th>
                <th>Variety</th>
                <th>Score</th>
                <th>Consent</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {matches.data.matches.map((m) => (
                <tr key={m.id}>
                  <td>{m.matchId}</td>
                  <td>
                    <button className="link-btn" onClick={() => openFarmerHistory(m.farmerId)}>
                      {m.farmerId}
                    </button>
                  </td>
                  <td>{m.buyerId || '—'}</td>
                  <td>{m.varietyName}</td>
                  <td>{(m.matchScore * 100).toFixed(0)}%</td>
                  <td><ConsentBadge status={m.consentStatus} /></td>
                  <td>{m.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      {/* Farmer drill-down modal */}
      {selectedFarmer && (
        <div className="modal-overlay" onClick={() => setSelectedFarmer(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Farmer History: {selectedFarmer}</h3>
              <button onClick={() => setSelectedFarmer(null)}>✕</button>
            </div>
            {historyLoading ? (
              <div className="loading-skeleton">Loading…</div>
            ) : farmerHistory ? (
              <div className="farmer-history">
                <h4>Conversations ({farmerHistory.conversations.length})</h4>
                {farmerHistory.conversations.map((c) => (
                  <div key={c.id} className="history-item">
                    {c.status} — {c.turnCount} turns — {new Date(c.lastMessageAt).toLocaleString()}
                  </div>
                ))}
                <h4>Matches ({farmerHistory.matches.length})</h4>
                {farmerHistory.matches.map((m) => (
                  <div key={m.id} className="history-item">
                    {m.varietyName} → {m.buyerId || 'pending'} — <ConsentBadge status={m.consentStatus} />
                  </div>
                ))}
              </div>
            ) : (
              <p>No data found.</p>
            )}
          </div>
        </div>
      )}
    </>
  )
}
