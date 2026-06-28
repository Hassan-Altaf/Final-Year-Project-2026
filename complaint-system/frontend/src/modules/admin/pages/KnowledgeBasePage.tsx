import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileStack, Hash, Layers, RefreshCw, Search, Trash2, Upload, UploadCloud } from 'lucide-react'
import { useEffect, useRef, useState, type DragEvent } from 'react'

import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  DataTable,
  Dialog,
  DialogBody,
  DialogClose,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  EmptyState,
  Select,
  Spinner,
  Textarea,
  useToast,
  type Column,
} from '@/design-system/primitives'
import { ApiError } from '@/shared/api/types'
import {
  deleteDocument,
  getIndexStats,
  listDocuments,
  listOrganizations,
  reindexOrganization,
  retrieve,
  uploadDocument,
  type ComplaintTypeMatch,
  type KbDocument,
  type RetrieveResponse,
} from '@/shared/api/rag'
import { cn } from '@/shared/utils/cn'

const statusVariant: Record<KbDocument['status'], 'success' | 'warning' | 'danger'> = {
  INDEXED: 'success',
  PENDING: 'warning',
  FAILED: 'danger',
}
const priorityVariant: Record<string, 'neutral' | 'info' | 'warning' | 'danger'> = {
  Low: 'neutral',
  Medium: 'info',
  High: 'warning',
  Critical: 'danger',
}

