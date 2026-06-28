import { useMutation } from '@tanstack/react-query'
import { ArrowLeft, CheckCircle2 } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import {
  Badge, Button, Card, CardContent, CardHeader, CardTitle, ErrorState, Input, Textarea,
} from '@/design-system/primitives'
import { submitFeedback, trackComplaint, type TrackResponse } from '@/shared/api/complaint'
import { ApiError } from '@/shared/api/types'
import { useComplaintsStore } from '@/shared/store/complaintsStore'
import { cn } from '@/shared/utils/cn'

import { StarRating } from '../components/StarRating'

const STATUS_TONE: Record<string, 'neutral' | 'info' | 'primary' | 'success' | 'danger'> = {
  Submitted: 'neutral', Assigned: 'info', 'In Progress': 'primary',
  Resolved: 'success', Closed: 'neutral', Escalated: 'danger',
}
const PRIORITY_PILL: Record<string, string> = {
  Low: 'bg-slate-100 text-slate-600 dark:bg-slate-500/15 dark:text-slate-300',
  Medium: 'bg-amber-100 text-amber-700 dark:bg-amber-500/15 dark:text-amber-400',
  High: 'bg-red-100 text-red-600 dark:bg-red-500/15 dark:text-red-400',
  Critical: 'bg-red-100 text-red-700 dark:bg-red-500/15 dark:text-red-400',
}
const RESOLVED = new Set(['Resolved', 'Closed'])
const fmt = (iso: string) => {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}

export function TrackPage() {
  const [id, setId] = useState('')
  const addSaved = useComplaintsStore((s) => s.add)
  const mutation = useMutation({ mutationFn: (cid: string) => trackComplaint(cid) })
  const data = mutation.data as TrackResponse | undefined

  useEffect(() => {
    if (mutation.isSuccess && mutation.variables) addSaved(mutation.variables)
  }, [mutation.isSuccess, mutation.variables, addSaved])

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    if (id.trim()) mutation.mutate(id.trim())
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-muted/40 shadow-sm">
      {/* brand gradient section header — back button integrated on the left */}
      <div className="flex items-center gap-2.5 bg-gradient-to-r from-[#2563EB] via-[#3B82F6] to-[#60A5FA] px-4 py-4 sm:gap-3 sm:px-6">
        <Link
          to="/citizen" aria-label="Back to home" title="Back to Home"
          className="rounded-lg p-1.5 text-slate-300 transition-colors hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-400"
        >
          <ArrowLeft className="h-5 w-5" />
        </Link>
        <h1 className="text-base font-bold uppercase tracking-wide text-white sm:text-lg">Track Complaint</h1>
      </div>

      {/* body */}
      <div className="grid gap-5 p-5 sm:p-6 lg:grid-cols-3">
        {/* ---- left: search + result ---- */}
        <div className="space-y-5">
          <Card className="p-5">
            <h2 className="text-2xl font-bold tracking-tight">Track your complaint</h2>
            <p className="mt-1 text-sm text-muted-foreground">Enter your Complaint ID to view status</p>
            <form onSubmit={onSubmit} className="mt-4 space-y-2">
              <Input
                placeholder="e.g. LESCO-2026-00001"
                value={id}
                inputMode="text"
                autoCapitalize="characters"
                onChange={(e) => setId(e.target.value.toUpperCase().replace(/[^A-Z0-9-]/g, ''))}
                aria-label="Complaint ID"
              />
              <p className="text-xs text-muted-foreground">Format: ORG-YEAR-NUMBER (e.g. LESCO-2026-00001)</p>
              <Button type="submit" fullWidth loading={mutation.isPending} disabled={!id.trim()} className="!mt-3">
                Track Complaint
              </Button>
            </form>
            <p className="mt-3 text-center text-xs text-muted-foreground">
              Don’t have an ID?{' '}
              <Link to="/citizen/chat" className="font-medium text-primary hover:underline">File a new complaint</Link>
            </p>
          </Card>

          {mutation.isError && (
            <ErrorState
              title="Couldn’t find that complaint"
              description={mutation.error instanceof ApiError ? mutation.error.message : 'Please check the ID and try again.'}
            />
          )}

          {data && (
            <Card>
              <CardContent className="p-5">
                <div className="flex items-center justify-between">
                  <span className="text-base font-bold">Result</span>
                  <Badge variant={STATUS_TONE[data.status] ?? 'neutral'}>{data.status}</Badge>
                </div>
                <div className="mt-4 text-xs uppercase tracking-wide text-muted-foreground">Complaint ID</div>
                <div className="text-2xl font-extrabold tracking-tight">{data.complaint_id}</div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <span className={cn('rounded-md px-2.5 py-1 text-xs font-semibold', PRIORITY_PILL[data.priority] ?? PRIORITY_PILL.Low)}>
                    Priority: {data.priority}
                  </span>
                  <span className="rounded-md bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-700 dark:bg-amber-500/15 dark:text-amber-400">
                    Organization: {data.complaint_id.split('-')[0]}
                  </span>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* ---- middle: status timeline ---- */}
        {data ? (
          <Card>
            <CardHeader><CardTitle className="text-base">Status Timeline</CardTitle></CardHeader>
            <CardContent>
              <ol className="space-y-1">
                {data.timeline.map((item, i) => {
                  const last = i === data.timeline.length - 1
                  const resolved = RESOLVED.has(item.status)
                  const done = i === 0 || resolved
                  return (
                    <li key={i} className="flex gap-3">
                      <div className="flex flex-col items-center">
                        {done ? (
                          <CheckCircle2 className="h-5 w-5 text-success" />
                        ) : (
                          <span className="flex h-5 w-5 items-center justify-center rounded-full border-2 border-primary">
                            <span className="h-2 w-2 rounded-full bg-primary" />
                          </span>
                        )}
                        {!last && <span className="my-1 w-0.5 flex-1 bg-border" />}
                      </div>
                      <div className={cn('flex-1 pb-4', resolved && 'rounded-lg bg-emerald-50 px-3 py-2 dark:bg-emerald-500/10')}>
                        <div className="text-sm font-semibold">{item.status}</div>
                        {item.note && <div className="text-sm text-muted-foreground">{item.note}</div>}
                        <div className="mt-0.5 text-xs text-muted-foreground">{fmt(item.at)}</div>
                      </div>
                    </li>
                  )
                })}
              </ol>
            </CardContent>
          </Card>
        ) : (
          <EmptyTimeline />
        )}

        {/* ---- right: resolution feedback ---- */}
        {data ? <FeedbackCard complaint={data} /> : <EmptyFeedback />}
      </div>
    </div>
  )
}

