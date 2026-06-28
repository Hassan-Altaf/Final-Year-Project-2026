import { useQuery } from '@tanstack/react-query'
import { useMemo, useState } from 'react'

import {
  Badge, Button, Card, EmptyState, ErrorState, Input, Select, Skeleton,
  Table, TBody, TD, TH, THead, TR,
} from '@/design-system/primitives'
import { adminLogs, kbAudit, listOrganizations } from '@/shared/api/admin'

import { formatDateTime } from '@/modules/authority/lib'

interface LogRow {
  key: string
  source: 'Account' | 'Knowledge Base'
  action: string
  actor: string
  orgId: number | null
  detail: string
  at: string
}

const PAGE_SIZE = 15

export function LogsPage() {
  const [source, setSource] = useState('')
  const [action, setAction] = useState('')
  const [orgId, setOrgId] = useState('')
  const [since, setSince] = useState('')
  const [page, setPage] = useState(0)

  const orgs = useQuery({ queryKey: ['admin', 'organizations'], queryFn: listOrganizations })
  const accounts = useQuery({ queryKey: ['admin', 'admin-logs'], queryFn: () => adminLogs() })
  const kb = useQuery({ queryKey: ['admin', 'kb-audit'], queryFn: kbAudit })

  const orgName = (id: number | null) =>
    id == null ? '—' : (orgs.data?.find((o) => o.id === id)?.short_name ?? `#${id}`)

  const rows = useMemo<LogRow[]>(() => {
    const a: LogRow[] = (accounts.data ?? []).map((l) => ({
      key: `a-${l.id}`, source: 'Account', action: l.action,
      actor: l.actor_role ? `${l.actor_role}${l.actor_id ? ` #${l.actor_id}` : ''}` : 'system',
      orgId: l.org_id ?? null, detail: l.detail ?? '', at: l.created_at,
    }))
    const k: LogRow[] = (kb.data ?? []).map((l) => ({
      key: `k-${l.id}`, source: 'Knowledge Base', action: l.action,
      actor: l.actor_role ? `${l.actor_role}${l.actor_id ? ` #${l.actor_id}` : ''}` : 'system',
      orgId: l.org_id, detail: l.detail ?? '', at: l.created_at,
    }))
    return [...a, ...k].sort((x, y) => y.at.localeCompare(x.at))
  }, [accounts.data, kb.data])

  const actionsList = useMemo(() => Array.from(new Set(rows.map((r) => r.action))).sort(), [rows])

  const filtered = useMemo(() => rows.filter((r) =>
    (!source || r.source === source) &&
    (!action || r.action === action) &&
    (!orgId || r.orgId === Number(orgId)) &&
    (!since || r.at >= since),
  ), [rows, source, action, orgId, since])

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const safePage = Math.min(page, pageCount - 1)
  const pageRows = filtered.slice(safePage * PAGE_SIZE, safePage * PAGE_SIZE + PAGE_SIZE)
  const resetPage = () => setPage(0)

  const bothFailed = accounts.isError && kb.isError
  const loading = accounts.isLoading || kb.isLoading

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Activity logs</h1>
        <p className="mt-1 text-sm text-muted-foreground">Admin account actions + knowledge-base audit (FR-30)</p>
      </div>

      <Card className="flex flex-wrap items-center gap-3 p-4">
        <Select className="w-48" aria-label="Filter by source" value={source} onChange={(e) => { setSource(e.target.value); resetPage() }}
          options={[{ label: 'All sources', value: '' }, { label: 'Account', value: 'Account' }, { label: 'Knowledge Base', value: 'Knowledge Base' }]} />
        <Select className="w-52" aria-label="Filter by action" value={action} onChange={(e) => { setAction(e.target.value); resetPage() }}
          options={[{ label: 'Any action', value: '' }, ...actionsList.map((a) => ({ label: a, value: a }))]} />
        <Select className="w-48" aria-label="Filter by organization" value={orgId} onChange={(e) => { setOrgId(e.target.value); resetPage() }}
          options={[{ label: 'Any organization', value: '' }, ...(orgs.data ?? []).map((o) => ({ label: o.short_name, value: String(o.id) }))]} />
        <Input type="date" className="w-44" value={since} onChange={(e) => { setSince(e.target.value); resetPage() }} aria-label="Since date" />
      </Card>

      {bothFailed ? (
        <ErrorState description="Could not load activity logs." onRetry={() => { accounts.refetch(); kb.refetch() }} />
      ) : (
        <Card className="overflow-hidden">
          <Table>
            <THead>
              <TR className="hover:bg-transparent">
                <TH>When</TH><TH>Source</TH><TH>Action</TH><TH>Actor</TH><TH>Org</TH><TH>Detail</TH>
              </TR>
            </THead>
            <TBody>
              {loading
                ? Array.from({ length: 6 }).map((_, i) => (
                    <TR key={i} className="hover:bg-transparent">
                      {Array.from({ length: 6 }).map((__, j) => <TD key={j}><Skeleton className="h-4 w-2/3" /></TD>)}
                    </TR>
                  ))
                : pageRows.map((r) => (
                    <TR key={r.key}>
                      <TD className="whitespace-nowrap text-muted-foreground">{formatDateTime(r.at)}</TD>
                      <TD><Badge variant={r.source === 'Account' ? 'primary' : 'info'}>{r.source}</Badge></TD>
                      <TD className="font-medium">{r.action}</TD>
                      <TD className="text-muted-foreground">{r.actor}</TD>
                      <TD className="text-muted-foreground">{orgName(r.orgId)}</TD>
                      <TD className="text-muted-foreground">{r.detail || '—'}</TD>
                    </TR>
                  ))}
            </TBody>
          </Table>

          {!loading && filtered.length === 0 && (
            <EmptyState title="No log entries" description="Admin actions and KB changes will appear here." />
          )}
          {filtered.length > PAGE_SIZE && (
            <div className="flex items-center justify-between gap-4 border-t border-border px-4 py-3 text-sm">
              <span className="text-muted-foreground">Page {safePage + 1} of {pageCount} · {filtered.length} entries</span>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" disabled={safePage === 0} onClick={() => setPage((p) => Math.max(0, p - 1))}>Previous</Button>
                <Button variant="outline" size="sm" disabled={safePage >= pageCount - 1} onClick={() => setPage((p) => p + 1)}>Next</Button>
              </div>
            </div>
          )}
        </Card>
      )}
    </div>
  )
}
