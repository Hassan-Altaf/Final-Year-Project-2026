import { useQuery } from '@tanstack/react-query'
import { Clock, Download, Gauge, Star } from 'lucide-react'
import { useState } from 'react'

import {
  Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState, ErrorState, Input, Select, Skeleton,
} from '@/design-system/primitives'
import { exportAnalyticsCsv, getAnalytics, type Analytics, type AnalyticsFilters } from '@/shared/api/analytics'
import { StarRating } from '@/modules/citizen/components/StarRating'
import { cn } from '@/shared/utils/cn'

import { TrendChart } from '../components/TrendChart'

const PRIORITY_OPTS = ['', 'Critical', 'High', 'Medium', 'Low']

export function AnalyticsPage() {
  const [filters, setFilters] = useState<AnalyticsFilters>({})
  const [exporting, setExporting] = useState(false)

  const query = useQuery({
    queryKey: ['authority', 'analytics', filters],
    queryFn: () => getAnalytics(filters),
    refetchInterval: 60_000,
  })

  const onExport = async () => {
    setExporting(true)
    try {
      const blob = await exportAnalyticsCsv(filters)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `analytics-${new Date().toISOString().slice(0, 10)}.csv`
      a.click()
      URL.revokeObjectURL(url)
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analytics</h1>
          <p className="mt-1 text-sm text-muted-foreground">Satisfaction, resolution performance and SLA compliance.</p>
        </div>
        <Button variant="outline" size="sm" leftIcon={<Download className="h-4 w-4" />} loading={exporting} onClick={onExport}>
          Export CSV
        </Button>
      </div>

      <Card className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5">
        <Input
          type="date"
          label="From"
          value={filters.date_from ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, date_from: e.target.value || undefined }))}
        />
        <Input
          type="date"
          label="To"
          value={filters.date_to ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, date_to: e.target.value || undefined }))}
        />
        <Select
          label="Priority"
          placeholder="Any"
          value={filters.priority ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, priority: e.target.value || undefined }))}
          options={PRIORITY_OPTS.map((p) => ({ label: p || 'Any', value: p }))}
        />
        <Input
          label="Type"
          placeholder="e.g. outage"
          value={filters.type ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, type: e.target.value || undefined }))}
        />
        <Input
          label="Team"
          placeholder="Team name"
          value={filters.team ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, team: e.target.value || undefined }))}
        />
      </Card>

      {query.isError && <ErrorState description="Could not load analytics." onRetry={() => query.refetch()} />}
      {query.isLoading && (
        <div className="grid gap-6 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-56 rounded-xl" />)}
        </div>
      )}
      {query.data && <Analytics data={query.data} />}
    </div>
  )
}

