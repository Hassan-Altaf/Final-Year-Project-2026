/** Shared formatting + badge-tone helpers for the authority dashboard. */

type BadgeVariant = 'neutral' | 'primary' | 'success' | 'warning' | 'danger' | 'info' | 'outline'

export const PRIORITY_TONE: Record<string, BadgeVariant> = {
  Critical: 'danger',
  High: 'warning',
  Medium: 'info',
  Low: 'neutral',
}

export const STATUS_TONE: Record<string, BadgeVariant> = {
  Submitted: 'neutral',
  Assigned: 'info',
  'In Progress': 'primary',
  Resolved: 'success',
  Closed: 'neutral',
  Escalated: 'danger',
}

export function priorityTone(priority: string): BadgeVariant {
  return PRIORITY_TONE[priority] ?? 'neutral'
}

export function statusTone(status: string): BadgeVariant {
  return STATUS_TONE[status] ?? 'neutral'
}

const OPEN_STATUSES = new Set(['Submitted', 'Assigned', 'In Progress', 'Escalated'])
export const isOpen = (status: string) => OPEN_STATUSES.has(status)

function humanizeMs(ms: number): string {
  const mins = Math.round(ms / 60000)
  if (mins < 60) return `${mins}m`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ${mins % 60}m`
  const days = Math.floor(hours / 24)
  return `${days}d ${hours % 24}h`
}

export interface SlaInfo {
  label: string
  tone: BadgeVariant
}

/** SLA countdown derived from resolution_due_at (green / amber / red). */
export function slaInfo(resolutionDueAt: string | null | undefined, status: string): SlaInfo | null {
  if (!resolutionDueAt) return null
  if (!isOpen(status)) return { label: 'Done', tone: 'success' }
  const due = new Date(resolutionDueAt).getTime()
  const diff = due - Date.now()
  if (diff <= 0) return { label: `Overdue ${humanizeMs(-diff)}`, tone: 'danger' }
  if (diff < 6 * 3600_000) return { label: `${humanizeMs(diff)} left`, tone: 'warning' }
  return { label: `${humanizeMs(diff)} left`, tone: 'success' }
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleString(undefined, {
    year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

export function relativeShort(iso: string | null | undefined): string {
  if (!iso) return '—'
  const diff = Date.now() - new Date(iso).getTime()
  if (diff < 60000) return 'just now'
  return `${humanizeMs(diff)} ago`
}
