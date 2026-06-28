import { api, apiClient } from './client'

export interface Organization {
  id: number
  name: string
  short_name: string
  domain: string
  helpline?: string | null
  logo_path?: string | null
}

export interface KbDocument {
  id: number
  org_id: number
  title: string
  source_filename?: string | null
  content_type?: string | null
  char_count: number
  chunk_count: number
  status: 'PENDING' | 'INDEXED' | 'FAILED'
  error?: string | null
  created_at: string
  updated_at: string
}

export interface IndexStats {
  org_id: number
  documents: number
  chunks: number
  vectors: number
  indexed: boolean
}

// --- Structured retrieval contract (mirrors the rag-service schemas) -------- #
export interface FieldSchema {
  name: string
  label: string
  data_type: string
  validation: string
  required: boolean
  prompt_en: string
  prompt_ur: string
  choices: string[]
}

export interface ComplaintTypeMatch {
  complaint_type: string
  label: string
  description: string
  priority: string
  keywords: string[]
  self_help_en: string
  self_help_ur: string
  fields: FieldSchema[]
  score: number
}

export interface ContextChunk {
  complaint_type: string
  content: string
  score: number
}

export interface RetrieveResponse {
  org_id: number
  query: string
  matches: ComplaintTypeMatch[]
  context_chunks: ContextChunk[]
}

export function listOrganizations(): Promise<Organization[]> {
  return api.get<Organization[]>('/api/auth/organizations')
}

export function listDocuments(orgId: number): Promise<KbDocument[]> {
  return api.get<KbDocument[]>('/api/rag/documents', { params: { org_id: orgId } })
}

export function uploadDocument(
  orgId: number,
  file: File,
  onProgress?: (percent: number) => void,
): Promise<KbDocument> {
  const form = new FormData()
  form.append('org_id', String(orgId))
  form.append('file', file)
  return apiClient
    .post<KbDocument>('/api/rag/documents', form, {
      headers: { 'Content-Type': undefined },
      onUploadProgress: (event) => {
        if (onProgress && event.total) {
          onProgress(Math.round((event.loaded / event.total) * 100))
        }
      },
    })
    .then((r) => r.data)
}

export function deleteDocument(documentId: number): Promise<{ success: boolean; org_id: number }> {
  return api.delete(`/api/rag/documents/${documentId}`)
}

export function reindexOrganization(orgId: number): Promise<{ org_id: number; chunks: number }> {
  return api.post('/api/rag/reindex', null, { params: { org_id: orgId } })
}

export function getIndexStats(orgId: number): Promise<IndexStats> {
  return api.get<IndexStats>('/api/rag/index', { params: { org_id: orgId } })
}

export function retrieve(
  orgId: number,
  query: string,
  complaintType?: string,
  topK = 5,
): Promise<RetrieveResponse> {
  return api.post<RetrieveResponse>('/api/rag/retrieve', {
    org_id: orgId,
    query,
    complaint_type: complaintType ?? null,
    top_k: topK,
  })
}
