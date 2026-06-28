import { api, apiClient } from './client'

// --- Types (mirror complaint-service schemas) -------------------------------- #
export interface ComplaintSummary {
  complaint_id: string
  org_id: number
  type: string
  type_label?: string | null
  status: string
  priority: string
  emergency: boolean
  cluster_flag: boolean
  assigned_team_name?: string | null
  created_at: string
  response_due_at?: string | null
  resolution_due_at?: string | null
}

export interface PaginatedComplaints {
  items: ComplaintSummary[]
  total: number
  page: number
  page_size: number
}

export interface FieldAnswer {
  name: string
  label: string
  value: string
}

export interface StatusHistoryItem {
  from_status?: string | null
  to_status: string
  note?: string | null
  changed_by?: string | null
  created_at: string
}

export interface ComplaintDetail {
  complaint_id: string
  org_id: number
  type: string
  type_label?: string | null
  description: string
  status: string
  priority: string
  emergency: boolean
  location_address?: string | null
  latitude?: number | null
  longitude?: number | null
  location_method?: string | null
  language: string
  photo_path?: string | null
  cluster_flag: boolean
  photo_verified?: boolean | null
  assigned_team_id?: number | null
  assigned_team_name?: string | null
  fields: FieldAnswer[]
  citizen: { name: string; phone: string; email?: string | null }
  created_at: string
  updated_at: string
  response_due_at?: string | null
  resolution_due_at?: string | null
  status_history: StatusHistoryItem[]
}

export interface ComplaintStats {
  total: number
  total_open: number
  by_status: Record<string, number>
  by_priority: Record<string, number>
  escalated: number
  sla_breached: number
  sla_at_risk: number
  trend: { date: string; count: number }[]
}

export interface ComplaintMapPoint {
  complaint_id: string
  latitude: number
  longitude: number
  priority: string
  status: string
  type_label?: string | null
  cluster_flag: boolean
  emergency: boolean
}

export interface FieldTeam {
  id: number
  name: string
  email?: string | null
}

export interface ComplaintFilters {
  status?: string
  priority?: string
  type?: string
  q?: string
  escalated?: boolean
  cluster_flag?: boolean
  team_id?: number
  sort_by?: string
  order?: 'asc' | 'desc'
  page?: number
  page_size?: number
}

// --- API ---------------------------------------------------------------------- #
export function listComplaints(filters: ComplaintFilters): Promise<PaginatedComplaints> {
  const params: Record<string, unknown> = {}
  for (const [k, v] of Object.entries(filters)) {
    if (v !== undefined && v !== '' && v !== null) params[k] = v
  }
  return api.get<PaginatedComplaints>('/api/complaints/list', { params })
}

export function getComplaint(id: string): Promise<ComplaintDetail> {
  return api.get<ComplaintDetail>(`/api/complaints/${encodeURIComponent(id)}`)
}

export function complaintStats(): Promise<ComplaintStats> {
  return api.get<ComplaintStats>('/api/complaints/stats')
}

export function complaintMap(): Promise<ComplaintMapPoint[]> {
  return api.get<ComplaintMapPoint[]>('/api/complaints/map')
}

export function listFieldTeams(): Promise<FieldTeam[]> {
  return api.get<FieldTeam[]>('/api/complaints/field-teams')
}

export function assignTeam(id: string, teamId: number): Promise<ComplaintDetail> {
  return api.post<ComplaintDetail>(`/api/complaints/${encodeURIComponent(id)}/assign`, { team_id: teamId })
}

export function updateStatus(id: string, toStatus: string, note?: string): Promise<ComplaintDetail> {
  return api.patch<ComplaintDetail>(`/api/complaints/${encodeURIComponent(id)}/status`, {
    to_status: toStatus,
    note: note || null,
  })
}

export function bulkUpdateStatus(ids: string[], toStatus: string, note?: string): Promise<{ updated: number; failed: string[] }> {
  return api.post('/api/complaints/bulk-status', { complaint_ids: ids, to_status: toStatus, note: note || null })
}

export function exportComplaintsCsv(filters: ComplaintFilters = {}): Promise<Blob> {
  const params: Record<string, unknown> = {}
  for (const [k, v] of Object.entries(filters)) {
    if (v !== undefined && v !== '' && v !== null) params[k] = v
  }
  return apiClient
    .get('/api/complaints/export', { params, responseType: 'blob' })
    .then((r) => r.data as Blob)
}

/** Fetch the RBAC-gated photo evidence as a Blob (an <img> can't send the auth header). */
export function fetchComplaintPhoto(id: string): Promise<Blob> {
  return apiClient
    .get(`/api/complaints/${encodeURIComponent(id)}/photo`, { responseType: 'blob' })
    .then((r) => r.data as Blob)
}

/** Allowed next statuses per current status (mirrors complaint-service lifecycle). */
export const NEXT_STATUSES: Record<string, string[]> = {
  Submitted: ['Assigned', 'In Progress', 'Escalated', 'Closed'],
  Assigned: ['In Progress', 'Escalated', 'Closed'],
  'In Progress': ['Resolved', 'Escalated', 'Closed'],
  Resolved: ['Closed', 'In Progress'],
  Escalated: ['Assigned', 'In Progress', 'Resolved', 'Closed'],
  Closed: [],
}
