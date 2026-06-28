/** Shared, app-wide domain types. */

/** Roles for people who log in (citizens have no login). Matches the backend. */
export type UserRole = 'ADMIN' | 'AUTHORITY_OFFICER' | 'FIELD_TEAM'

/** Dashboard "section" derived from a role (drives layout/nav). */
export type Section = 'authority' | 'admin'

export interface User {
  id: number
  name: string
  email: string
  phone?: string | null
  role: UserRole
  orgId?: number | null
  /** Organization short name (e.g. "LESCO"), for display. */
  organization?: string | null
}

/** Standard success envelope returned by enveloped backend endpoints. */
export interface ApiEnvelope<T> {
  success: true
  data: T
}

/** Standard error envelope (see libs/common responses.py on the backend). */
export interface ApiErrorEnvelope {
  success: false
  error: {
    code: string
    message: string
    details?: unknown
  }
  request_id?: string | null
}

/** Health payload returned by every service's /health endpoint. */
export interface HealthResponse {
  status: string
  service: string
  version: string
  environment: string
}

export const ROLE_LABELS: Record<UserRole, string> = {
  ADMIN: 'Administrator',
  AUTHORITY_OFFICER: 'Authority Officer',
  FIELD_TEAM: 'Field Team',
}

/** Which dashboard section a role belongs to. */
export function sectionForRole(role: UserRole): Section {
  return role === 'ADMIN' ? 'admin' : 'authority'
}

/** Default landing route after login. */
export function homeForRole(role: UserRole): string {
  if (role === 'ADMIN') return '/admin'
  if (role === 'FIELD_TEAM') return '/authority/field'
  return '/authority'
}
