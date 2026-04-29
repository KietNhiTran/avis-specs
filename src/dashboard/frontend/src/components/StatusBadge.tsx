/* Reusable status badge with colour-coded indicators. */

import type { AgentStatus, HealthStatus } from '../types'

const HEALTH_COLORS: Record<HealthStatus, { bg: string; label: string }> = {
  healthy:     { bg: '#22c55e', label: '🟢 Healthy' },
  degraded:    { bg: '#eab308', label: '🟡 Degraded' },
  unavailable: { bg: '#ef4444', label: '🔴 Unavailable' },
}

const AGENT_COLORS: Record<AgentStatus, { bg: string; label: string }> = {
  active:      { bg: '#22c55e', label: '🟢 Active' },
  degraded:    { bg: '#eab308', label: '🟡 Degraded' },
  unavailable: { bg: '#ef4444', label: '🔴 Unavailable' },
  planned:     { bg: '#9ca3af', label: '⚪ Planned' },
}

const SEVERITY_COLORS: Record<number, { bg: string; label: string }> = {
  1: { bg: '#22c55e', label: '🟢 Low' },
  2: { bg: '#eab308', label: '🟡 Moderate' },
  3: { bg: '#f97316', label: '🟠 High' },
  4: { bg: '#ef4444', label: '🔴 Critical' },
}

const CONSENT_COLORS: Record<string, string> = {
  'criteria-gathering': '🔵',
  'consent-requested':  '🟡',
  'consent-granted':    '🟢',
  'consent-denied':     '🔴',
  'expired':            '⚪',
  'disclosed':          '✅',
}

interface BadgeProps {
  style?: React.CSSProperties
  children: React.ReactNode
  bg?: string
  ariaLabel?: string
}

function Badge({ children, bg = '#6b7280', style, ariaLabel }: BadgeProps) {
  return (
    <span
      role="status"
      aria-label={ariaLabel}
      style={{
        display: 'inline-block',
        padding: '2px 8px',
        borderRadius: 4,
        fontSize: 12,
        fontWeight: 600,
        color: '#fff',
        backgroundColor: bg,
        ...style,
      }}
    >
      {children}
    </span>
  )
}

export function HealthBadge({ status }: { status: HealthStatus }) {
  const c = HEALTH_COLORS[status] ?? HEALTH_COLORS.unavailable
  return <Badge bg={c.bg} ariaLabel={c.label}>{c.label}</Badge>
}

export function AgentBadge({ status }: { status: AgentStatus }) {
  const c = AGENT_COLORS[status] ?? AGENT_COLORS.planned
  return <Badge bg={c.bg} ariaLabel={c.label}>{c.label}</Badge>
}

export function SeverityBadge({ severity }: { severity: number }) {
  const c = SEVERITY_COLORS[severity] ?? SEVERITY_COLORS[1]
  return <Badge bg={c.bg} ariaLabel={c.label}>{c.label}</Badge>
}

export function ConsentBadge({ status }: { status: string }) {
  const icon = CONSENT_COLORS[status] ?? '❓'
  return <span title={status}>{icon} {status}</span>
}
