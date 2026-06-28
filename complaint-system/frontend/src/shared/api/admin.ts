import type { UserRole } from '@/shared/types'

import { api } from './client'

// --- Cross-org overview (complaint-service) ---------------------------------- #
export interface OrgOverview {
  org_id: number
  name: string
  short_name: string
  domain?: string | null
  total: number
  total_open: number
  escalated: number
  sla_breached: number
  kb_documents: number
  by_status: Record<string, number>
  by_priority: Record<string, number>
}

export interface AdminOverview {
  organizations: OrgOverview[]
  total_complaints: number
  total_open: number
  total_escalated: number
  total_sla_breached: number
  total_kb_documents: number
  organization_count: number
}

export function adminOverview(): Promise<AdminOverview> {
  return api.get<AdminOverview>('/api/complaints/admin/overview')
}

// --- Organizations (auth-service) -------------------------------------------- #
export interface Organization {
  id: number
  name: string
  short_name: string
  domain: string
  helpline?: string | null
  logo_path?: string | null
}

export interface OrganizationInput {
  name: string
  short_name?: string
  domain: string
  helpline?: string | null
}

export function listOrganizations(): Promise<Organization[]> {
  return api.get<Organization[]>('/api/auth/organizations')
}

export function createOrganization(body: OrganizationInput): Promise<Organization> {
  return api.post<Organization>('/api/auth/organizations', body)
}

export function updateOrganization(id: number, body: Partial<OrganizationInput>): Promise<Organization> {
  return api.patch<Organization>(`/api/auth/organizations/${id}`, body)
}

// --- Accounts & teams (auth-service) ----------------------------------------- #
export interface AdminUser {
  id: number
  name: string
  email: string
  phone?: string | null
  role: UserRole
  org_id?: number | null
  is_active: boolean
  created_at: string
  organization?: { id: number; name: string; short_name: string } | null
}

export interface UserFilters {
  org_id?: number
  role?: UserRole
  is_active?: boolean
}

export interface CreateUserInput {
  name: string
  email: string
  password: string
  role: UserRole
  org_id?: number | null
  phone?: string | null
}

export interface UpdateUserInput {
  name?: string
  phone?: string | null
  role?: UserRole
  org_id?: number | null
  is_active?: boolean
}

export function listUsers(filters: UserFilters = {}): Promise<AdminUser[]> {
  const params: Record<string, unknown> = {}
  if (filters.org_id !== undefined) params.org_id = filters.org_id
  if (filters.role) params.role = filters.role
  if (filters.is_active !== undefined) params.is_active = filters.is_active
  return api.get<AdminUser[]>('/api/auth/users', { params })
}

export function createUser(body: CreateUserInput): Promise<AdminUser> {
  return api.post<AdminUser>('/api/auth/users', body)
}

export function updateUser(id: number, body: UpdateUserInput): Promise<AdminUser> {
  return api.patch<AdminUser>(`/api/auth/users/${id}`, body)
}

export function setUserActive(id: number, active: boolean): Promise<AdminUser> {
  return api.post<AdminUser>(`/api/auth/users/${id}/${active ? 'activate' : 'deactivate'}`)
}

// --- Logs (auth admin-actions + rag KB audit) -------------------------------- #
export interface AdminLog {
  id: number
  actor_id?: number | null
  actor_role?: string | null
  action: string
  target_type?: string | null
  target_id?: string | null
  org_id?: number | null
  detail?: string | null
  created_at: string
}

export interface KbAuditEntry {
  id: number
  org_id: number
  action: string
  document_id?: number | null
  actor_id?: number | null
  actor_role?: string | null
  detail?: string | null
  created_at: string
}

export function adminLogs(filters: { action?: string; org_id?: number } = {}): Promise<AdminLog[]> {
  const params: Record<string, unknown> = {}
  if (filters.action) params.action = filters.action
  if (filters.org_id !== undefined) params.org_id = filters.org_id
  return api.get<AdminLog[]>('/api/auth/admin-logs', { params })
}

export function kbAudit(): Promise<KbAuditEntry[]> {
  return api.get<KbAuditEntry[]>('/api/rag/audit')
}
