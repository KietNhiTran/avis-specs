import { useState } from 'react'
import { AgentRegistryPanel } from './panels/AgentRegistryPanel'
import { ClimateAlertsPanel } from './panels/ClimateAlertsPanel'
import { ConversationsPanel } from './panels/ConversationsPanel'
import { OrchestrationFlowPanel } from './panels/OrchestrationFlowPanel'
import { SystemHealthPanel } from './panels/SystemHealthPanel'

type Tab = 'health' | 'agents' | 'alerts' | 'conversations' | 'orchestration'

const TABS: { id: Tab; label: string }[] = [
  { id: 'health', label: '🏥 System Health' },
  { id: 'agents', label: '🤖 Agent Registry' },
  { id: 'alerts', label: '⚡ Climate Alerts' },
  { id: 'conversations', label: '💬 Conversations' },
  { id: 'orchestration', label: '🔀 Orchestration Flow' },
]

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>('health')

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>AVIS Operations Dashboard</h1>
      </header>
      <nav className="dashboard-nav">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            className={`nav-tab ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </nav>
      <main className="dashboard-main">
        {activeTab === 'health' && <SystemHealthPanel />}
        {activeTab === 'agents' && <AgentRegistryPanel />}
        {activeTab === 'alerts' && <ClimateAlertsPanel />}
        {activeTab === 'conversations' && <ConversationsPanel />}
        {activeTab === 'orchestration' && <OrchestrationFlowPanel />}
      </main>
    </div>
  )
}
