import { useMutation, useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import {
  ArrowLeft, Bot, Camera, CheckCircle2, ChevronRight, Download, Droplets, FileText, Flame,
  MoreVertical, Search, Send, ShieldAlert, ShieldCheck, Trash2, X,
} from 'lucide-react'
import { useEffect, useRef, useState, type ComponentType, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { Button, Card, ErrorState, Spinner, Textarea } from '@/design-system/primitives'
import { LescoLogo, LwmcLogo, SngplLogo, TowerIcon, WasaLogo } from '@/shared/assets/logo'
import { DuplicateNotice } from '@/modules/citizen/components/DuplicateNotice'
import { MapPicker } from '@/modules/citizen/components/MapPicker'
import { PhotoUpload } from '@/modules/citizen/components/PhotoUpload'
import { VoiceButton } from '@/modules/citizen/components/VoiceButton'
import { pdfUrl } from '@/shared/api/complaint'
import { ApiError } from '@/shared/api/types'
import {
  listChatOrganizations, sendMessage, startSession, submitLocation, submitPhoto,
  type ChatMessage, type ChatOrganization, type ChatResponse, type ComplaintSummary,
  type DuplicateMatch, type LocationPayload,
} from '@/shared/api/conversation'
import { cn } from '@/shared/utils/cn'

type ThreadMsg = ChatMessage & { at: number }

const DOMAIN_ICON: Record<string, ComponentType<{ className?: string }>> = {
  Electricity: TowerIcon, 'Water & Sewerage': Droplets, 'Natural Gas': Flame, 'Solid Waste': Trash2,
}
const DOMAIN_TINT: Record<string, string> = {
  Electricity: 'bg-amber-50 text-amber-600 dark:bg-amber-500/10 dark:text-amber-400',
  'Water & Sewerage': 'bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-400',
  'Natural Gas': 'bg-red-50 text-red-600 dark:bg-red-500/10 dark:text-red-400',
  'Solid Waste': 'bg-emerald-50 text-emerald-600 dark:bg-emerald-500/10 dark:text-emerald-400',
}

const ORG_LOGO: Record<string, ComponentType<{ className?: string }>> = {
  LESCO: LescoLogo,
  WASA: WasaLogo,
  SNGPL: SngplLogo,
  LWMC: LwmcLogo,
}
const ORG_FULL: Record<string, string> = {
  LESCO: 'Lahore Electric Supply Company',
  WASA: 'Water and Sanitation Agency',
  SNGPL: 'Sui Northern Gas Pipelines Limited',
  LWMC: 'Lahore Waste Management Company',
}

export function ChatPage() {
  const navigate = useNavigate()
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [org, setOrg] = useState<{ short_name: string; domain: string } | null>(null)
  const [thread, setThread] = useState<ThreadMsg[]>([])
  const [input, setInput] = useState('')
  const [finished, setFinished] = useState(false)
  const [result, setResult] = useState<{ complaintId: string; pdf: string | null; priority: string | null } | null>(null)
  const [expects, setExpects] = useState<'text' | 'location' | 'photo' | 'duplicate' | 'confirm'>('text')
  const [duplicate, setDuplicate] = useState<DuplicateMatch | null>(null)
  const [summary, setSummary] = useState<ComplaintSummary | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  const orgsQuery = useQuery({ queryKey: ['chat', 'orgs'], queryFn: listChatOrganizations })

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [thread])

  const stamp = (msgs: ChatMessage[]): ThreadMsg[] => msgs.map((m) => ({ ...m, at: Date.now() }))

  const applyTurn = (res: ChatResponse) => {
    setThread((prev) => [...prev, ...stamp(res.messages)])
    setFinished(res.finished)
    setExpects(res.expects ?? 'text')
    setDuplicate(res.duplicate ?? null)
    setSummary(res.summary ?? null)
    if (res.complaint_id) {
      setResult({ complaintId: res.complaint_id, pdf: res.pdf_url ?? null, priority: res.priority ?? null })
    }
  }

  const onTurnError = (err: unknown) =>
    setThread((prev) => [...prev, { role: 'assistant', content: err instanceof ApiError ? err.message : 'Something went wrong.', at: Date.now() }])

  const startMutation = useMutation({
    mutationFn: (orgId: number) => startSession(orgId),
    onSuccess: (res) => {
      setSessionId(res.session_id)
      setThread(stamp(res.messages))
      setFinished(res.finished)
      setExpects(res.expects ?? 'text')
    },
  })

  const sendMutation = useMutation({ mutationFn: (m: string) => sendMessage(sessionId as string, m), onSuccess: applyTurn, onError: onTurnError })
  const locationMutation = useMutation({ mutationFn: (p: LocationPayload) => submitLocation(sessionId as string, p), onSuccess: applyTurn, onError: onTurnError })
  const photoMutation = useMutation({ mutationFn: (f: File) => submitPhoto(sessionId as string, f), onSuccess: applyTurn, onError: onTurnError })

  const push = (content: string) => setThread((prev) => [...prev, { role: 'user', content, at: Date.now() }])

  const onSend = (event: FormEvent) => {
    event.preventDefault()
    const text = input.trim()
    if (!text || sendMutation.isPending || locationMutation.isPending || finished) return
    if (expects === 'location') {
      push(`📍 ${text}`)
      setInput('')
      locationMutation.mutate({ lat: null, lng: null, method: 'manual', address: text })
      return
    }
    push(text); setInput(''); sendMutation.mutate(text)
  }
  const onConfirmLocation = (payload: LocationPayload) => {
    if (locationMutation.isPending) return
    push(`📍 ${payload.address || 'Location shared'}`); locationMutation.mutate(payload)
  }
  const onUploadPhoto = (file: File) => { if (!photoMutation.isPending) { push('📷 Photo attached'); photoMutation.mutate(file) } }
  const onSkipPhoto = () => { if (!sendMutation.isPending) { push('Skip photo'); sendMutation.mutate('skip') } }
  const onDuplicateSubscribe = () => { if (!sendMutation.isPending) { push('Get updates on the existing complaint'); sendMutation.mutate('subscribe') } }
  const onDuplicateSubmitAnyway = () => { if (!sendMutation.isPending) { push('Submit a new complaint'); sendMutation.mutate('submit') } }
  const onConfirmSubmit = () => { if (!sendMutation.isPending) { setSummary(null); push('Submit complaint'); sendMutation.mutate('confirm') } }
  const onCancelComplaint = () => { if (!sendMutation.isPending) { setSummary(null); push('Cancel'); sendMutation.mutate('cancel') } }

  const reset = () => {
    setSessionId(null); setOrg(null); setThread([]); setFinished(false)
    setInput(''); setResult(null); setExpects('text'); setDuplicate(null); setSummary(null)
  }

  // ====================== (a) Organization picker ====================== #
  if (sessionId === null) {
    return (
      <div className="mx-auto max-w-xl">
        <div className="overflow-hidden rounded-2xl border border-border bg-muted/40 shadow-sm">
          {/* brand gradient header — consistent with the rest of the app */}
          <div className="flex items-center gap-2.5 bg-gradient-to-r from-[#2563EB] via-[#3B82F6] to-[#60A5FA] px-4 py-4 sm:gap-3 sm:px-6">
            <Link
              to="/citizen" aria-label="Back to home" title="Back to Home"
              className="rounded-lg p-1.5 text-slate-300 transition-colors hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
            >
              <ArrowLeft className="h-5 w-5" />
            </Link>
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white/10">
              <Bot className="h-5 w-5 text-white" aria-hidden />
            </span>
            <div className="leading-tight">
              <h1 className="text-base font-bold text-white sm:text-lg">File a Complaint</h1>
              <p className="text-[11px] text-blue-100">AI complaint assistant</p>
            </div>
          </div>

          {/* body */}
          <div className="p-5 sm:p-6">
            <h2 className="text-lg font-semibold">Choose organization</h2>
            <p className="mb-4 text-sm text-muted-foreground">Select the utility you want to file a complaint with.</p>

            {orgsQuery.isLoading ? (
              <div className="flex justify-center py-12"><Spinner size="lg" /></div>
            ) : orgsQuery.isError ? (
              <ErrorState title="Couldn’t load organizations" description="Make sure the backend is running." onRetry={() => orgsQuery.refetch()} />
            ) : (
              <div className="space-y-3">
                {orgsQuery.data?.map((o: ChatOrganization) => {
                  const Icon = ORG_LOGO[o.short_name] ?? DOMAIN_ICON[o.domain] ?? Bot
                  return (
                    <button
                      key={o.id}
                      onClick={() => { setOrg({ short_name: o.short_name, domain: o.domain }); startMutation.mutate(o.id) }}
                      disabled={startMutation.isPending}
                      className="group flex w-full items-center gap-4 rounded-xl border border-border bg-card p-3.5 text-left transition-all hover:border-primary/40 hover:shadow-elevated focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-60"
                    >
                      <span className={cn('flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-background/80', DOMAIN_TINT[o.domain] ?? 'bg-muted text-primary')}>
                        <Icon className={cn(ORG_LOGO[o.short_name] ? 'h-11 w-11' : 'h-6 w-6')} aria-hidden />
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="font-semibold leading-tight">{o.short_name}</div>
                        <div className="truncate text-sm text-muted-foreground">{ORG_FULL[o.short_name] ?? o.name}</div>
                      </div>
                      <ChevronRight className="h-5 w-5 shrink-0 text-muted-foreground/40 transition-all group-hover:translate-x-0.5 group-hover:text-primary" />
                    </button>
                  )
                })}
              </div>
            )}

            <div className="mt-5 flex items-center justify-center gap-1.5 text-xs text-muted-foreground">
              <ShieldCheck className="h-4 w-4 text-success" /> Your data is secure and protected
            </div>
          </div>
        </div>

        {startMutation.isPending && (
          <div className="mt-6 flex items-center justify-center gap-2 text-sm text-muted-foreground">
            <Spinner size="sm" /> Starting chat…
          </div>
        )}
      </div>
    )
  }

  // ====================== (c) Success screen ====================== #
  if (finished && result) {
    return (
      <div className="mx-auto max-w-md py-6">
        <motion.div initial={{ opacity: 0, scale: 0.96, y: 8 }} animate={{ opacity: 1, scale: 1, y: 0 }} transition={{ duration: 0.3 }}>
          <Card className="overflow-hidden p-8 text-center">
            {/* doc + check + confetti */}
            <div className="relative mx-auto mb-5 h-20 w-20">
              {['-left-3 top-0 bg-amber-400', 'right-0 -top-2 bg-blue-500', '-right-4 top-8 bg-cyan-500', 'left-0 -bottom-1 bg-blue-600', '-left-2 bottom-6 bg-[#1E40AF]'].map((c, i) => (
                <span key={i} className={cn('absolute h-2 w-2 rounded-full', c)} />
              ))}
              <span className="flex h-20 w-20 items-center justify-center rounded-2xl bg-primary/10">
                <FileText className="h-9 w-9 text-primary" />
              </span>
              <span className="absolute -bottom-1 -right-1 flex h-7 w-7 items-center justify-center rounded-full bg-success text-white ring-4 ring-card">
                <CheckCircle2 className="h-5 w-5" />
              </span>
            </div>

            <h2 className="text-xl font-bold tracking-tight">Complaint submitted successfully!</h2>

            <div className="mt-6 rounded-xl border border-border bg-muted/40 p-5">
              <div className="text-xs uppercase tracking-wide text-muted-foreground">Your Complaint ID</div>
              <div className="mt-1 text-2xl font-extrabold tracking-tight text-primary">{result.complaintId}</div>
              <p className="mt-2 text-sm text-muted-foreground">We have emailed and sent SMS with your complaint details.</p>
            </div>

            {result.priority === 'Critical' && (
              <div className="mt-4 flex items-start gap-2 rounded-lg border border-danger/30 bg-danger/10 p-3 text-left text-sm text-danger">
                <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" />
                <span>Gas leak emergency: evacuate now, avoid flames/switches, and call the emergency helpline immediately. Logged as CRITICAL.</span>
              </div>
            )}

            <div className="mt-6 space-y-2.5">
              {result.pdf && (
                <a href={pdfUrl(result.pdf)} target="_blank" rel="noreferrer" className="block">
                  <Button fullWidth className="bg-[#0F172A] hover:bg-[#1E293B]" leftIcon={<Download className="h-4 w-4" />}>
                    Download PDF
                  </Button>
                </a>
              )}
              <Button fullWidth variant="outline" leftIcon={<Search className="h-4 w-4" />} onClick={() => navigate('/citizen/track')}>
                Track this complaint
              </Button>
            </div>
          </Card>
        </motion.div>
      </div>
    )
  }

  // ====================== (b) Conversation ====================== #
  const Icon = org ? ORG_LOGO[org.short_name] ?? DOMAIN_ICON[org.domain] ?? Bot : Bot
  const isOrgLogo = org ? !!ORG_LOGO[org.short_name] : false
  return (
    <div className="mx-auto flex max-w-2xl flex-col" style={{ height: 'calc(100dvh - 2rem)' }}>
      <Card className="flex flex-1 flex-col overflow-hidden p-0">
        {/* brand gradient chat header */}
        <div className="flex items-center gap-3 bg-gradient-to-r from-[#2563EB] via-[#3B82F6] to-[#60A5FA] px-4 py-3 text-white">
          <button onClick={reset} aria-label="Back to organizations" className="rounded-lg p-1.5 text-slate-300 transition-colors hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400">
            <ArrowLeft className="h-5 w-5" />
          </button>
          <span className={cn('flex h-9 w-9 items-center justify-center overflow-hidden rounded-lg', isOrgLogo ? 'bg-white' : 'bg-white/10')}>
            <Icon className={cn(isOrgLogo ? 'h-8 w-8' : 'h-5 w-5 text-white')} aria-hidden />
          </span>
          <div className="flex-1 leading-tight">
            <div className="text-sm font-semibold">{org?.short_name ?? 'Complaint'} · {org?.domain ?? ''}</div>
            <div className="text-[11px] text-blue-100">AI complaint assistant</div>
          </div>
          <button onClick={reset} aria-label="Restart conversation" className="rounded-lg p-1.5 text-slate-300 transition-colors hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400">
            <MoreVertical className="h-5 w-5" />
          </button>
        </div>

        {/* single scroll region: thread + inline input cards scroll together */}
        <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto bg-muted/20" role="log" aria-live="polite" aria-relevant="additions" aria-label="Conversation">
          <div className="space-y-4 p-4">
            {thread.map((m, i) => <Bubble key={i} message={m} Avatar={Icon} isOrgLogo={isOrgLogo} />)}
            {sendMutation.isPending && (
              <div className="flex items-center gap-2">
                <span className={cn('flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-xl', isOrgLogo ? 'bg-white ring-1 ring-border' : 'bg-[#0F172A]')}>
                  <Icon className={cn(isOrgLogo ? 'h-7 w-7' : 'h-4 w-4 text-white')} aria-hidden />
                </span>
                <span className="flex gap-1 rounded-2xl rounded-tl-sm bg-muted px-4 py-3">
                  {[0, 1, 2].map((d) => (
                    <motion.span key={d} className="h-1.5 w-1.5 rounded-full bg-muted-foreground/60"
                      animate={{ opacity: [0.3, 1, 0.3] }} transition={{ duration: 1, repeat: Infinity, delay: d * 0.2 }} />
                  ))}
                </span>
              </div>
            )}
          </div>

          {/* inline special-input cards — part of the same scroll */}
          {expects === 'location' && (
            <div className="border-t border-border bg-card p-3">
              <p className="mb-2 text-xs text-muted-foreground">Pin the exact spot, use GPS, or just type your address below.</p>
              <MapPicker onConfirm={onConfirmLocation} submitting={locationMutation.isPending} />
            </div>
          )}
          {expects === 'photo' && (
            <div className="border-t border-border bg-card p-3">
              <PhotoUpload onUpload={onUploadPhoto} onSkip={onSkipPhoto} uploading={photoMutation.isPending} />
            </div>
          )}
          {expects === 'duplicate' && duplicate && (
            <div className="border-t border-border bg-card p-3">
              <DuplicateNotice match={duplicate} onSubscribe={onDuplicateSubscribe} onSubmitAnyway={onDuplicateSubmitAnyway} busy={sendMutation.isPending} />
            </div>
          )}
          {expects === 'confirm' && summary && (
            <div className="border-t border-border bg-card p-3">
              <SummaryCard
                summary={summary}
                onSubmit={onConfirmSubmit}
                onCancel={onCancelComplaint}
                busy={sendMutation.isPending}
              />
            </div>
          )}
        </div>

        {/* persistent composer */}
        <form onSubmit={onSend} className="flex items-end gap-2 border-t border-border bg-card p-3">
          <VoiceButton onTranscript={(t) => setInput((prev) => (prev ? `${prev} ${t}` : t))} disabled={finished} />
          <Textarea
            rows={1} className="min-h-[44px] flex-1 resize-none"
            placeholder={expects === 'location' ? 'Or type your address…' : 'Type a message…'}
            value={input} onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) onSend(e) }}
          />
          <Button type="submit" size="icon" className="rounded-full" disabled={!input.trim()} loading={sendMutation.isPending || (expects === 'location' && locationMutation.isPending)} aria-label="Send">
            <Send className="h-5 w-5" />
          </Button>
        </form>
      </Card>

    </div>
  )
}

