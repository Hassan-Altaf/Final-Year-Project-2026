import { api } from './client'

export interface ReverseGeocodeResponse {
  lat: number
  lng: number
  address: string | null
  display_name: string | null
  source: string
}

export function reverseGeocode(lat: number, lng: number): Promise<ReverseGeocodeResponse> {
  return api.post<ReverseGeocodeResponse>('/api/geo/reverse-geocode', { lat, lng })
}

export interface ForwardGeocodeResponse {
  lat: number
  lng: number
  address: string | null
  display_name: string | null
  source: string
}

export function forwardGeocode(query: string): Promise<ForwardGeocodeResponse> {
  return api.post<ForwardGeocodeResponse>('/api/geo/forward-geocode', { query })
}

export interface ClusterAlert {
  cluster_id: number
  org_id: number
  center_lat: number
  center_lng: number
  radius_m: number
  complaint_count: number
  complaint_ids: string[]
  detected_at: string
  resolved: boolean
  updated_at: string
}

/** Active cluster alerts (officer auto-scoped to their org, FR-22). */
export function listClusters(): Promise<ClusterAlert[]> {
  return api.get<ClusterAlert[]>('/api/geo/clusters')
}

export function resolveCluster(clusterId: number): Promise<ClusterAlert> {
  return api.patch<ClusterAlert>(`/api/geo/clusters/${clusterId}/resolve`)
}
