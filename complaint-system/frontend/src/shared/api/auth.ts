import { useAuthStore } from '@/shared/store/authStore'
import type { User, UserRole } from '@/shared/types'

import { api } from './client'

interface RawOrganization {
  id: number
  name: string
  short_name: string
}

interface RawUser {
  id: number
  name: string
  email: string
  phone?: string | null
  role: UserRole
  org_id?: number | null
  organization?: RawOrganization | null
}

interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: RawUser
}

export interface MfaChallenge {
  mfa_required: true
  mfa_token: string
  message: string
}

export type LoginResult = { kind: 'session'; user: User } | { kind: 'mfa'; challenge: MfaChallenge }

function normalizeUser(raw: RawUser): User {
  return {
    id: raw.id,
    name: raw.name,
    email: raw.email,
    phone: raw.phone ?? null,
    role: raw.role,
    orgId: raw.org_id ?? null,
    organization: raw.organization?.short_name ?? null,
  }
}

function isMfaChallenge(data: unknown): data is MfaChallenge {
  return typeof data === 'object' && data !== null && 'mfa_required' in data && (data as MfaChallenge).mfa_required === true
}

function storeSession(data: LoginResponse): User {
  const user = normalizeUser(data.user)
  useAuthStore.getState().setSession({
    user,
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
  })
  return user
}

/** Authenticate; returns MFA challenge when 2FA is enabled for the account. */
export async function login(email: string, password: string): Promise<LoginResult> {
  const data = await api.post<LoginResponse | MfaChallenge>('/api/auth/login', { email, password })
  if (isMfaChallenge(data)) return { kind: 'mfa', challenge: data }
  const user = storeSession(data)
  return { kind: 'session', user }
}

/** Complete sign-in after MFA challenge. */
export async function verifyMfa(mfaToken: string, code: string): Promise<User> {
  const data = await api.post<LoginResponse>('/api/auth/mfa/verify', { mfa_token: mfaToken, code })
  return storeSession(data)
}

export async function forgotPassword(email: string): Promise<string> {
  const data = await api.post<{ message: string }>('/api/auth/password/forgot', { email })
  return data.message
}

export async function resetPassword(token: string, newPassword: string): Promise<string> {
  const data = await api.post<{ message: string }>('/api/auth/password/reset', {
    token,
    new_password: newPassword,
  })
  return data.message
}

/** Refresh the current user's profile from the token. */
export async function fetchMe(): Promise<User> {
  const raw = await api.get<RawUser>('/api/auth/me')
  const user = normalizeUser(raw)
  useAuthStore.getState().setUser(user)
  return user
}

/** Revoke the refresh token (best effort) and clear local session. */
export async function logout(): Promise<void> {
  const { refreshToken } = useAuthStore.getState()
  try {
    if (refreshToken) await api.post('/api/auth/logout', { refresh_token: refreshToken })
  } catch {
    // best effort — clear locally regardless
  } finally {
    useAuthStore.getState().clear()
  }
}
