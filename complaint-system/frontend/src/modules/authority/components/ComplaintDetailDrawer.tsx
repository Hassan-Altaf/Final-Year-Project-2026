import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Bell, ExternalLink, Image as ImageIcon, MapPin, Phone, Send, User, Users,
} from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'

import {
  Badge, Button, Dialog, DialogBody, DialogHeader, DialogTitle, ErrorState, Select, Skeleton, Spinner, Textarea,
} from '@/design-system/primitives'
import {
  assignTeam, fetchComplaintPhoto, getComplaint, NEXT_STATUSES, updateStatus, type ComplaintDetail,
} from '@/shared/api/authority'
import { notificationHistory } from '@/shared/api/notifications'
import { MapPicker } from '@/modules/citizen/components/MapPicker'

import { AssignTeamDialog } from './AssignTeamDialog'
import { Drawer } from './Drawer'
import { formatDateTime, priorityTone, relativeShort, slaInfo, statusTone } from '../lib'

interface Props {
  complaintId: string | null
  onClose: () => void
  onChanged?: () => void
}

export function ComplaintDetailDrawer({ complaintId, onClose, onChanged }: Props) {
  const qc = useQueryClient()
  const open = complaintId !== null
  const detailKey = ['authority', 'complaint', complaintId]

  const detail = useQuery({
    queryKey: detailKey,
    queryFn: () => getComplaint(complaintId as string),
    enabled: open,
  })
  const notifications = useQuery({
    queryKey: ['authority', 'notifications', complaintId],
    queryFn: () => notificationHistory(complaintId as string),
    enabled: open,
  })

  const [assignOpen, setAssignOpen] = useState(false)
  const [targetStatus, setTargetStatus] = useState('')
  const [note, setNote] = useState('')

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: detailKey })
    qc.invalidateQueries({ queryKey: ['authority', 'notifications', complaintId] })
    onChanged?.()
  }

  const statusMut = useMutation({
    mutationFn: (vars: { to: string; note: string }) => updateStatus(complaintId as string, vars.to, vars.note),
    // Optimistic: reflect the new status immediately, roll back on error.
    onMutate: async (vars) => {
      await qc.cancelQueries({ queryKey: detailKey })
      const prev = qc.getQueryData<ComplaintDetail>(detailKey)
      if (prev) qc.setQueryData<ComplaintDetail>(detailKey, { ...prev, status: vars.to })
      return { prev }
    },
    onError: (_e, _v, ctx) => ctx?.prev && qc.setQueryData(detailKey, ctx.prev),
    onSuccess: () => { setTargetStatus(''); setNote('') },
    onSettled: invalidateAll,
  })

  const assignMut = useMutation({
    mutationFn: (teamId: number) => assignTeam(complaintId as string, teamId),
    onSuccess: () => { setAssignOpen(false); invalidateAll() },
  })

  const d = detail.data

  return (
    <Drawer
      open={open}
      onClose={onClose}
      title={
        d ? (
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="truncate font-semibold tracking-tight">{d.complaint_id}</span>
              <Badge variant={priorityTone(d.priority)}>{d.priority}</Badge>
              <Badge variant={statusTone(d.status)}>{d.status}</Badge>
            </div>
            <p className="truncate text-sm text-muted-foreground">{d.type_label || d.type}</p>
          </div>
        ) : (
          <span className="font-semibold">Complaint</span>
        )
      }
    >
      {detail.isLoading && <div className="space-y-3">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-16 rounded-lg" />)}</div>}
      {detail.isError && <ErrorState description="Could not load this complaint." onRetry={() => detail.refetch()} />}

      {d && (
        <div className="space-y-6">
          <TagRow d={d} />

          {/* Actions */}
          <section className="space-y-3 rounded-xl border border-border p-4">
            <h3 className="text-sm font-semibold">Actions</h3>
            <div className="flex items-center gap-2 text-sm">
              <Users className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Field team:</span>
              <span className="font-medium">{d.assigned_team_name ?? 'Unassigned'}</span>
              <Button size="sm" variant="outline" className="ml-auto" onClick={() => setAssignOpen(true)}>
                {d.assigned_team_name ? 'Reassign' : 'Assign team'}
              </Button>
            </div>
            <div className="space-y-2 border-t border-border pt-3">
              {NEXT_STATUSES[d.status]?.length ? (
                <>
                  <Select
                    label="Update status"
                    placeholder="Choose next status…"
                    value={targetStatus}
                    onChange={(e) => setTargetStatus(e.target.value)}
                    options={NEXT_STATUSES[d.status].map((s) => ({ label: s, value: s }))}
                  />
                  <Textarea
                    rows={2}
                    placeholder="Optional note (shown in the public timeline)…"
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                  />
                  <Button
                    fullWidth
                    disabled={!targetStatus}
                    loading={statusMut.isPending}
                    leftIcon={<Send className="h-4 w-4" />}
                    onClick={() => targetStatus && statusMut.mutate({ to: targetStatus, note })}
                  >
                    Apply status change
                  </Button>
                </>
              ) : (
                <p className="text-sm text-muted-foreground">This complaint is closed — no further transitions.</p>
              )}
            </div>
          </section>

          <Section title="Citizen">
            <Row icon={User} label="Name" value={d.citizen.name} />
            <Row icon={Phone} label="Phone" value={d.citizen.phone} />
            {d.citizen.email && <Row icon={Bell} label="Email" value={d.citizen.email} />}
          </Section>

          <Section title="Complaint">
            <p className="text-sm">{d.description}</p>
            {d.fields.length > 0 && (
              <dl className="mt-3 grid gap-2">
                {d.fields.map((f) => (
                  <div key={f.name} className="flex justify-between gap-4 text-sm">
                    <dt className="text-muted-foreground">{f.label}</dt>
                    <dd className="text-right font-medium">{f.value}</dd>
                  </div>
                ))}
              </dl>
            )}
            {d.photo_path && <PhotoEvidence complaintId={d.complaint_id} verified={d.photo_verified} />}
          </Section>

          <Section title="Location">
            {d.latitude != null && d.longitude != null ? (
              <>
                <MapPicker readOnly value={{ lat: d.latitude, lng: d.longitude, address: d.location_address }} />
                <a
                  className="mt-2 inline-flex items-center gap-1 text-sm text-primary hover:underline"
                  href={`https://www.google.com/maps?q=${d.latitude},${d.longitude}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> Open in maps
                </a>
              </>
            ) : (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <MapPin className="h-4 w-4" /> {d.location_address || 'No location captured'}
              </div>
            )}
          </Section>

          <Section title="Status history">
            <ol className="space-y-3">
              {d.status_history.map((h, i) => (
                <li key={i} className="flex gap-3">
                  <div className="mt-1 flex flex-col items-center">
                    <span className="h-2.5 w-2.5 rounded-full bg-primary" />
                    {i < d.status_history.length - 1 && <span className="mt-1 h-full w-px flex-1 bg-border" />}
                  </div>
                  <div className="pb-1">
                    <div className="text-sm font-medium">
                      {h.from_status ? `${h.from_status} → ${h.to_status}` : h.to_status}
                    </div>
                    {h.note && <div className="text-sm text-muted-foreground">{h.note}</div>}
                    <div className="text-xs text-muted-foreground">
                      {formatDateTime(h.created_at)}{h.changed_by ? ` · ${h.changed_by}` : ''}
                    </div>
                  </div>
                </li>
              ))}
            </ol>
          </Section>

          <Section title="Notification history">
            {notifications.isLoading && <div className="flex items-center gap-2 text-sm text-muted-foreground"><Spinner size="sm" /> loading…</div>}
            {notifications.data && notifications.data.length === 0 && (
              <p className="text-sm text-muted-foreground">No notifications yet.</p>
            )}
            <ul className="space-y-2">
              {notifications.data?.map((n) => (
                <li key={n.id} className="rounded-lg border border-border p-2 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">{n.event_type}</span>
                    <div className="flex items-center gap-1">
                      <Badge variant="outline">{n.channel}</Badge>
                      <Badge variant={n.status === 'sent' ? 'success' : n.status === 'mock' ? 'info' : 'danger'}>
                        {n.status}
                      </Badge>
                    </div>
                  </div>
                  <div className="mt-0.5 text-muted-foreground">→ {n.recipient} · {relativeShort(n.created_at)}</div>
                </li>
              ))}
            </ul>
          </Section>
        </div>
      )}

      <AssignTeamDialog
        open={assignOpen}
        onClose={() => setAssignOpen(false)}
        onAssign={(teamId) => assignMut.mutate(teamId)}
        assigning={assignMut.isPending}
      />
    </Drawer>
  )
}

function TagRow({ d }: { d: ComplaintDetail }) {
  const sla = slaInfo(d.resolution_due_at, d.status)
  return (
    <div className="flex flex-wrap items-center gap-2">
      {sla && <Badge variant={sla.tone}>SLA: {sla.label}</Badge>}
      {d.status === 'Escalated' && <Badge variant="danger">Escalated</Badge>}
      {d.cluster_flag && <Badge variant="warning">Cluster</Badge>}
      {d.emergency && <Badge variant="danger">Emergency</Badge>}
      <span className="ml-auto text-xs text-muted-foreground">Filed {formatDateTime(d.created_at)}</span>
    </div>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-2">
      <h3 className="text-sm font-semibold">{title}</h3>
      {children}
    </section>
  )
}

function Row({ icon: Icon, label, value }: { icon: typeof User; label: string; value: string }) {
  return (
    <div className="flex items-center gap-2 text-sm">
      <Icon className="h-4 w-4 text-muted-foreground" />
      <span className="text-muted-foreground">{label}:</span>
      <span className="font-medium">{value}</span>
    </div>
  )
}

/** Renders the RBAC-gated photo (fetched as a blob) with its AI-verification verdict
 *  and a click-to-zoom lightbox (FR-12). */
function PhotoEvidence({ complaintId, verified }: { complaintId: string; verified?: boolean | null }) {
  const [url, setUrl] = useState<string | null>(null)
  const [zoom, setZoom] = useState(false)
  const photo = useQuery({
    queryKey: ['authority', 'photo', complaintId],
    queryFn: () => fetchComplaintPhoto(complaintId),
    retry: false,
  })

  useEffect(() => {
    if (!photo.data) return
    const objectUrl = URL.createObjectURL(photo.data)
    setUrl(objectUrl)
    return () => URL.revokeObjectURL(objectUrl)
  }, [photo.data])

  const tone = verified === true ? 'success' : verified === false ? 'warning' : 'neutral'
  const label = verified === true ? 'AI-verified relevant' : verified === false ? 'Not verified relevant' : 'Unverified'

  return (
    <div className="mt-3 space-y-2">
      <div className="flex items-center gap-2">
        <ImageIcon className="h-4 w-4 text-muted-foreground" />
        <span className="text-sm font-medium">Photo evidence</span>
        <Badge variant={tone}>{label}</Badge>
      </div>
      {photo.isLoading && <Skeleton className="h-40 w-full rounded-lg" />}
      {photo.isError && <p className="text-sm text-muted-foreground">Couldn’t load the photo file.</p>}
      {url && (
        <button type="button" onClick={() => setZoom(true)} className="block w-full" aria-label="Zoom photo">
          <img src={url} alt="Complaint evidence" className="max-h-56 w-full rounded-lg border border-border object-contain" />
        </button>
      )}
      <Dialog open={zoom} onOpenChange={setZoom}>
        <DialogHeader><DialogTitle>Photo evidence</DialogTitle></DialogHeader>
        <DialogBody>
          {url && <img src={url} alt="Complaint evidence" className="max-h-[70vh] w-full object-contain" />}
        </DialogBody>
      </Dialog>
    </div>
  )
}
