import { Bell, FilePlus2, MapPin } from 'lucide-react'

import { Badge, Button } from '@/design-system/primitives'
import type { DuplicateMatch } from '@/shared/api/conversation'

interface Props {
  match: DuplicateMatch
  onSubscribe: () => void
  onSubmitAnyway: () => void
  busy?: boolean
}

/** Submit-time duplicate warning (FR-13): an existing, still-open complaint nearby.
 *  The citizen can follow it for updates or file a new complaint anyway. */
export function DuplicateNotice({ match, onSubscribe, onSubmitAnyway, busy }: Props) {
  return (
    <div className="space-y-3 rounded-xl border border-warning/40 bg-warning/10 p-4">
      <div className="text-sm font-semibold text-warning-foreground">
        A similar open complaint already exists nearby
      </div>
      <div className="space-y-1 rounded-lg bg-background/60 p-3 text-sm">
        <div className="flex items-center justify-between">
          <span className="font-medium">{match.complaint_id}</span>
          {match.status && <Badge variant="neutral">{match.status}</Badge>}
        </div>
        <div className="flex items-center gap-1 text-muted-foreground">
          <MapPin className="h-3.5 w-3.5" /> about {Math.round(match.distance_m)} m away
        </div>
      </div>
      <p className="text-sm text-muted-foreground">
        You can get updates on the existing complaint, or file a new one anyway.
      </p>
      <div className="flex flex-wrap gap-2">
        <Button onClick={onSubscribe} loading={busy} leftIcon={<Bell className="h-4 w-4" />}>
          Get updates on it
        </Button>
        <Button
          variant="outline"
          onClick={onSubmitAnyway}
          disabled={busy}
          leftIcon={<FilePlus2 className="h-4 w-4" />}
        >
          Submit a new one
        </Button>
      </div>
    </div>
  )
}
