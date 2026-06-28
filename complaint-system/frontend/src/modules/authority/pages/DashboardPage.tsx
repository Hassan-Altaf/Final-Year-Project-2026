import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, ArrowUpRight, Clock, Inbox, ShieldAlert } from 'lucide-react'
import { Link } from 'react-router-dom'

import { Badge, Card, CardContent, CardHeader, CardTitle, ErrorState, Skeleton } from '@/design-system/primitives'
import { complaintStats, type ComplaintStats } from '@/shared/api/authority'
import { getOrgBrand } from '@/shared/assets/logo'
import { useAuthStore } from '@/shared/store/authStore'
import { cn } from '@/shared/utils/cn'

import { TrendChart } from '../components/TrendChart'
import { priorityTone, statusTone } from '../lib'

const PRIORITY_ORDER = ['Critical', 'High', 'Medium', 'Low']
const STATUS_ORDER = ['Submitted', 'Assigned', 'In Progress', 'Escalated', 'Resolved', 'Closed']

export function DashboardPage() {
  const org = useAuthStore((s) => s.user?.organization)
  const brand = getOrgBrand(org)
  const OrgLogo = brand?.logo
  const query = useQuery({ queryKey: ['authority', 'stats'], queryFn: complaintStats, refetchInterval: 30_000 })

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex items-start gap-3">
          {OrgLogo && (
            <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl border border-border bg-card p-1 shadow-sm">
              <OrgLogo className="h-12 w-12" />
            </span>
          )}
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Operations dashboard</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {org ? `${org} — your organization's complaints` : 'Your organization’s complaints'}
            </p>
          </div>
        </div>
        <Link to="/authority/complaints">
          <Badge variant="outline" className="cursor-pointer gap-1">
            Open inbox <ArrowUpRight className="h-3.5 w-3.5" />
          </Badge>
        </Link>
      </div>

      {query.isError && <ErrorState description="Could not load dashboard statistics." onRetry={() => query.refetch()} />}

      {query.isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-28 rounded-xl" />)}
        </div>
      )}

      {query.data && <Stats stats={query.data} />}
    </div>
  )
}

function Stats({ stats }: { stats: ComplaintStats }) {
  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Open complaints" value={stats.total_open} icon={Inbox} tone="primary" />
        <StatCard label="Escalated" value={stats.escalated} icon={ShieldAlert} tone="danger" />
        <StatCard label="SLA at risk" value={stats.sla_at_risk} icon={Clock} tone="warning" />
        <StatCard label="SLA breached" value={stats.sla_breached} icon={AlertTriangle} tone="danger" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader><CardTitle>New complaints — last 7 days</CardTitle></CardHeader>
          <CardContent><TrendChart data={stats.trend} /></CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>By priority</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {PRIORITY_ORDER.map((p) => (
              <Breakdown key={p} label={p} tone={priorityTone(p)} value={stats.by_priority[p] ?? 0} total={stats.total} />
            ))}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>By status</CardTitle></CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {STATUS_ORDER.map((s) => (
            <div key={s} className="flex items-center justify-between rounded-lg border border-border px-3 py-2">
              <Badge variant={statusTone(s)}>{s}</Badge>
              <span className="text-lg font-semibold tabular-nums">{stats.by_status[s] ?? 0}</span>
            </div>
          ))}
        </CardContent>
      </Card>
    </>
  )
}

const TONE_BG: Record<string, string> = {
  primary: 'bg-primary/10 text-primary',
  danger: 'bg-danger/10 text-danger',
  warning: 'bg-warning/15 text-warning-foreground',
}

function StatCard({ label, value, icon: Icon, tone }: {
  label: string; value: number; icon: typeof Inbox; tone: 'primary' | 'danger' | 'warning'
}) {
  return (
    <Card>
      <CardContent className="flex items-center gap-4 p-5">
        <span className={cn('flex h-12 w-12 items-center justify-center rounded-xl', TONE_BG[tone])}>
          <Icon className="h-6 w-6" />
        </span>
        <div>
          <div className="text-3xl font-bold tracking-tight tabular-nums">{value}</div>
          <div className="text-sm text-muted-foreground">{label}</div>
        </div>
      </CardContent>
    </Card>
  )
}

function Breakdown({ label, tone, value, total }: {
  label: string; tone: ReturnType<typeof priorityTone>; value: number; total: number
}) {
  const pct = total > 0 ? Math.round((value / total) * 100) : 0
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-sm">
        <Badge variant={tone}>{label}</Badge>
        <span className="tabular-nums text-muted-foreground">{value}</span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
        <div className="h-full rounded-full bg-primary/60" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}
