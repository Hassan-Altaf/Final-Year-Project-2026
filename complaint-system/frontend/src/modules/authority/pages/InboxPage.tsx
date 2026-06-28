import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronDown, ChevronUp, Download, Flame, Layers, Search, ShieldAlert } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'

import {
  Badge, Button, Card, EmptyState, ErrorState, Input, Select, Skeleton,
  Table, TBody, TD, TH, THead, TR,
} from '@/design-system/primitives'
import { bulkUpdateStatus, exportComplaintsCsv, listComplaints, type ComplaintFilters } from '@/shared/api/authority'
import { useAuthStore } from '@/shared/store/authStore'

import { ComplaintDetailDrawer } from '../components/ComplaintDetailDrawer'
import { formatDateTime, priorityTone, slaInfo, statusTone } from '../lib'

const STATUS_OPTS = ['', 'Submitted', 'Assigned', 'In Progress', 'Escalated', 'Resolved', 'Closed']
const BULK_STATUS_OPTS = ['Assigned', 'In Progress', 'Resolved', 'Closed', 'Escalated']
const PRIORITY_OPTS = ['', 'Critical', 'High', 'Medium', 'Low']
const PAGE_SIZE = 10

export function InboxPage() {
  const org = useAuthStore((s) => s.user?.organization)
  const qc = useQueryClient()
  const [filters, setFilters] = useState<ComplaintFilters>({
    sort_by: 'created_at', order: 'desc', page: 1, page_size: PAGE_SIZE,
  })
  const [qInput, setQInput] = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [bulkStatus, setBulkStatus] = useState(BULK_STATUS_OPTS[1])
  const [exporting, setExporting] = useState(false)

  // Debounce the free-text search into the filter set.
  useEffect(() => {
    const t = setTimeout(() => setFilters((f) => ({ ...f, q: qInput || undefined, page: 1 })), 400)
    return () => clearTimeout(t)
  }, [qInput])

  const query = useQuery({
    queryKey: ['authority', 'complaints', filters],
    queryFn: () => listComplaints(filters),
  })

  const bulk = useMutation({
    mutationFn: () => bulkUpdateStatus([...selected], bulkStatus, 'Bulk update from inbox'),
    onSuccess: () => {
      setSelected(new Set())
      qc.invalidateQueries({ queryKey: ['authority', 'complaints'] })
    },
  })

  const patch = (p: Partial<ComplaintFilters>) => setFilters((f) => ({ ...f, page: 1, ...p }))
  const toggle = (key: 'escalated' | 'cluster_flag') =>
    setFilters((f) => ({ ...f, page: 1, [key]: f[key] ? undefined : true }))

  const sortBy = (col: string) =>
    setFilters((f) => ({
      ...f, page: 1, sort_by: col,
      order: f.sort_by === col && f.order === 'desc' ? 'asc' : 'desc',
    }))

  const total = query.data?.total ?? 0
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const page = filters.page ?? 1
  const pageIds = query.data?.items.map((c) => c.complaint_id) ?? []
  const allOnPage = pageIds.length > 0 && pageIds.every((id) => selected.has(id))

  const toggleRow = (id: string) =>
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })

  const toggleAllOnPage = () => {
    if (allOnPage) setSelected((prev) => {
      const next = new Set(prev)
      pageIds.forEach((id) => next.delete(id))
      return next
    })
    else setSelected((prev) => new Set([...prev, ...pageIds]))
  }

  const onExport = async () => {
    setExporting(true)
    try {
      const blob = await exportComplaintsCsv(filters)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `complaints-${new Date().toISOString().slice(0, 10)}.csv`
      a.click()
      URL.revokeObjectURL(url)
    } finally {
      setExporting(false)
    }
  }

  const SortHead = ({ col, children }: { col: string; children: ReactNode }) => (
    <button type="button" onClick={() => sortBy(col)} className="inline-flex items-center gap-1 hover:text-foreground">
      {children}
      {filters.sort_by === col && (filters.order === 'desc' ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronUp className="h-3.5 w-3.5" />)}
    </button>
  )

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Complaints inbox</h1>
        <p className="mt-1 text-sm text-muted-foreground">{org ? `${org} — ` : ''}{total} matching</p>
      </div>

      {/* Filters */}
      <Card className="flex flex-wrap items-center gap-3 p-4">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="pl-9"
            placeholder="Search by ID, type or description…"
            value={qInput}
            onChange={(e) => setQInput(e.target.value)}
          />
        </div>
        <Select
          className="w-40" aria-label="Filter by status" placeholder="Any status" value={filters.status ?? ''}
          onChange={(e) => patch({ status: e.target.value || undefined })}
          options={STATUS_OPTS.map((s) => ({ label: s || 'Any status', value: s }))}
        />
        <Select
          className="w-40" aria-label="Filter by priority" placeholder="Any priority" value={filters.priority ?? ''}
          onChange={(e) => patch({ priority: e.target.value || undefined })}
          options={PRIORITY_OPTS.map((p) => ({ label: p || 'Any priority', value: p }))}
        />
        <Button
          size="sm" variant={filters.escalated ? 'danger' : 'outline'}
          leftIcon={<ShieldAlert className="h-4 w-4" />} onClick={() => toggle('escalated')}
        >
          Escalated
        </Button>
        <Button
          size="sm" variant={filters.cluster_flag ? 'secondary' : 'outline'}
          leftIcon={<Layers className="h-4 w-4" />} onClick={() => toggle('cluster_flag')}
        >
          Cluster
        </Button>
        <Button size="sm" variant="outline" leftIcon={<Download className="h-4 w-4" />} loading={exporting} onClick={onExport}>
          Export CSV
        </Button>
      </Card>

      {selected.size > 0 && (
        <Card className="flex flex-wrap items-center gap-3 border-primary/30 bg-primary/5 p-4">
          <span className="text-sm font-medium">{selected.size} selected</span>
          <Select
            className="w-44"
            value={bulkStatus}
            onChange={(e) => setBulkStatus(e.target.value)}
            options={BULK_STATUS_OPTS.map((s) => ({ label: s, value: s }))}
          />
          <Button size="sm" loading={bulk.isPending} onClick={() => bulk.mutate()}>
            Apply status
          </Button>
          <Button size="sm" variant="ghost" onClick={() => setSelected(new Set())}>
            Clear
          </Button>
        </Card>
      )}

      {query.isError && <ErrorState description="Could not load complaints." onRetry={() => query.refetch()} />}

      {!query.isError && (
        <Card className="overflow-hidden">
          <Table>
            <THead>
              <TR className="hover:bg-transparent">
                <TH className="w-10">
                  <input
                    type="checkbox"
                    aria-label="Select all on page"
                    checked={allOnPage}
                    onChange={toggleAllOnPage}
                    className="h-4 w-4 rounded border-border"
                  />
                </TH>
                <TH>ID</TH>
                <TH>Type</TH>
                <TH><SortHead col="priority">Priority</SortHead></TH>
                <TH><SortHead col="status">Status</SortHead></TH>
                <TH><SortHead col="resolution_due_at">SLA</SortHead></TH>
                <TH>Team</TH>
                <TH><SortHead col="created_at">Created</SortHead></TH>
              </TR>
            </THead>
            <TBody>
              {query.isLoading
                ? Array.from({ length: 6 }).map((_, i) => (
                    <TR key={i} className="hover:bg-transparent">
                      {Array.from({ length: 8 }).map((__, j) => <TD key={j}><Skeleton className="h-4 w-2/3" /></TD>)}
                    </TR>
                  ))
                : query.data?.items.map((c) => {
                    const sla = slaInfo(c.resolution_due_at, c.status)
                    return (
                      <TR
                        key={c.complaint_id}
                        onClick={() => setSelectedId(c.complaint_id)}
                        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setSelectedId(c.complaint_id) } }}
                        tabIndex={0}
                        aria-label={`Open complaint ${c.complaint_id}`}
                        className="cursor-pointer focus-visible:bg-muted/50 focus-visible:outline-none"
                      >
                        <TD onClick={(e) => e.stopPropagation()}>
                          <input
                            type="checkbox"
                            aria-label={`Select ${c.complaint_id}`}
                            checked={selected.has(c.complaint_id)}
                            onChange={() => toggleRow(c.complaint_id)}
                            className="h-4 w-4 rounded border-border"
                          />
                        </TD>
                        <TD className="font-medium">
                          <span className="flex items-center gap-1">
                            {c.complaint_id}
                            {c.emergency && <Flame className="h-3.5 w-3.5 text-danger" aria-label="emergency" />}
                            {c.cluster_flag && <Layers className="h-3.5 w-3.5 text-warning-foreground" aria-label="cluster" />}
                          </span>
                        </TD>
                        <TD className="text-muted-foreground">{c.type_label || c.type}</TD>
                        <TD><Badge variant={priorityTone(c.priority)}>{c.priority}</Badge></TD>
                        <TD><Badge variant={statusTone(c.status)}>{c.status}</Badge></TD>
                        <TD>{sla ? <Badge variant={sla.tone}>{sla.label}</Badge> : <span className="text-muted-foreground">—</span>}</TD>
                        <TD className="text-muted-foreground">{c.assigned_team_name ?? '—'}</TD>
                        <TD className="whitespace-nowrap text-muted-foreground">{formatDateTime(c.created_at)}</TD>
                      </TR>
                    )
                  })}
            </TBody>
          </Table>

          {!query.isLoading && total === 0 && (
            <EmptyState title="No complaints match" description="Try clearing filters or broadening your search." />
          )}

          {total > 0 && (
            <div className="flex items-center justify-between gap-4 border-t border-border px-4 py-3 text-sm">
              <span className="text-muted-foreground">Page {page} of {pageCount} · {total} records</span>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => patch({ page: page - 1 })}>Previous</Button>
                <Button variant="outline" size="sm" disabled={page >= pageCount} onClick={() => patch({ page: page + 1 })}>Next</Button>
              </div>
            </div>
          )}
        </Card>
      )}

      <ComplaintDetailDrawer
        complaintId={selectedId}
        onClose={() => setSelectedId(null)}
        onChanged={() => query.refetch()}
      />
    </div>
  )
}
