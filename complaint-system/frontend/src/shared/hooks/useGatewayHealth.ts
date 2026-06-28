import { useQuery } from '@tanstack/react-query'

import { getGatewayHealth, getGatewayReadiness } from '@/shared/api/health'

/** Live gateway liveness, polled every 15s. */
export function useGatewayHealth() {
  return useQuery({
    queryKey: ['gateway', 'health'],
    queryFn: getGatewayHealth,
    refetchInterval: 15_000,
  })
}

/** Live gateway readiness (downstream service status), polled every 15s. */
export function useGatewayReadiness() {
  return useQuery({
    queryKey: ['gateway', 'readiness'],
    queryFn: getGatewayReadiness,
    refetchInterval: 15_000,
    // Readiness returns HTTP 503 when degraded — that's expected data, not a
    // hard failure, but axios rejects non-2xx, so don't spam retries.
    retry: false,
  })
}
