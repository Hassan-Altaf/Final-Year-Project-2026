import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus, Power, UserCog } from 'lucide-react'
import { useEffect, useState } from 'react'

import {
  Badge, Button, Card, DataTable, Dialog, DialogBody, DialogClose, DialogFooter, DialogHeader, DialogTitle,
  ErrorState, Input, Select, useToast, type Column,
} from '@/design-system/primitives'
import {
  createUser, listOrganizations, listUsers, setUserActive, updateUser,
  type AdminUser, type CreateUserInput, type Organization, type UserFilters,
} from '@/shared/api/admin'
import { ApiError } from '@/shared/api/types'
import { ROLE_LABELS, type UserRole } from '@/shared/types'

const STAFF_ROLES: UserRole[] = ['AUTHORITY_OFFICER', 'FIELD_TEAM', 'ADMIN']

export function AccountsPage() {
  const toast = useToast()
  const qc = useQueryClient()
  const [filters, setFilters] = useState<UserFilters>({})
  const [editing, setEditing] = useState<AdminUser | 'new' | null>(null)
  const [confirmUser, setConfirmUser] = useState<AdminUser | null>(null)

  const orgs = useQuery({ queryKey: ['admin', 'organizations'], queryFn: listOrganizations })
  const users = useQuery({ queryKey: ['admin', 'users', filters], queryFn: () => listUsers(filters) })

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ['admin', 'users'] })
    qc.invalidateQueries({ queryKey: ['admin', 'overview'] })
  }

  const activeMut = useMutation({
    mutationFn: ({ id, active }: { id: number; active: boolean }) => setUserActive(id, active),
    onSuccess: (u) => { toast.success(u.is_active ? 'Account activated.' : 'Account deactivated.'); setConfirmUser(null); invalidate() },
    onError: (e) => toast.error('Action failed', e instanceof ApiError ? e.message : undefined),
  })

  const columns: Column<AdminUser>[] = [
    { key: 'name', header: 'Name', accessor: (r) => r.name, sortable: true, className: 'font-medium' },
    { key: 'email', header: 'Email', accessor: (r) => r.email, sortable: true },
    { key: 'role', header: 'Role', render: (r) => <Badge variant={r.role === 'ADMIN' ? 'danger' : r.role === 'AUTHORITY_OFFICER' ? 'primary' : 'info'}>{ROLE_LABELS[r.role]}</Badge> },
    { key: 'org', header: 'Organization', render: (r) => r.organization?.short_name ?? '—' },
    { key: 'status', header: 'Status', render: (r) => <Badge variant={r.is_active ? 'success' : 'neutral'}>{r.is_active ? 'Active' : 'Inactive'}</Badge> },
    { key: 'actions', header: '', align: 'right',
      render: (r) => (
        <div className="flex justify-end gap-1">
          <Button size="sm" variant="ghost" leftIcon={<UserCog className="h-4 w-4" />} onClick={() => setEditing(r)}>Edit</Button>
          {r.is_active ? (
            <Button size="sm" variant="ghost" className="text-danger" leftIcon={<Power className="h-4 w-4" />} onClick={() => setConfirmUser(r)}>Deactivate</Button>
          ) : (
            <Button size="sm" variant="ghost" className="text-success" leftIcon={<Power className="h-4 w-4" />}
              loading={activeMut.isPending && activeMut.variables?.id === r.id}
              onClick={() => activeMut.mutate({ id: r.id, active: true })}>Activate</Button>
          )}
        </div>
      ) },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Accounts &amp; teams</h1>
          <p className="mt-1 text-sm text-muted-foreground">{users.data?.length ?? 0} accounts</p>
        </div>
        <Button leftIcon={<Plus className="h-4 w-4" />} onClick={() => setEditing('new')}>New account</Button>
      </div>

      <Card className="flex flex-wrap items-center gap-3 p-4">
        <Select
          className="w-44" aria-label="Filter by role" value={filters.role ?? ''}
          onChange={(e) => setFilters((f) => ({ ...f, role: (e.target.value || undefined) as UserRole | undefined }))}
          options={[{ label: 'Any role', value: '' }, ...STAFF_ROLES.map((r) => ({ label: ROLE_LABELS[r], value: r }))]}
        />
        <Select
          className="w-48" aria-label="Filter by organization" value={filters.org_id !== undefined ? String(filters.org_id) : ''}
          onChange={(e) => setFilters((f) => ({ ...f, org_id: e.target.value ? Number(e.target.value) : undefined }))}
          options={[{ label: 'Any organization', value: '' }, ...(orgs.data ?? []).map((o) => ({ label: o.short_name, value: String(o.id) }))]}
        />
        <Select
          className="w-40" aria-label="Filter by status" value={filters.is_active === undefined ? '' : filters.is_active ? 'active' : 'inactive'}
          onChange={(e) => setFilters((f) => ({ ...f, is_active: e.target.value === '' ? undefined : e.target.value === 'active' }))}
          options={[{ label: 'Any status', value: '' }, { label: 'Active', value: 'active' }, { label: 'Inactive', value: 'inactive' }]}
        />
      </Card>

      {users.isError ? (
        <ErrorState description="Could not load accounts." onRetry={() => users.refetch()} />
      ) : (
        <Card className="overflow-hidden">
          <DataTable<AdminUser>
            columns={columns} data={users.data ?? []} rowKey={(r) => String(r.id)}
            loading={users.isLoading} pageSize={10} emptyTitle="No accounts match"
          />
        </Card>
      )}

      {editing && (
        <UserFormDialog
          user={editing === 'new' ? null : editing}
          orgs={orgs.data ?? []}
          onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); invalidate() }}
          toast={toast}
        />
      )}

      <Dialog open={confirmUser !== null} onOpenChange={(o) => !o && setConfirmUser(null)}>
        <DialogHeader><DialogTitle>Deactivate account?</DialogTitle></DialogHeader>
        <DialogBody>
          <p className="text-sm text-muted-foreground">
            {confirmUser?.name} ({confirmUser?.email}) will no longer be able to sign in. You can reactivate them later.
          </p>
        </DialogBody>
        <DialogFooter>
          <DialogClose />
          <Button variant="danger" loading={activeMut.isPending}
            onClick={() => confirmUser && activeMut.mutate({ id: confirmUser.id, active: false })}>
            Deactivate
          </Button>
        </DialogFooter>
      </Dialog>
    </div>
  )
}

