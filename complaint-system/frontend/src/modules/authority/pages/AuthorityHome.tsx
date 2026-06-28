import { CheckCircle2, Clock, FileText, TriangleAlert } from 'lucide-react'
import { useMemo, useState, type ReactNode } from 'react'

import {
  Badge,
  Button,
  Card,
  CardContent,
  Dialog,
  DialogBody,
  DialogClose,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DataTable,
  Input,
  useToast,
  type Column,
} from '@/design-system/primitives'

type Priority = 'Low' | 'Medium' | 'High' | 'Critical'
type Status = 'Submitted' | 'In Progress' | 'Resolved'

interface Complaint {
  id: string
  type: string
  area: string
  priority: Priority
  status: Status
  createdAt: string
}

const SAMPLE: Complaint[] = [
  { id: 'LESCO-2026-00142', type: 'Power failure', area: 'Johar Town', priority: 'High', status: 'In Progress', createdAt: '2026-06-14' },
  { id: 'LESCO-2026-00141', type: 'High bill dispute', area: 'Model Town', priority: 'Medium', status: 'Submitted', createdAt: '2026-06-14' },
  { id: 'LESCO-2026-00138', type: 'Transformer spark', area: 'Garden Town', priority: 'Critical', status: 'In Progress', createdAt: '2026-06-13' },
  { id: 'LESCO-2026-00131', type: 'Faulty meter', area: 'Iqbal Town', priority: 'Low', status: 'Resolved', createdAt: '2026-06-12' },
  { id: 'LESCO-2026-00129', type: 'Voltage fluctuation', area: 'Wapda Town', priority: 'Medium', status: 'Resolved', createdAt: '2026-06-12' },
  { id: 'LESCO-2026-00124', type: 'Line breakage', area: 'Faisal Town', priority: 'High', status: 'Submitted', createdAt: '2026-06-11' },
  { id: 'LESCO-2026-00120', type: 'Power failure', area: 'Gulberg', priority: 'Critical', status: 'In Progress', createdAt: '2026-06-11' },
  { id: 'LESCO-2026-00118', type: 'New connection', area: 'DHA Phase 5', priority: 'Low', status: 'Submitted', createdAt: '2026-06-10' },
  { id: 'LESCO-2026-00115', type: 'Meter reading', area: 'Cantt', priority: 'Low', status: 'Resolved', createdAt: '2026-06-10' },
  { id: 'LESCO-2026-00111', type: 'Streetlight fault', area: 'Township', priority: 'Medium', status: 'In Progress', createdAt: '2026-06-09' },
]

const priorityVariant: Record<Priority, 'neutral' | 'info' | 'warning' | 'danger'> = {
  Low: 'neutral',
  Medium: 'info',
  High: 'warning',
  Critical: 'danger',
}
const statusVariant: Record<Status, 'neutral' | 'primary' | 'success'> = {
  Submitted: 'neutral',
  'In Progress': 'primary',
  Resolved: 'success',
}
const priorityRank: Record<Priority, number> = { Low: 0, Medium: 1, High: 2, Critical: 3 }

export function AuthorityHome() {
  const toast = useToast()
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [showEmpty, setShowEmpty] = useState(false)
  const [selected, setSelected] = useState<Complaint | null>(null)

  const data = useMemo(() => {
    if (showEmpty) return []
    const q = query.trim().toLowerCase()
    if (!q) return SAMPLE
    return SAMPLE.filter(
      (c) => c.id.toLowerCase().includes(q) || c.type.toLowerCase().includes(q) || c.area.toLowerCase().includes(q),
    )
  }, [query, showEmpty])

  const columns: Column<Complaint>[] = [
    { key: 'id', header: 'Complaint ID', accessor: (r) => r.id, sortable: true, className: 'font-medium' },
    { key: 'type', header: 'Type', accessor: (r) => r.type, sortable: true },
    { key: 'area', header: 'Area', accessor: (r) => r.area, sortable: true },
    {
      key: 'priority',
      header: 'Priority',
      accessor: (r) => priorityRank[r.priority],
      sortable: true,
      render: (r) => <Badge variant={priorityVariant[r.priority]}>{r.priority}</Badge>,
    },
    {
      key: 'status',
      header: 'Status',
      accessor: (r) => r.status,
      sortable: true,
      render: (r) => <Badge variant={statusVariant[r.status]}>{r.status}</Badge>,
    },
    { key: 'createdAt', header: 'Created', accessor: (r) => r.createdAt, sortable: true },
  ]

  const stats = [
    { label: 'Open complaints', value: 47, icon: FileText, tone: 'text-primary' },
    { label: 'Critical / High', value: 9, icon: TriangleAlert, tone: 'text-danger' },
    { label: 'Avg. response', value: '3.4h', icon: Clock, tone: 'text-info' },
    { label: 'Resolved (7d)', value: 128, icon: CheckCircle2, tone: 'text-success' },
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Authority Dashboard</h1>
          <p className="text-muted-foreground">Overview of complaints for your organization.</p>
        </div>
        <Button onClick={() => toast.info('Coming soon', 'Assignment & status updates arrive in a later phase.')}>
          Assign field team
        </Button>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <CardContent className="flex items-center justify-between p-5">
              <div>
                <div className="text-sm text-muted-foreground">{s.label}</div>
                <div className="mt-1 text-2xl font-bold">{s.value}</div>
              </div>
              <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-muted">
                <s.icon className={`h-5 w-5 ${s.tone}`} aria-hidden="true" />
              </span>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Table toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Input
          className="w-full sm:w-72"
          placeholder="Search by ID, type or area…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search complaints"
        />
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => setLoading((v) => !v)}>
            {loading ? 'Stop loading demo' : 'Demo loading'}
          </Button>
          <Button variant="outline" size="sm" onClick={() => setShowEmpty((v) => !v)}>
            {showEmpty ? 'Show data' : 'Demo empty'}
          </Button>
        </div>
      </div>

      <DataTable<Complaint>
        columns={columns}
        data={data}
        rowKey={(r) => r.id}
        loading={loading}
        onRowClick={(r) => setSelected(r)}
        emptyTitle="No complaints match"
        emptyDescription="Try a different search, or switch off the empty-state demo."
      />

      <Dialog open={selected !== null} onOpenChange={(open) => !open && setSelected(null)}>
        <DialogHeader>
          <DialogTitle>{selected?.id}</DialogTitle>
          <DialogDescription>{selected?.type}</DialogDescription>
        </DialogHeader>
        <DialogBody>
          {selected && (
            <dl className="grid grid-cols-2 gap-3 text-sm">
              <Detail label="Area" value={selected.area} />
              <Detail label="Created" value={selected.createdAt} />
              <Detail label="Priority" value={<Badge variant={priorityVariant[selected.priority]}>{selected.priority}</Badge>} />
              <Detail label="Status" value={<Badge variant={statusVariant[selected.status]}>{selected.status}</Badge>} />
            </dl>
          )}
        </DialogBody>
        <DialogFooter>
          <DialogClose>Close</DialogClose>
          <Button onClick={() => { setSelected(null); toast.success('Marked in progress (demo)') }}>
            Mark in progress
          </Button>
        </DialogFooter>
      </Dialog>
    </div>
  )
}

function Detail({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div>
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 font-medium">{value}</dd>
    </div>
  )
}
