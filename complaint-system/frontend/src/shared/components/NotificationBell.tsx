import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Bell } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Badge, Button } from '@/design-system/primitives'
import { listNotificationFeed, type NotificationItem } from '@/shared/api/notifications'
import { t } from '@/shared/i18n/translations'
import { useLangStore } from '@/shared/store/langStore'
import { useAuthStore } from '@/shared/store/authStore'
import { cn } from '@/shared/utils/cn'

const BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export function NotificationBell() {
  const lang = useLangStore((s) => s.lang)
  const token = useAuthStore((s) => s.accessToken)
  const qc = useQueryClient()
  const [open, setOpen] = useState(false)

  const feed = useQuery({
    queryKey: ['notifications', 'feed'],
    queryFn: () => listNotificationFeed(30),
    refetchInterval: 20_000,
  })

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()
    ;(async () => {
      try {
        const res = await fetch(`${BASE}/api/notifications/stream`, {
          headers: { Authorization: `Bearer ${token}`, Accept: 'text/event-stream' },
          signal: controller.signal,
        })
        const reader = res.body?.getReader()
        if (!reader) return
        const decoder = new TextDecoder()
        let buf = ''
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buf += decoder.decode(value, { stream: true })
          const lines = buf.split('\n')
          buf = lines.pop() ?? ''
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              qc.invalidateQueries({ queryKey: ['notifications', 'feed'] })
              qc.invalidateQueries({ queryKey: ['authority'] })
            }
          }
        }
      } catch {
        // SSE reconnects via refetchInterval on feed
      }
    })()
    return () => controller.abort()
  }, [token, qc])

  const items = feed.data ?? []
  const unread = items.length

  return (
    <div className="relative">
      <Button variant="ghost" size="icon" aria-label={t('notif.title', lang)} onClick={() => setOpen((o) => !o)}>
        <Bell className="h-5 w-5" />
        {unread > 0 && (
          <Badge variant="danger" size="sm" className="absolute -right-1 -top-1 min-w-[1.1rem] px-1 text-[10px]">
            {Math.min(unread, 9)}
          </Badge>
        )}
      </Button>
      {open && (
        <div className="absolute right-0 top-full z-50 mt-2 w-80 rounded-xl border border-border bg-card p-3 shadow-elevated">
          <div className="mb-2 text-sm font-semibold">{t('notif.title', lang)}</div>
          {items.length === 0 ? (
            <p className="text-xs text-muted-foreground">{t('notif.empty', lang)}</p>
          ) : (
            <ul className="max-h-64 space-y-2 overflow-y-auto">
              {items.slice(0, 12).map((n) => (
                <FeedRow key={n.id} item={n} />
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}

function FeedRow({ item }: { item: NotificationItem }) {
  const label = item.complaint_id ? `${item.complaint_id} � ${item.channel}` : item.channel
  return (
    <li className={cn('rounded-lg border border-border px-2.5 py-2 text-xs')}>
      <div className="font-medium">{item.event_type.replace('.', ' ')}</div>
      <div className="text-muted-foreground">{label}</div>
    </li>
  )
}
