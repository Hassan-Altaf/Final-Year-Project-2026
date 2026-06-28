import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, Building2, FileStack, Gauge, Inbox, Layers, ShieldAlert, Star } from 'lucide-react'

import {
  Badge, Card, CardContent, CardHeader, CardTitle, ErrorState, Skeleton,
} from '@/design-system/primitives'
import { adminOverview, type OrgOverview } from '@/shared/api/admin'
import { getAnalytics, type Analytics } from '@/shared/api/analytics'
import { cn } from '@/shared/utils/cn'

import { priorityTone } from '@/modules/authority/lib'

const PRIORITY_ORDER = ['Critical', 'High', 'Medium', 'Low']

export function AdminOverviewPage() {
  const query = useQuery({ queryKey: ['admin', 'overview'], queryFn: adminOverview, refetchInterval: 30_000 })
  const analytics = useQuery({ queryKey: ['admin', 'analytics'], queryFn: () => getAnalytics() })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">System overview</h1>
        <p className="mt-1 text-sm text-muted-foreground">All organizations at a glance.</p>
      </div>

      {query.isError && <ErrorState description="Could not load the system overview." onRetry={() => query.refetch()} />}
      {query.isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-24 rounded-xl" />)}
        </div>
      )}

      {query.data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <Kpi label="Organizations" value={query.data.organization_count} icon={Building2} tone="primary" />
            <Kpi label="Complaints" value={query.data.total_complaints} icon={Inbox} tone="primary" />
            <Kpi label="Open" value={query.data.total_open} icon={Inbox} tone="info" />
            <Kpi label="Escalated" value={query.data.total_escalated} icon={ShieldAlert} tone="danger" />
            <Kpi label="SLA breached" value={query.data.total_sla_breached} icon={AlertTriangle} tone="danger" />
            <Kpi label="KB documents" value={query.data.total_kb_documents} icon={FileStack} tone="info" />
          </div>

          <div>
            <h2 className="mb-3 text-lg font-semibold">By organization</h2>
            <div className="grid gap-4 md:grid-cols-2">
              {query.data.organizations.map((o) => <OrgCard key={o.org_id} org={o} />)}
            </div>
          </div>

          {analytics.data && <SatisfactionSection data={analytics.data} />}
        </>
      )}
    </div>
  )
}

function SatisfactionSection({ data }: { data: Analytics }) {
  const { satisfaction, sla, resolution } = data
  return (
    <div>
      <h2 className="mb-3 text-lg font-semibold">Satisfaction &amp; performance</h2>
      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-warning/15 text-warning-foreground"><Star className="h-5 w-5" /></span>
            <div>
              <div className="text-2xl font-bold tabular-nums">{satisfaction.average.toFixed(1)}<span className="text-base text-muted-foreground">/5</span></div>
              <div className="text-xs text-muted-foreground">avg satisfaction ({satisfaction.count})</div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary"><Gauge className="h-5 w-5" /></span>
            <div>
              <div className="text-2xl font-bold tabular-nums">{Math.round(sla.met_rate * 100)}%</div>
              <div className="text-xs text-muted-foreground">SLA met ({sla.met}/{sla.resolved})</div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center gap-3 p-5">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-info/10 text-info"><Star className="h-5 w-5" /></span>
            <div>
              <div className="text-2xl font-bold tabular-nums">{resolution.avg_hours.toFixed(1)}h</div>
              <div className="text-xs text-muted-foreground">avg resolution time</div>
            </div>
          </CardContent>
        </Card>
      </div>
      {satisfaction.by_org.length > 0 && (
        <Card className="mt-4">
          <CardHeader><CardTitle>Satisfaction by organization</CardTitle></CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {satisfaction.by_org.map((o) => (
              <div key={o.label} className="flex items-center justify-between rounded-lg border border-border px-3 py-2">
                <Badge variant="primary">{o.label}</Badge>
                <span className="flex items-center gap-1 text-sm font-semibold">
                  {o.average.toFixed(1)} <Star className="h-3.5 w-3.5 fill-warning text-warning" />
                  <span className="text-xs font-normal text-muted-foreground">({o.count})</span>
                </span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  )
}

const TONE: Record<string, string> = {
  primary: 'bg-primary/10 text-primary',
  info: 'bg-info/10 text-info',
  danger: 'bg-danger/10 text-danger',
}

function Kpi({ label, value, icon: Icon, tone }: {
  label: string; value: number; icon: typeof Inbox; tone: 'primary' | 'info' | 'danger'
}) {
  return (
    <Card>
      <CardContent className="flex items-center gap-3 p-4">
        <span className={cn('flex h-10 w-10 items-center justify-center rounded-lg', TONE[tone])}>
          <Icon className="h-5 w-5" />
        </span>
        <div>
          <div className="text-2xl font-bold tabular-nums">{value}</div>
          <div className="text-xs text-muted-foreground">{label}</div>
        </div>
      </CardContent>
    </Card>
  )
}

function OrgCard({ org }: { org: OrgOverview }) {
  const maxP = Math.max(1, ...PRIORITY_ORDER.map((p) => org.by_priority[p] ?? 0))
  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">{org.short_name}</CardTitle>
          <Badge variant="outline">{org.domain}</Badge>
        </div>
        <p className="text-xs text-muted-foreground">{org.name}</p>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-4 gap-2 text-center">
          <Metric label="Open" value={org.total_open} />
          <Metric label="Escalated" value={org.escalated} tone={org.escalated ? 'text-danger' : undefined} />
          <Metric label="Breached" value={org.sla_breached} tone={org.sla_breached ? 'text-danger' : undefined} />
          <Metric label="KB docs" value={org.kb_documents} />
        </div>
        <div className="space-y-1.5">
          {PRIORITY_ORDER.map((p) => {
            const v = org.by_priority[p] ?? 0
            return (
              <div key={p} className="flex items-center gap-2">
                <Badge variant={priorityTone(p)} className="w-20 justify-center">{p}</Badge>
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted">
                  <div className="h-full rounded-full bg-primary/60" style={{ width: `${(v / maxP) * 100}%` }} />
                </div>
                <span className="w-6 text-right text-xs tabular-nums text-muted-foreground">{v}</span>
              </div>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
}

function Metric({ label, value, tone }: { label: string; value: number; tone?: string }) {
  return (
    <div>
      <div className={cn('text-xl font-bold tabular-nums', tone)}>{value}</div>
      <div className="text-xs text-muted-foreground">{label}</div>
    </div>
  )
}
