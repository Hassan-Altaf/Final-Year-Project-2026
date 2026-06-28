import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { MapPin, Navigation } from 'lucide-react'
import { useState } from 'react'

import {
  Badge, Button, Card, EmptyState, ErrorState, Select, Skeleton,
} from '@/design-system/primitives'
import { listComplaints, updateStatus, type ComplaintFilters } from '@/shared/api/authority'
import { t } from '@/shared/i18n/translations'
import { useAuthStore } from '@/shared/store/authStore'
import { useLangStore } from '@/shared/store/langStore'

import { formatDateTime, priorityTone, slaInfo, statusTone } from '../lib'

const NEXT = ['In Progress', 'Resolved', 'Escalated'] as const

export function FieldAssignmentsPage() {
  const lang = useLangStore((s) => s.lang)
  const userId = useAuthStore((s) => s.user?.id)
  const qc = useQueryClient()
  const [statusPick, setStatusPick] = useState<string>(NEXT[0])

  const filters: ComplaintFilters = {
    team_id: userId ?? undefined,
    status: undefined,
    sort_by: 'resolution_due_at',
    order: 'asc',
    page: 1,
    page_size: 50,
  }

  const query = useQuery({
    queryKey: ['field', 'assignments', filters],
    queryFn: () => listComplaints(filters),
    enabled: !!userId,
    refetchInterval: 30_000,
  })

  const bulk = useMutation({
    mutationFn: async (id: string) => updateStatus(id, statusPick, 'Field team update'),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['field'] }),
  })

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t('field.title', lang)}</h1>
        <p className="mt-1 text-sm text-muted-foreground">Mobile-friendly view for assigned complaints.</p>
      </div>

      <Card className="flex flex-wrap items-center gap-3 p-4">
        <Select
          className="w-44"
          value={statusPick}
          onChange={(e) => setStatusPick(e.target.value)}
          options={NEXT.map((s) => ({ label: s, value: s }))}
        />
      </Card>

      {query.isError && <ErrorState description="Could not load assignments." onRetry={() => query.refetch()} />}
      {query.isLoading && <Skeleton className="h-40 rounded-xl" />}

      {query.data?.items.length === 0 && !query.isLoading && (
        <EmptyState title="No assignments" description="Complaints assigned to your team will appear here." />
      )}

      <div className="grid gap-3">
        {query.data?.items.map((c) => {
          const sla = slaInfo(c.resolution_due_at, c.status)
          return (
            <Card key={c.complaint_id} className="p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="font-semibold">{c.complaint_id}</div>
                  <div className="mt-1 text-sm text-muted-foreground">{c.type_label || c.type}</div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    <Badge variant={priorityTone(c.priority)}>{c.priority}</Badge>
                    <Badge variant={statusTone(c.status)}>{c.status}</Badge>
                    {sla && <Badge variant={sla.tone}>{sla.label}</Badge>}
                  </div>
                  <p className="mt-2 text-xs text-muted-foreground">{formatDateTime(c.created_at)}</p>
                </div>
                <div className="flex flex-col gap-2">
                  <Button size="sm" variant="outline" leftIcon={<MapPin className="h-4 w-4" />} disabled>
                    Open map
                  </Button>
                  <Button
                    size="sm"
                    loading={bulk.isPending}
                    leftIcon={<Navigation className="h-4 w-4" />}
                    onClick={() => bulk.mutate(c.complaint_id)}
                  >
                    Mark {statusPick}
                  </Button>
                </div>
              </div>
            </Card>
          )
        })}
      </div>
    </div>
  )
}
