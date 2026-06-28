import type { HealthResponse } from '@/shared/types'

import { api } from './client'

/** Gateway liveness — proves the typed client reaches the backend. */
export function getGatewayHealth(): Promise<HealthResponse> {
  return api.get<HealthResponse>('/health')
}

export interface ReadinessResponse {
  status: 'ready' | 'degraded'
  service: string
  version: string
  checks: Record<string, boolean>
}

/** Gateway readiness — aggregates every downstream service's health.
 *  A degraded gateway replies 503 with a useful body, so we treat it as data. */
export function getGatewayReadiness(): Promise<ReadinessResponse> {
  return api.get<ReadinessResponse>('/health/ready', {
    validateStatus: (status) => status === 200 || status === 503,
  })
}