function FeedbackCard({ complaint }: { complaint: TrackResponse }) {
  const [rating, setRating] = useState(0)
  const [comments, setComments] = useState('')
  const [done, setDone] = useState(false)

  useEffect(() => { setRating(0); setComments(''); setDone(false) }, [complaint.complaint_id])

  const mutation = useMutation({
    mutationFn: () => submitFeedback(complaint.complaint_id, rating, comments),
    onSuccess: () => setDone(true),
  })

  const submitted = complaint.feedback_submitted || done

  return (
    <Card>
      <CardHeader><CardTitle className="text-base">Resolution Feedback</CardTitle></CardHeader>
      <CardContent>
        {!RESOLVED.has(complaint.status) ? (
          <p className="text-sm text-muted-foreground">
            You’ll be able to rate the resolution once your complaint is resolved.
          </p>
        ) : submitted ? (
          <div className="flex flex-col items-center justify-center py-6 text-center">
            <span className="flex h-14 w-14 items-center justify-center rounded-full bg-success/10 ring-8 ring-success/5">
              <CheckCircle2 className="h-7 w-7 text-success" />
            </span>
            <h3 className="mt-4 text-base font-semibold tracking-tight">Feedback received</h3>
            {done && rating > 0 && (
              <div className="mt-3">
                <StarRating value={rating} readOnly />
              </div>
            )}
            <p className="mt-3 max-w-xs text-sm text-muted-foreground">
              Thank you for taking the time to rate this resolution. Your input helps us
              improve service quality across the network.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <p className="text-sm text-muted-foreground">How would you rate the resolution?</p>
            <StarRating value={rating} onChange={setRating} />
            <p className="text-sm font-medium">{rating} out of 5</p>
            <div>
              <label htmlFor="fb-comments" className="mb-1 block text-sm font-medium">Comments (optional)</label>
              <Textarea
                id="fb-comments" rows={3} maxLength={300} placeholder="Tell us about your experience…"
                value={comments} onChange={(e) => setComments(e.target.value)}
              />
              <div className="mt-1 text-right text-xs text-muted-foreground">{comments.length}/300</div>
            </div>
            {mutation.isError && (
              <p className="text-sm text-danger">
                {mutation.error instanceof ApiError ? mutation.error.message : 'Could not submit feedback.'}
              </p>
            )}
            <Button fullWidth disabled={rating < 1} loading={mutation.isPending} onClick={() => mutation.mutate()}>
              Submit Feedback
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

const STAGES = [
  { name: 'Submitted', desc: 'Your complaint is registered in the system.' },
  { name: 'Assigned', desc: 'Routed to the relevant officer or field team.' },
  { name: 'In Progress', desc: 'The team is actively working on your issue.' },
  { name: 'Resolved', desc: 'Your complaint is resolved and closed.' },
]

/** Placeholder timeline shown before a complaint is looked up — explains the journey. */
function EmptyTimeline() {
  return (
    <Card>
      <CardHeader><CardTitle className="text-base">Status Timeline</CardTitle></CardHeader>
      <CardContent>
        <p className="mb-4 text-sm text-muted-foreground">
          Enter your Complaint ID to view live status. Here’s how a complaint progresses:
        </p>
        <ol className="space-y-1">
          {STAGES.map((s, i) => (
            <li key={s.name} className="flex gap-3">
              <div className="flex flex-col items-center">
                <span className="flex h-5 w-5 items-center justify-center rounded-full border-2 border-muted-foreground/30">
                  <span className="h-1.5 w-1.5 rounded-full bg-muted-foreground/40" />
                </span>
                {i < STAGES.length - 1 && <span className="my-1 w-0.5 flex-1 bg-border" />}
              </div>
              <div className="pb-4">
                <div className="text-sm font-semibold text-muted-foreground">{s.name}</div>
                <div className="text-sm text-muted-foreground/80">{s.desc}</div>
              </div>
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  )
}

/** Placeholder feedback panel shown before a complaint is looked up. */
function EmptyFeedback() {
  return (
    <Card>
      <CardHeader><CardTitle className="text-base">Resolution Feedback</CardTitle></CardHeader>
      <CardContent>
        <div className="flex flex-col items-center justify-center py-6 text-center">
          <StarRating value={0} readOnly />
          <p className="mt-3 text-sm text-muted-foreground">
            Once your complaint is resolved, you can rate the resolution and share your feedback here.
          </p>
        </div>
      </CardContent>
    </Card>
  )
}
