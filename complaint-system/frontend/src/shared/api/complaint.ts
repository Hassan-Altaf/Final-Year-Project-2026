import { api, apiBaseUrl } from './client'

export interface TimelineItem {
  status: string
  note?: string | null
  at: string
}

export interface TrackResponse {
  complaint_id: string
  status: string
  priority: string
  created_at: string
  timeline: TimelineItem[]
  pdf_url?: string | null
  feedback_submitted: boolean
}

export function trackComplaint(complaintId: string): Promise<TrackResponse> {
  return api.get<TrackResponse>(`/api/complaints/${encodeURIComponent(complaintId)}/track`)
}

export interface Feedback {
  rating: number
  comments?: string | null
  submitted_at: string
}

/** Submit resolution feedback (FR-27) — allowed once, after the complaint is resolved. */
export function submitFeedback(complaintId: string, rating: number, comments?: string): Promise<Feedback> {
  return api.post<Feedback>(`/api/complaints/${encodeURIComponent(complaintId)}/feedback`, {
    rating,
    comments: comments?.trim() || null,
  })
}

/** Absolute URL for an official complaint PDF (server returns a gateway-relative, tokenised path). */
export function pdfUrl(path: string): string {
  return `${apiBaseUrl}${path}`
}
