import axios, { AxiosError, type AxiosRequestConfig, type InternalAxiosRequestConfig } from 'axios'

import { useAuthStore } from '@/shared/store/authStore'
import type { ApiErrorEnvelope } from '@/shared/types'
import { uid } from '@/shared/utils/id'

import { ApiError } from './types'

/** Gateway base URL (overridable via VITE_API_BASE_URL). */
export const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

const baseConfig = { baseURL: apiBaseUrl, timeout: 15_000, headers: { 'Content-Type': 'application/json' } }

export const apiClient = axios.create(baseConfig)
// Interceptor-free client used to refresh tokens (avoids 401 recursion).
const rawClient = axios.create(baseConfig)

const AUTH_PATHS = [
  '/api/auth/login',
  '/api/auth/refresh',
  '/api/auth/logout',
  '/api/auth/mfa/verify',
  '/api/auth/password/forgot',
  '/api/auth/password/reset',
]
const isAuthPath = (url?: string) => !!url && AUTH_PATHS.some((p) => url.includes(p))

// --- Request: attach JWT access token + a per-request correlation id. -------
apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken
  if (token) config.headers.set('Authorization', `Bearer ${token}`)
  config.headers.set('X-Request-ID', uid('web'))
  return config
})

// --- Token refresh (single-flight) ------------------------------------------
let refreshPromise: Promise<string> | null = null

function doRefresh(): Promise<string> {
  const { refreshToken } = useAuthStore.getState()
  if (!refreshToken) return Promise.reject(new Error('No refresh token'))
  return rawClient
    .post('/api/auth/refresh', { refresh_token: refreshToken })
    .then((resp) => {
      const data = resp.data as { access_token: string; refresh_token: string }
      useAuthStore
        .getState()
        .setSession({ accessToken: data.access_token, refreshToken: data.refresh_token })
      return data.access_token
    })
}

// --- Response: normalize errors; auto-refresh once on 401. ------------------
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiErrorEnvelope>) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined

    if (error.response?.status === 401 && original && !original._retry && !isAuthPath(original.url)) {
      original._retry = true
      try {
        refreshPromise = refreshPromise ?? doRefresh().finally(() => (refreshPromise = null))
        const newToken = await refreshPromise
        original.headers.set('Authorization', `Bearer ${newToken}`)
        return await apiClient(original)
      } catch {
        useAuthStore.getState().clear()
        if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
          window.location.assign('/login')
        }
        return Promise.reject(normalizeError(error))
      }
    }
    return Promise.reject(normalizeError(error))
  },
)

function normalizeError(error: AxiosError<ApiErrorEnvelope>): ApiError {
  if (error.response) {
    const body = error.response.data
    if (body && typeof body === 'object' && 'error' in body && body.error) {
      return new ApiError({
        status: error.response.status,
        code: body.error.code,
        message: body.error.message,
        details: body.error.details,
        requestId: body.request_id,
      })
    }
    return new ApiError({
      status: error.response.status,
      code: 'http_error',
      message: error.message || `Request failed with status ${error.response.status}`,
    })
  }
  return new ApiError({
    status: 0,
    code: error.code === 'ECONNABORTED' ? 'timeout' : 'network_error',
    message: `Could not reach the server. Make sure the API gateway is running on ${apiBaseUrl}.`,
  })
}

/** Thin typed helpers returning the response body directly. */
export const api = {
  get: <T>(url: string, config?: AxiosRequestConfig) =>
    apiClient.get<T>(url, config).then((r) => r.data),
  post: <T>(url: string, body?: unknown, config?: AxiosRequestConfig) =>
    apiClient.post<T>(url, body, config).then((r) => r.data),
  put: <T>(url: string, body?: unknown, config?: AxiosRequestConfig) =>
    apiClient.put<T>(url, body, config).then((r) => r.data),
  patch: <T>(url: string, body?: unknown, config?: AxiosRequestConfig) =>
    apiClient.patch<T>(url, body, config).then((r) => r.data),
  delete: <T>(url: string, config?: AxiosRequestConfig) =>
    apiClient.delete<T>(url, config).then((r) => r.data),
}

/** Unwrap an `{ success, data }` envelope to its `data`. */
export function unwrap<T>(envelope: { success: boolean; data: T }): T {
  return envelope.data
}
