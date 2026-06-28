import { api, apiClient } from './client'

export interface SatisfactionGroup {
  label: string
  average: number
  count: number
}

export interface SatisfactionStats {
  average: number
  count: number
  distribution: Record<string, number>
  by_team: SatisfactionGroup[]
  by_org: SatisfactionGroup[]
}

export interface ResolutionByPriority {
  priority: string
  avg_hours: number
  count: number
}

export interface ResolutionStats {
  avg_hours: number
  median_hours: number
  count: number
  by_priority: ResolutionByPriority[]
}

export interface SlaStats {
  resolved: number
  met: number
  breached: number
  met_rate: number
}

export interface AnalyticsTrendPoint {
  date: string
  volume: number
  avg_rating: number | null
}

export interface Analytics {
  satisfaction: SatisfactionStats
  resolution: ResolutionStats
  sla: SlaStats
  trend: AnalyticsTrendPoint[]
}

export interface AnalyticsFilters {
  date_from?: string
  date_to?: string
  priority?: string
  type?: string
  team?: string
}

export function getAnalytics(filters: AnalyticsFilters = {}): Promise<Analytics> {
  return api.get<Analytics>('/api/complaints/analytics', { params: filters })
}

export function exportAnalyticsCsv(filters: AnalyticsFilters = {}): Promise<Blob> {
  return apiClient
    .get('/api/complaints/export', { params: filters, responseType: 'blob' })
    .then((r) => r.data as Blob)
}
