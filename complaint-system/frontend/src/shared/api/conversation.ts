import { api, apiClient } from './client'

export interface ChatOrganization {
  id: number
  name: string
  short_name: string
  domain: string
}

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
}

export interface ChatResponse {
  session_id: string
  org_id: number
  language: string
  stage: string
  status: string
  complaint_type?: string | null
  priority?: string | null
  finished: boolean
  messages: ChatMessage[]
  collected?: Record<string, unknown> | null
  field_progress?: { collected: number; total: number } | null
  complaint_id?: string | null
  pdf_url?: string | null
  expects?: 'text' | 'location' | 'photo' | 'duplicate' | 'confirm'
  summary?: ComplaintSummary | null
  photo_verdict?: { verified: boolean | null; confidence: number; reason: string } | null
  duplicate?: DuplicateMatch | null
}

export interface ComplaintSummaryItem {
  label: string
  value: string
}

export interface ComplaintSummary {
  items: ComplaintSummaryItem[]
  photo: { attached: boolean; verified: boolean } | null
  priority: string | null
}

export interface DuplicateMatch {
  complaint_id: string
  distance_m: number
  status?: string | null
  created_at?: string | null
  type?: string | null
}

export interface TranscriptionResponse {
  text: string
}

export function listChatOrganizations(): Promise<ChatOrganization[]> {
  return api.get<ChatOrganization[]>('/api/conversation/organizations')
}

export function startSession(orgId: number): Promise<ChatResponse> {
  return api.post<ChatResponse>('/api/conversation/sessions', { org_id: orgId })
}

export function sendMessage(sessionId: string, message: string): Promise<ChatResponse> {
  return api.post<ChatResponse>(`/api/conversation/sessions/${sessionId}/messages`, { message })
}

export interface LocationPayload {
  lat: number | null
  lng: number | null
  method: 'gps' | 'pin' | 'manual'
  address: string | null
}

export function submitLocation(sessionId: string, payload: LocationPayload): Promise<ChatResponse> {
  return api.post<ChatResponse>(`/api/conversation/sessions/${sessionId}/location`, payload)
}

export function submitPhoto(sessionId: string, file: File): Promise<ChatResponse> {
  const form = new FormData()
  form.append('file', file)
  return apiClient
    .post<ChatResponse>(`/api/conversation/sessions/${sessionId}/photo`, form, {
      headers: { 'Content-Type': undefined },
    })
    .then((r) => r.data)
}

export function transcribe(audio: Blob): Promise<TranscriptionResponse> {
  const form = new FormData()
  form.append('file', audio, 'recording.webm')
  return apiClient
    .post<TranscriptionResponse>('/api/conversation/transcribe', form, {
      headers: { 'Content-Type': undefined },
    })
    .then((r) => r.data)
}
