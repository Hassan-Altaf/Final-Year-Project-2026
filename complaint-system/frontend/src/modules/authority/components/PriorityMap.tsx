import 'leaflet/dist/leaflet.css'

import L from 'leaflet'
import { useEffect, useRef } from 'react'

import type { ComplaintMapPoint } from '@/shared/api/authority'
import type { ClusterAlert } from '@/shared/api/geo'

interface Props {
  points: ComplaintMapPoint[]
  clusters: ClusterAlert[]
  onSelect: (complaintId: string) => void
}

const DEFAULT_CENTER: [number, number] = [31.5204, 74.3587] // Lahore

const PRIORITY_COLOR: Record<string, string> = {
  Critical: '#dc2626',
  High: '#d97706',
  Medium: '#2563eb',
  Low: '#6b7280',
}

function popupHtml(p: ComplaintMapPoint): string {
  const color = PRIORITY_COLOR[p.priority] ?? '#6b7280'
  const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] as string))
  return `
    <div style="min-width:170px">
      <div style="font-weight:600">${esc(p.complaint_id)}</div>
      <div style="color:#6b7280;font-size:12px;margin-bottom:4px">${esc(p.type_label || '')}</div>
      <div style="font-size:12px;margin-bottom:6px">
        <span style="display:inline-block;width:8px;height:8px;border-radius:9999px;background:${color};margin-right:4px"></span>
        ${esc(p.priority)} · ${esc(p.status)}${p.emergency ? ' · ⚠️' : ''}${p.cluster_flag ? ' · cluster' : ''}
      </div>
      <button data-cid="${esc(p.complaint_id)}" class="cs-pop-details"
        style="cursor:pointer;border:1px solid #2563eb;color:#2563eb;background:transparent;border-radius:6px;padding:3px 8px;font-size:12px">
        View details →
      </button>
    </div>`
}

/** Full Leaflet priority map: complaint markers color-coded by priority + cluster
 *  overlays. Reuses the Phase-6 plain-Leaflet approach (circleMarkers, no icon assets). */
export function PriorityMap({ points, clusters, onSelect }: Props) {
  const el = useRef<HTMLDivElement>(null)
  const mapRef = useRef<L.Map | null>(null)
  const markers = useRef<L.LayerGroup | null>(null)
  const circles = useRef<L.LayerGroup | null>(null)
  const onSelectRef = useRef(onSelect)
  onSelectRef.current = onSelect

  // Init once.
  useEffect(() => {
    if (!el.current || mapRef.current) return
    const map = L.map(el.current).setView(DEFAULT_CENTER, 12)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap contributors', maxZoom: 19,
    }).addTo(map)
    markers.current = L.layerGroup().addTo(map)
    circles.current = L.layerGroup().addTo(map)
    map.on('popupopen', (e) => {
      const btn = (e as L.PopupEvent).popup.getElement()?.querySelector<HTMLButtonElement>('.cs-pop-details')
      if (btn) btn.onclick = () => { const id = btn.getAttribute('data-cid'); if (id) onSelectRef.current(id) }
    })
    mapRef.current = map
    setTimeout(() => map.invalidateSize(), 120)
    return () => { map.remove(); mapRef.current = null }
  }, [])

  // Redraw markers + cluster circles whenever data changes.
  useEffect(() => {
    const map = mapRef.current
    if (!map || !markers.current || !circles.current) return
    markers.current.clearLayers()
    circles.current.clearLayers()
    const bounds: [number, number][] = []

    for (const p of points) {
      const color = PRIORITY_COLOR[p.priority] ?? '#6b7280'
      L.circleMarker([p.latitude, p.longitude], {
        radius: 8, color: p.emergency ? '#dc2626' : '#1f2937', weight: p.emergency ? 3 : 1,
        fillColor: color, fillOpacity: 0.85,
      })
        .bindPopup(popupHtml(p))
        .addTo(markers.current)
      bounds.push([p.latitude, p.longitude])
    }

    for (const c of clusters) {
      L.circle([c.center_lat, c.center_lng], {
        radius: c.radius_m, color: '#d97706', weight: 2, fillColor: '#d97706', fillOpacity: 0.12,
      })
        .bindTooltip(`Cluster: ${c.complaint_count} complaints`, { permanent: false })
        .addTo(circles.current)
      bounds.push([c.center_lat, c.center_lng])
    }

    if (bounds.length > 0) map.fitBounds(bounds, { padding: [40, 40], maxZoom: 15 })
  }, [points, clusters])

  return (
    <div
      ref={el}
      className="h-full w-full"
      role="application"
      aria-label="Map of complaints colour-coded by priority, with cluster overlays"
    />
  )
}
