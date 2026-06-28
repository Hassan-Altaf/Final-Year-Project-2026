import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCheck, Layers, MapPin } from 'lucide-react'
import { useState } from 'react'

import {
  Badge, Button, Card, EmptyState, ErrorState, Skeleton, Spinner, useToast,
} from '@/design-system/primitives'
import { complaintMap } from '@/shared/api/authority'
import { listClusters, resolveCluster, type ClusterAlert } from '@/shared/api/geo'
import { useAuthStore } from '@/shared/store/authStore'

import { ComplaintDetailDrawer } from '../components/ComplaintDetailDrawer'
import { PriorityMap } from '../components/PriorityMap'
import { relativeShort } from '../lib'

const LEGEND = [
  { label: 'Critical', color: '#dc2626' },
  { label: 'High', color: '#d97706' },
  { label: 'Medium', color: '#2563eb' },
  { label: 'Low', color: '#6b7280' },
]
const CLUSTERS_KEY = ['authority', 'clusters']

export function MapPage() {
  const org = useAuthStore((s) => s.user?.organization)
  const toast = useToast()
  const qc = useQueryClient()
  const [selectedId, setSelectedId] = useState<string | null>(null)

  const mapQuery = useQuery({ queryKey: ['authority', 'map'], queryFn: complaintMap })
  const clusters = useQuery({ queryKey: CLUSTERS_KEY, queryFn: listClusters })

  const resolveMut = useMutation({
    mutationFn: (id: number) => resolveCluster(id),
    onMutate: async (id) => {
      await qc.cancelQueries({ queryKey: CLUSTERS_KEY })
      const prev = qc.getQueryData<ClusterAlert[]>(CLUSTERS_KEY)
      qc.setQueryData<ClusterAlert[]>(CLUSTERS_KEY, (old) => (old ?? []).filter((c) => c.cluster_id !== id))
      return { prev }
    },
    onError: (_e, _id, ctx) => {
      if (ctx?.prev) qc.setQueryData(CLUSTERS_KEY, ctx.prev)
      toast.error('Could not resolve the cluster alert.')
    },
    onSuccess: () => toast.success('Cluster alert resolved.'),
    onSettled: () => { qc.invalidateQueries({ queryKey: CLUSTERS_KEY }) },
  })

  const points = mapQuery.data ?? []
  const activeClusters = clusters.data ?? []

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Priority map</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          {org ? `${org} — ` : ''}{points.length} mapped complaints · {activeClusters.length} active cluster alerts
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
        {/* Side panel: legend + cluster alerts */}
        <div className="space-y-4">
          <Card className="p-4">
            <h3 className="mb-3 text-sm font-semibold">Legend</h3>
            <div className="space-y-2">
              {LEGEND.map((l) => (
                <div key={l.label} className="flex items-center gap-2 text-sm">
                  <span className="h-3 w-3 rounded-full" style={{ background: l.color }} />
                  {l.label}
                </div>
              ))}
              <div className="flex items-center gap-2 text-sm">
                <span className="h-3 w-3 rounded-full border-2 border-warning bg-warning/20" />
                Cluster radius
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold">
              <Layers className="h-4 w-4" /> Cluster alerts
            </h3>
            {clusters.isLoading && <div className="flex items-center gap-2 text-sm text-muted-foreground"><Spinner size="sm" /> loading…</div>}
            {clusters.isError && <ErrorState description="Could not load cluster alerts." onRetry={() => clusters.refetch()} />}
            {clusters.data && activeClusters.length === 0 && (
              <EmptyState icon={Layers} title="No active clusters" description="Areas with 3+ nearby complaints will appear here." />
            )}
            <div className="space-y-2">
              {activeClusters.map((c) => (
                <div key={c.cluster_id} className="rounded-lg border border-warning/40 bg-warning/5 p-3">
                  <div className="flex items-center justify-between">
                    <Badge variant="warning">{c.complaint_count} complaints</Badge>
                    <span className="text-xs text-muted-foreground">{relativeShort(c.detected_at)}</span>
                  </div>
                  <div className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                    <MapPin className="h-3.5 w-3.5" /> {c.center_lat.toFixed(4)}, {c.center_lng.toFixed(4)} · r={c.radius_m}m
                  </div>
                  <Button
                    size="sm" variant="outline" fullWidth className="mt-2"
                    leftIcon={<CheckCheck className="h-4 w-4" />}
                    loading={resolveMut.isPending && resolveMut.variables === c.cluster_id}
                    onClick={() => resolveMut.mutate(c.cluster_id)}
                  >
                    Resolve
                  </Button>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Map */}
        <Card className="overflow-hidden p-0">
          {mapQuery.isLoading ? (
            <Skeleton className="h-[75vh] w-full" />
          ) : mapQuery.isError ? (
            <div className="p-6"><ErrorState description="Could not load the map." onRetry={() => mapQuery.refetch()} /></div>
          ) : points.length === 0 ? (
            <div className="p-6"><EmptyState icon={MapPin} title="No mapped complaints" description="Complaints with a captured location will show here." /></div>
          ) : (
            <div className="h-[75vh] w-full">
              <PriorityMap points={points} clusters={activeClusters} onSelect={setSelectedId} />
            </div>
          )}
        </Card>
      </div>

      <ComplaintDetailDrawer
        complaintId={selectedId}
        onClose={() => setSelectedId(null)}
        onChanged={() => { mapQuery.refetch(); clusters.refetch() }}
      />
    </div>
  )
}
