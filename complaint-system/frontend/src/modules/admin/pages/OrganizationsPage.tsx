import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Building2, Pencil, Plus } from 'lucide-react'
import { useEffect, useState } from 'react'

import {
  Badge, Button, Card, DataTable, Dialog, DialogBody, DialogClose, DialogFooter, DialogHeader, DialogTitle,
  ErrorState, Input, useToast, type Column,
} from '@/design-system/primitives'
import {
  createOrganization, listOrganizations, updateOrganization, type Organization, type OrganizationInput,
} from '@/shared/api/admin'
import { ApiError } from '@/shared/api/types'

export function OrganizationsPage() {
  const toast = useToast()
  const qc = useQueryClient()
  const [editing, setEditing] = useState<Organization | 'new' | null>(null)

  const query = useQuery({ queryKey: ['admin', 'organizations'], queryFn: listOrganizations })

  const columns: Column<Organization>[] = [
    { key: 'short_name', header: 'Code', accessor: (r) => r.short_name, sortable: true,
      render: (r) => <Badge variant="primary">{r.short_name}</Badge> },
    { key: 'name', header: 'Name', accessor: (r) => r.name, sortable: true, className: 'font-medium' },
    { key: 'domain', header: 'Domain', accessor: (r) => r.domain, sortable: true },
    { key: 'helpline', header: 'Helpline', render: (r) => r.helpline || '—' },
    { key: 'actions', header: '', align: 'right',
      render: (r) => (
        <Button size="sm" variant="ghost" leftIcon={<Pencil className="h-4 w-4" />} onClick={() => setEditing(r)}>
          Edit
        </Button>
      ) },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Organizations</h1>
          <p className="mt-1 text-sm text-muted-foreground">{query.data?.length ?? 0} pilot organizations</p>
        </div>
        <Button leftIcon={<Plus className="h-4 w-4" />} onClick={() => setEditing('new')}>New organization</Button>
      </div>

      {query.isError ? (
        <ErrorState description="Could not load organizations." onRetry={() => query.refetch()} />
      ) : (
        <Card className="overflow-hidden">
          <DataTable<Organization>
            columns={columns}
            data={query.data ?? []}
            rowKey={(r) => String(r.id)}
            loading={query.isLoading}
            pageSize={10}
            emptyTitle="No organizations"
          />
        </Card>
      )}

      {editing && (
        <OrgFormDialog
          org={editing === 'new' ? null : editing}
          onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); qc.invalidateQueries({ queryKey: ['admin', 'organizations'] }); qc.invalidateQueries({ queryKey: ['admin', 'overview'] }) }}
          toastError={(m) => toast.error('Could not save', m)}
          toastSuccess={(m) => toast.success(m)}
        />
      )}
    </div>
  )
}

function OrgFormDialog({ org, onClose, onSaved, toastError, toastSuccess }: {
  org: Organization | null
  onClose: () => void
  onSaved: () => void
  toastError: (m: string) => void
  toastSuccess: (m: string) => void
}) {
  const isEdit = org !== null
  const [name, setName] = useState(org?.name ?? '')
  const [shortName, setShortName] = useState(org?.short_name ?? '')
  const [domain, setDomain] = useState(org?.domain ?? '')
  const [helpline, setHelpline] = useState(org?.helpline ?? '')

  useEffect(() => {
    setName(org?.name ?? ''); setShortName(org?.short_name ?? ''); setDomain(org?.domain ?? ''); setHelpline(org?.helpline ?? '')
  }, [org])

  const mutation = useMutation({
    mutationFn: () => {
      const body: OrganizationInput = { name, domain, helpline: helpline || null }
      if (isEdit) return updateOrganization(org.id, body)
      return createOrganization({ ...body, short_name: shortName })
    },
    onSuccess: () => { toastSuccess(isEdit ? 'Organization updated.' : 'Organization created.'); onSaved() },
    onError: (e) => toastError(e instanceof ApiError ? e.message : 'Unexpected error.'),
  })

  const valid = name.trim().length >= 2 && domain.trim().length >= 2 && (isEdit || shortName.trim().length >= 2)

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogHeader>
        <DialogTitle>{isEdit ? `Edit ${org.short_name}` : 'New organization'}</DialogTitle>
      </DialogHeader>
      <DialogBody className="space-y-3">
        <Input label="Name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Electric Supply Company" />
        <Input
          label="Short code" value={shortName} onChange={(e) => setShortName(e.target.value.toUpperCase())}
          placeholder="LESCO" disabled={isEdit}
          hint={isEdit ? 'The short code cannot be changed.' : 'Unique, e.g. LESCO'}
        />
        <Input label="Domain" value={domain} onChange={(e) => setDomain(e.target.value)} placeholder="Electricity" />
        <Input label="Helpline" value={helpline ?? ''} onChange={(e) => setHelpline(e.target.value)} placeholder="118" />
      </DialogBody>
      <DialogFooter>
        <DialogClose />
        <Button disabled={!valid} loading={mutation.isPending} onClick={() => mutation.mutate()} leftIcon={<Building2 className="h-4 w-4" />}>
          {isEdit ? 'Save changes' : 'Create'}
        </Button>
      </DialogFooter>
    </Dialog>
  )
}
