import { useQuery } from '@tanstack/react-query'
import { RefreshCw, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'

import { Badge, Button, Card, EmptyState, ErrorState, Skeleton } from '@/design-system/primitives'
import { trackComplaint } from '@/shared/api/complaint'
import { t } from '@/shared/i18n/translations'
import { useComplaintsStore } from '@/shared/store/complaintsStore'
import { useLangStore } from '@/shared/store/langStore'

export function MyComplaintsPage() {
  const lang = useLangStore((s) => s.lang)
  const { saved, remove } = useComplaintsStore()

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{t('my.title', lang)}</h1>
          <p className="mt-1 text-sm text-muted-foreground">Saved complaint IDs with live status refresh.</p>
        </div>
        <Link to="/citizen/track">
          <Button variant="outline">{t('my.add', lang)}</Button>
        </Link>
      </div>

      {saved.length === 0 ? (
        <EmptyState title={t('my.empty', lang)} description="File a complaint or track one to save it here." />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {saved.map((s) => (
            <SavedCard key={s.id} id={s.id} onRemove={() => remove(s.id)} />
          ))}
        </div>
      )}
    </div>
  )
}

function SavedCard({ id, onRemove }: { id: string; onRemove: () => void }) {
  const query = useQuery({
    queryKey: ['track', id],
    queryFn: () => trackComplaint(id),
    refetchInterval: 30_000,
  })

  return (
    <Card className="p-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="font-semibold">{id}</div>
          {query.isLoading && <Skeleton className="mt-2 h-4 w-24" />}
          {query.data && (
            <div className="mt-2 flex flex-wrap gap-2">
              <Badge variant="primary">{query.data.status}</Badge>
              <Badge>{query.data.priority}</Badge>
            </div>
          )}
          {query.isError && <p className="mt-2 text-xs text-danger">Could not refresh status.</p>}
        </div>
        <div className="flex gap-1">
          <Button variant="ghost" size="icon" aria-label="Refresh" onClick={() => query.refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="icon" aria-label="Remove" onClick={onRemove}>
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </div>
      {query.data && (
        <p className="mt-3 text-xs text-muted-foreground">Last updated from server</p>
      )}
    </Card>
  )
}