function UserFormDialog({ user, orgs, onClose, onSaved, toast }: {
  user: AdminUser | null
  orgs: Organization[]
  onClose: () => void
  onSaved: () => void
  toast: ReturnType<typeof useToast>
}) {
  const isEdit = user !== null
  const [name, setName] = useState(user?.name ?? '')
  const [email, setEmail] = useState(user?.email ?? '')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<UserRole>(user?.role ?? 'AUTHORITY_OFFICER')
  const [orgId, setOrgId] = useState<string>(user?.org_id ? String(user.org_id) : '')

  useEffect(() => {
    setName(user?.name ?? ''); setEmail(user?.email ?? ''); setPassword('')
    setRole(user?.role ?? 'AUTHORITY_OFFICER'); setOrgId(user?.org_id ? String(user.org_id) : '')
  }, [user])

  const needsOrg = role !== 'ADMIN'

  const mutation = useMutation({
    mutationFn: () => {
      if (isEdit) {
        return updateUser(user.id, { name, role, org_id: needsOrg ? Number(orgId) : null })
      }
      const body: CreateUserInput = { name, email, password, role, org_id: needsOrg ? Number(orgId) : null }
      return createUser(body)
    },
    onSuccess: () => { toast.success(isEdit ? 'Account updated.' : 'Account created.'); onSaved() },
    onError: (e) => toast.error('Could not save', e instanceof ApiError ? e.message : undefined),
  })

  const valid =
    name.trim().length >= 3 &&
    (isEdit || (/.+@.+\..+/.test(email) && password.length >= 8)) &&
    (!needsOrg || orgId !== '')

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogHeader><DialogTitle>{isEdit ? `Edit ${user.name}` : 'New account'}</DialogTitle></DialogHeader>
      <DialogBody className="space-y-3">
        <Input label="Full name" value={name} onChange={(e) => setName(e.target.value)} />
        {!isEdit && <Input label="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="officer.lesco@cms.gov.pk" />}
        {!isEdit && <Input label="Temporary password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} hint="At least 8 characters." />}
        <Select label="Role" value={role} onChange={(e) => setRole(e.target.value as UserRole)}
          options={STAFF_ROLES.map((r) => ({ label: ROLE_LABELS[r], value: r }))} />
        {needsOrg && (
          <Select label="Organization" placeholder="Select an organization…" value={orgId}
            onChange={(e) => setOrgId(e.target.value)}
            options={orgs.map((o) => ({ label: `${o.short_name} — ${o.name}`, value: String(o.id) }))} />
        )}
      </DialogBody>
      <DialogFooter>
        <DialogClose />
        <Button disabled={!valid} loading={mutation.isPending} onClick={() => mutation.mutate()}>
          {isEdit ? 'Save changes' : 'Create account'}
        </Button>
      </DialogFooter>
    </Dialog>
  )
}