function Analytics({ data }: { data: Analytics }) {
  const { satisfaction, resolution, sla } = data
  const maxDist = Math.max(1, ...Object.values(satisfaction.distribution))
  const maxByPriority = Math.max(1, ...resolution.by_priority.map((p) => p.avg_hours))

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Satisfaction */}
        <Card>
          <CardHeader><CardTitle className="flex items-center gap-2"><Star className="h-4 w-4" /> Satisfaction</CardTitle></CardHeader>
          <CardContent>
            {satisfaction.count === 0 ? (
              <EmptyState icon={Star} title="No ratings yet" description="Resolved complaints rated by citizens will appear here." />
            ) : (
              <>
                <div className="flex items-center gap-3">
                  <span className="text-4xl font-bold tabular-nums">{satisfaction.average.toFixed(1)}</span>
                  <div>
                    <StarRating value={Math.round(satisfaction.average)} readOnly />
                    <p className="text-xs text-muted-foreground">{satisfaction.count} ratings</p>
                  </div>
                </div>
                <div className="mt-4 space-y-1.5">
                  {[5, 4, 3, 2, 1].map((n) => (
                    <div key={n} className="flex items-center gap-2 text-sm">
                      <span className="w-3 text-muted-foreground">{n}</span>
                      <Star className="h-3.5 w-3.5 fill-warning text-warning" />
                      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted">
                        <div className="h-full rounded-full bg-warning" style={{ width: `${((satisfaction.distribution[String(n)] ?? 0) / maxDist) * 100}%` }} />
                      </div>
                      <span className="w-6 text-right text-xs tabular-nums text-muted-foreground">{satisfaction.distribution[String(n)] ?? 0}</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </CardContent>
        </Card>

        {/* Resolution time */}
        <Card>
          <CardHeader><CardTitle className="flex items-center gap-2"><Clock className="h-4 w-4" /> Resolution time</CardTitle></CardHeader>
          <CardContent>
            {resolution.count === 0 ? (
              <EmptyState icon={Clock} title="No resolved complaints" description="Resolution-time stats appear once complaints are resolved." />
            ) : (
              <>
                <div className="flex gap-6">
                  <div><div className="text-3xl font-bold tabular-nums">{resolution.avg_hours.toFixed(1)}h</div><div className="text-xs text-muted-foreground">average</div></div>
                  <div><div className="text-3xl font-bold tabular-nums">{resolution.median_hours.toFixed(1)}h</div><div className="text-xs text-muted-foreground">median</div></div>
                </div>
                <div className="mt-4 space-y-1.5">
                  {resolution.by_priority.map((p) => (
                    <div key={p.priority} className="flex items-center gap-2 text-sm">
                      <span className="w-16 text-muted-foreground">{p.priority}</span>
                      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted">
                        <div className="h-full rounded-full bg-primary/60" style={{ width: `${(p.avg_hours / maxByPriority) * 100}%` }} />
                      </div>
                      <span className="w-12 text-right text-xs tabular-nums text-muted-foreground">{p.avg_hours.toFixed(0)}h</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </CardContent>
        </Card>

        {/* SLA performance */}
        <Card>
          <CardHeader><CardTitle className="flex items-center gap-2"><Gauge className="h-4 w-4" /> SLA performance</CardTitle></CardHeader>
          <CardContent>
            {sla.resolved === 0 ? (
              <EmptyState icon={Gauge} title="No SLA data" description="Met-vs-breached appears once complaints with deadlines are resolved." />
            ) : (
              <>
                <div className="text-4xl font-bold tabular-nums">{Math.round(sla.met_rate * 100)}%</div>
                <p className="text-xs text-muted-foreground">met on time ({sla.met}/{sla.resolved})</p>
                <div className="mt-4 flex h-3 overflow-hidden rounded-full">
                  <div className="bg-success" style={{ width: `${sla.met_rate * 100}%` }} title={`Met: ${sla.met}`} />
                  <div className="bg-danger" style={{ width: `${(1 - sla.met_rate) * 100}%` }} title={`Breached: ${sla.breached}`} />
                </div>
                <div className="mt-2 flex justify-between text-xs">
                  <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-success" /> Met {sla.met}</span>
                  <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-danger" /> Breached {sla.breached}</span>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>

      {data.trend.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Volume &amp; satisfaction trend</CardTitle>
          </CardHeader>
          <CardContent>
            <TrendChart data={data.trend.map((t) => ({ date: t.date, count: t.volume }))} />
          </CardContent>
        </Card>
      )}

      {(satisfaction.by_team.length > 0 || satisfaction.by_org.length > 0) && (
        <div className="grid gap-6 lg:grid-cols-2">
          {satisfaction.by_team.length > 0 && (
            <Card>
              <CardHeader><CardTitle>By team</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                {satisfaction.by_team.map((g) => (
                  <div key={g.label} className="flex items-center justify-between text-sm">
                    <span className="text-muted-foreground">{g.label}</span>
                    <Badge variant="primary">{g.average.toFixed(1)} ({g.count})</Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
          {satisfaction.by_org.length > 0 && (
            <Card>
              <CardHeader><CardTitle>By organization</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                {satisfaction.by_org.map((g) => (
                  <div key={g.label} className="flex items-center justify-between text-sm">
                    <span className="text-muted-foreground">{g.label}</span>
                    <Badge variant="primary">{g.average.toFixed(1)} ({g.count})</Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