function Bubble({
  message, Avatar = Bot, isOrgLogo = false,
}: {
  message: ThreadMsg
  Avatar?: ComponentType<{ className?: string }>
  isOrgLogo?: boolean
}) {
  const isUser = message.role === 'user'
  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[82%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-primary px-4 py-2 text-sm text-primary-foreground shadow-sm">
          {message.content}
        </div>
      </div>
    )
  }
  return (
    <div className="flex items-start gap-2">
      <span className={cn('flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-xl', isOrgLogo ? 'bg-white ring-1 ring-border' : 'bg-[#0F172A]')}>
        <Avatar className={cn(isOrgLogo ? 'h-7 w-7' : 'h-4 w-4 text-white')} aria-hidden />
      </span>
      <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-tl-sm bg-card px-4 py-2 text-sm shadow-sm ring-1 ring-border">
        {message.content}
      </div>
    </div>
  )
}

const PRIORITY_STYLE: Record<string, string> = {
  Critical: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-400',
  High: 'bg-orange-100 text-orange-700 dark:bg-orange-500/15 dark:text-orange-400',
  Medium: 'bg-amber-100 text-amber-700 dark:bg-amber-500/15 dark:text-amber-400',
  Low: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-400',
}

function SummaryCard({
  summary, onSubmit, onCancel, busy,
}: {
  summary: ComplaintSummary
  onSubmit: () => void
  onCancel: () => void
  busy: boolean
}) {
  const priority = summary.priority ?? 'Medium'
  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
      {/* header */}
      <div className="flex items-center justify-between gap-3 border-b border-border bg-muted/40 px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10">
            <FileText className="h-4 w-4 text-primary" />
          </span>
          <div className="text-sm font-semibold">Review your complaint</div>
        </div>
        <span className={cn('rounded-full px-2.5 py-1 text-xs font-semibold', PRIORITY_STYLE[priority] ?? PRIORITY_STYLE.Medium)}>
          {priority} priority
        </span>
      </div>

      {/* details */}
      <dl className="divide-y divide-border/70">
        {summary.items.map((item, i) => (
          <div key={i} className="grid grid-cols-[7.5rem_1fr] gap-3 px-4 py-2.5">
            <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{item.label}</dt>
            <dd className="break-words text-sm font-medium text-foreground">{item.value}</dd>
          </div>
        ))}
        {summary.photo?.attached && (
          <div className="grid grid-cols-[7.5rem_1fr] gap-3 px-4 py-2.5">
            <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Photo</dt>
            <dd className="flex items-center gap-1.5 text-sm font-medium text-foreground">
              <Camera className="h-4 w-4 text-muted-foreground" />
              Attached
              {summary.photo.verified ? (
                <span className="inline-flex items-center gap-1 text-success">
                  <CheckCircle2 className="h-3.5 w-3.5" /> AI-verified
                </span>
              ) : (
                <span className="text-muted-foreground">(officer will review)</span>
              )}
            </dd>
          </div>
        )}
      </dl>

      {/* actions */}
      <div className="flex flex-col gap-2 border-t border-border bg-muted/30 p-3 sm:flex-row-reverse">
        <Button
          className="flex-1"
          onClick={onSubmit}
          loading={busy}
          leftIcon={<CheckCircle2 className="h-4 w-4" />}
        >
          Submit Complaint
        </Button>
        <Button
          variant="outline"
          className="flex-1"
          onClick={onCancel}
          disabled={busy}
          leftIcon={<X className="h-4 w-4" />}
        >
          Cancel
        </Button>
      </div>
    </div>
  )
}
