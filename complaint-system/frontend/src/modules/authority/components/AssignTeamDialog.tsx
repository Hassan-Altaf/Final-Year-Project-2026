import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import {
  Button, Dialog, DialogBody, DialogClose, DialogFooter, DialogHeader, DialogTitle, EmptyState, Select, Spinner,
} from '@/design-system/primitives'
import { listFieldTeams } from '@/shared/api/authority'

interface Props {
  open: boolean
  onClose: () => void
  onAssign: (teamId: number) => void
  assigning?: boolean
}

export function AssignTeamDialog({ open, onClose, onAssign, assigning }: Props) {
  const [teamId, setTeamId] = useState<string>('')
  const teams = useQuery({ queryKey: ['authority', 'field-teams'], queryFn: listFieldTeams, enabled: open })

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogHeader>
        <DialogTitle>Assign a field team</DialogTitle>
      </DialogHeader>
      <DialogBody>
        {teams.isLoading ? (
          <div className="flex items-center gap-2 text-sm text-muted-foreground"><Spinner size="sm" /> loading teams…</div>
        ) : teams.data && teams.data.length > 0 ? (
          <Select
            label="Field team"
            placeholder="Select a team…"
            value={teamId}
            onChange={(e) => setTeamId(e.target.value)}
            options={teams.data.map((t) => ({ label: t.name, value: String(t.id) }))}
          />
        ) : (
          <EmptyState title="No field teams" description="This organization has no field teams to assign yet." />
        )}
      </DialogBody>
      <DialogFooter>
        <DialogClose />
        <Button disabled={!teamId} loading={assigning} onClick={() => teamId && onAssign(Number(teamId))}>
          Assign team
        </Button>
      </DialogFooter>
    </Dialog>
  )
}