export function KnowledgeBasePage() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const fileRef = useRef<HTMLInputElement>(null)

  const [orgId, setOrgId] = useState<number | null>(null)
  const [toDelete, setToDelete] = useState<KbDocument | null>(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<RetrieveResponse | null>(null)
  const [dragging, setDragging] = useState(false)
  const [progress, setProgress] = useState(0)

  const orgsQuery = useQuery({ queryKey: ['rag', 'orgs'], queryFn: listOrganizations })

  useEffect(() => {
    if (orgId === null && orgsQuery.data && orgsQuery.data.length > 0) {
      setOrgId(orgsQuery.data[0].id)
    }
  }, [orgId, orgsQuery.data])

  const docsQuery = useQuery({
    queryKey: ['rag', 'docs', orgId],
    queryFn: () => listDocuments(orgId as number),
    enabled: orgId !== null,
  })
  const statsQuery = useQuery({
    queryKey: ['rag', 'stats', orgId],
    queryFn: () => getIndexStats(orgId as number),
    enabled: orgId !== null,
  })

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['rag', 'docs', orgId] })
    queryClient.invalidateQueries({ queryKey: ['rag', 'stats', orgId] })
  }

  const uploadMutation = useMutation({
    mutationFn: (file: File) => uploadDocument(orgId as number, file, setProgress),
    onSuccess: (doc) => {
      setProgress(0)
      if (fileRef.current) fileRef.current.value = ''
      if (doc.status === 'FAILED') {
        toast.error('Document failed to index', doc.error ?? undefined)
      } else {
        toast.success('Indexed', `“${doc.title}” → ${doc.chunk_count} complaint types.`)
      }
      invalidate()
    },
    onError: (err) => {
      setProgress(0)
      toast.error('Upload failed', err instanceof ApiError ? err.message : undefined)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => deleteDocument(id),
    onSuccess: () => {
      toast.success('Document deleted')
      setToDelete(null)
      invalidate()
    },
    onError: (err) => toast.error('Delete failed', err instanceof ApiError ? err.message : undefined),
  })

  const reindexMutation = useMutation({
    mutationFn: () => reindexOrganization(orgId as number),
    onSuccess: (res) => {
      toast.success('Re-indexed', `${res.chunks} entries embedded.`)
      invalidate()
    },
    onError: (err) => toast.error('Re-index failed', err instanceof ApiError ? err.message : undefined),
  })

  const retrieveMutation = useMutation({
    mutationFn: () => retrieve(orgId as number, query.trim(), undefined, 5),
    onSuccess: (res) => setResults(res),
    onError: (err) => toast.error('Retrieval failed', err instanceof ApiError ? err.message : undefined),
  })

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0 || orgId === null) return
    uploadMutation.mutate(files[0])
  }

  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setDragging(false)
    handleFiles(e.dataTransfer.files)
  }

  const columns: Column<KbDocument>[] = [
    { key: 'title', header: 'Title', accessor: (r) => r.title, sortable: true, className: 'font-medium' },
    { key: 'source_filename', header: 'File', render: (r) => r.source_filename ?? '—' },
    { key: 'chunk_count', header: 'Types', accessor: (r) => r.chunk_count, sortable: true, align: 'right' },
    {
      key: 'status',
      header: 'Status',
      accessor: (r) => r.status,
      sortable: true,
      render: (r) => <Badge variant={statusVariant[r.status]}>{r.status}</Badge>,
    },
    {
      key: 'actions',
      header: '',
      align: 'right',
      render: (r) => (
        <Button variant="ghost" size="sm" onClick={() => setToDelete(r)} aria-label={`Delete ${r.title}`}>
          <Trash2 className="h-4 w-4 text-danger" />
        </Button>
      ),
    },
  ]

  const stats = statsQuery.data
  const statCards = [
    { label: 'Documents', value: stats?.documents ?? '—', icon: FileStack },
    { label: 'Complaint types', value: stats?.chunks ?? '—', icon: Layers },
    { label: 'Vectors', value: stats?.vectors ?? '—', icon: Hash },
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Knowledge Base</h1>
          <p className="text-muted-foreground">
            Upload structured YAML docs — each complaint type’s fields, validation &amp; prompts are
            indexed for retrieval.
          </p>
        </div>
        <div className="flex items-end gap-2">
          {orgsQuery.data && orgsQuery.data.length > 0 && (
            <Select
              aria-label="Organization"
              className="w-56"
              value={orgId !== null ? String(orgId) : ''}
              onChange={(e) => {
                setOrgId(Number(e.target.value))
                setResults(null)
              }}
              options={orgsQuery.data.map((o) => ({ label: `${o.short_name} — ${o.name}`, value: String(o.id) }))}
            />
          )}
          <Button
            variant="outline"
            onClick={() => reindexMutation.mutate()}
            loading={reindexMutation.isPending}
            disabled={orgId === null}
            leftIcon={<RefreshCw className="h-4 w-4" />}
          >
            Re-index
          </Button>
        </div>
      </div>

      {orgsQuery.isError ? (
        <EmptyState
          title="Couldn’t load organizations"
          description="Ensure you’re signed in as an admin and the backend is running."
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            {statCards.map((s) => (
              <Card key={s.label}>
                <CardContent className="flex items-center justify-between p-5">
                  <div>
                    <div className="text-sm text-muted-foreground">{s.label}</div>
                    <div className="mt-1 text-2xl font-bold">{s.value}</div>
                  </div>
                  <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-muted">
                    <s.icon className="h-5 w-5 text-primary" aria-hidden="true" />
                  </span>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Drag-and-drop upload */}
          <Card>
            <CardHeader>
              <CardTitle>Upload knowledge document</CardTitle>
              <CardDescription>Structured YAML (.yaml / .yml). Max 10 MB.</CardDescription>
            </CardHeader>
            <CardContent>
              <div
                role="button"
                tabIndex={0}
                onClick={() => fileRef.current?.click()}
                onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && fileRef.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault()
                  setDragging(true)
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={onDrop}
                className={cn(
                  'flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
                  dragging ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50',
                  orgId === null && 'pointer-events-none opacity-50',
                )}
              >
                <UploadCloud className="mb-3 h-8 w-8 text-muted-foreground" />
                <p className="text-sm font-medium">
                  Drag &amp; drop a YAML file here, or <span className="text-primary">browse</span>
                </p>
                <p className="mt-1 text-xs text-muted-foreground">One file per organization</p>
                <input
                  ref={fileRef}
                  type="file"
                  accept=".yaml,.yml,text/yaml,application/x-yaml"
                  className="hidden"
                  onChange={(e) => handleFiles(e.target.files)}
                />
              </div>
              {uploadMutation.isPending && (
                <div className="mt-4">
                  <div className="mb-1 flex items-center justify-between text-xs text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <Upload className="h-3.5 w-3.5" /> Uploading &amp; indexing…
                    </span>
                    <span>{progress}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
                    <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${progress}%` }} />
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <DataTable<KbDocument>
            columns={columns}
            data={docsQuery.data ?? []}
            rowKey={(r) => String(r.id)}
            loading={docsQuery.isLoading}
            emptyTitle="No documents yet"
            emptyDescription="Upload a structured YAML knowledge document to build this organization’s index."
          />

          {/* Structured retrieval tester */}
          <Card>
            <CardHeader>
              <CardTitle>Test retrieval</CardTitle>
              <CardDescription>
                Query the index the way the chatbot will — returns matched complaint types + their field schema.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
                <Textarea
                  label="Query"
                  className="flex-1"
                  rows={2}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="e.g. there is a gas leak / mera bijli ka bill zyada aya"
                />
                <Button
                  onClick={() => retrieveMutation.mutate()}
                  loading={retrieveMutation.isPending}
                  disabled={orgId === null || !query.trim()}
                  leftIcon={<Search className="h-4 w-4" />}
                >
                  Retrieve
                </Button>
              </div>

              {retrieveMutation.isPending ? (
                <div className="flex justify-center py-6">
                  <Spinner />
                </div>
              ) : results ? (
                results.matches.length === 0 ? (
                  <EmptyState title="No matches" description="Try a different query, or upload/seed documents." />
                ) : (
                  <div className="space-y-4">
                    {results.matches.map((m) => (
                      <MatchCard key={m.complaint_type} match={m} />
                    ))}
                  </div>
                )
              ) : null}
            </CardContent>
          </Card>
        </>
      )}

      <Dialog open={toDelete !== null} onOpenChange={(open) => !open && setToDelete(null)}>
        <DialogHeader>
          <DialogTitle>Delete document?</DialogTitle>
          <DialogDescription>
            “{toDelete?.title}” ({toDelete?.chunk_count} complaint types) will be removed and the index rebuilt.
          </DialogDescription>
        </DialogHeader>
        <DialogBody>
          <p className="text-sm text-muted-foreground">This action cannot be undone.</p>
        </DialogBody>
        <DialogFooter>
          <DialogClose />
          <Button
            variant="danger"
            loading={deleteMutation.isPending}
            onClick={() => toDelete && deleteMutation.mutate(toDelete.id)}
          >
            Delete
          </Button>
        </DialogFooter>
      </Dialog>
    </div>
  )
}

function MatchCard({ match }: { match: ComplaintTypeMatch }) {
  return (
    <div className="rounded-lg border border-border p-4">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="font-semibold">{match.label}</span>
        <Badge variant="outline">{match.complaint_type}</Badge>
        <Badge variant={priorityVariant[match.priority] ?? 'neutral'}>{match.priority}</Badge>
        <Badge variant="primary" size="sm">
          score {match.score.toFixed(3)}
        </Badge>
      </div>
      {match.description && <p className="mb-3 text-sm text-muted-foreground">{match.description}</p>}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border text-left text-xs uppercase tracking-wide text-muted-foreground">
              <th className="py-1.5 pr-3">Field</th>
              <th className="py-1.5 pr-3">Type</th>
              <th className="py-1.5 pr-3">Req</th>
              <th className="py-1.5">Prompt</th>
            </tr>
          </thead>
          <tbody>
            {match.fields.map((f) => (
              <tr key={f.name} className="border-b border-border/50 last:border-0">
                <td className="py-1.5 pr-3 font-medium">{f.label}</td>
                <td className="py-1.5 pr-3 text-muted-foreground">{f.data_type}</td>
                <td className="py-1.5 pr-3">{f.required ? '✓' : '—'}</td>
                <td className="py-1.5 text-muted-foreground">{f.prompt_en}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
