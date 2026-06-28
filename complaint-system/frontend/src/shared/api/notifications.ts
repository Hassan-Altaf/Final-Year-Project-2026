import { api, apiClient } from './client'

export interface NotificationItem {
  id: number
  event_id: string
  complaint_id?: string | null
  org_id: number
  recipient: string
  channel: string
  event_type: string
  language: string
  content: string
  status: string
  attempts: number
  error?: string | null
  created_at: string
}

export function notificationHistory(complaintId: string): Promise<NotificationItem[]> {
  return api.get<NotificationItem[]>('/api/notifications/history', {
    params: { complaint_id: complaintId },
  })
}

export function listNotificationFeed(limit = 30): Promise<NotificationItem[]> {
  return api.get<NotificationItem[]>('/api/notifications/feed', { params: { limit } })
}
