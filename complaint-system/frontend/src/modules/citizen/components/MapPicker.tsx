import 'leaflet/dist/leaflet.css'

import L from 'leaflet'
import { Crosshair, Keyboard, MapPin } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'

import { Button, Input, Spinner } from '@/design-system/primitives'
import { cn } from '@/shared/utils/cn'
import { forwardGeocode, reverseGeocode } from '@/shared/api/geo'
import type { LocationPayload } from '@/shared/api/conversation'

interface Props {
  onConfirm?: (payload: LocationPayload) => void
  submitting?: boolean
  /** Read-only mode shows a single marker at `value` with no interaction (detail mini-map). */
  readOnly?: boolean
  value?: { lat: number; lng: number; address?: string | null }
}

const DEFAULT_CENTER: [number, number] = [31.5204, 74.3587] // Lahore

function hasArabicScript(value: string): boolean {
  return /[\u0600-\u06FF]/.test(value)
}

/** Prefer the full formatted address; fall back to the short label or coords in UI. */
function pickAddress(r: { address: string | null; display_name: string | null }): string | null {
  const full = r.display_name?.trim()
  const short = r.address?.trim()
  if (!full && !short) return null

  const candidates = [full, short].filter(Boolean) as string[]
  const latin = candidates.find((c) => !hasArabicScript(c))
  if (latin) return latin

  return candidates.sort((a, b) => b.length - a.length)[0] ?? null
}

/** Reusable Leaflet + OpenStreetMap location picker (GPS, pin, or typed address). */
export function MapPicker({ onConfirm, submitting, readOnly = false, value }: Props) {
  const mapEl = useRef<HTMLDivElement>(null)
  const mapRef = useRef<L.Map | null>(null)
  const markerRef = useRef<L.CircleMarker | null>(null)
  const geocodeSeq = useRef(0)

  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(
    value ? { lat: value.lat, lng: value.lng } : null,
  )
  const [method, setMethod] = useState<'gps' | 'pin' | 'manual'>('pin')
  const [address, setAddress] = useState<string | null>(value?.address ?? null)
  const [resolving, setResolving] = useState(false)
  const [denied, setDenied] = useState(false)
  const [manualAddress, setManualAddress] = useState(value?.address ?? '')
  const [tab, setTab] = useState<'map' | 'type'>('map')
  const [geocodeError, setGeocodeError] = useState<string | null>(null)

  const drawMarker = useCallback((lat: number, lng: number) => {
    const map = mapRef.current
    if (!map) return
    if (markerRef.current) markerRef.current.setLatLng([lat, lng])
    else
      markerRef.current = L.circleMarker([lat, lng], {
        radius: 9, color: '#2563eb', fillColor: '#2563eb', fillOpacity: 0.7, weight: 2,
      }).addTo(map)
    map.setView([lat, lng], Math.max(map.getZoom(), 15))
  }, [])

  const placeFromMap = async (lat: number, lng: number, how: 'gps' | 'pin') => {
    setCoords({ lat, lng })
    setMethod(how)
    setDenied(false)
    setGeocodeError(null)
    drawMarker(lat, lng)
    setResolving(true)
    setAddress(null)
    try {
      const r = await reverseGeocode(lat, lng)
      setAddress(pickAddress(r))
    } catch {
      setAddress(null)
    } finally {
      setResolving(false)
    }
  }

  useEffect(() => {
    if (!mapEl.current || mapRef.current) return
    const center: [number, number] = value ? [value.lat, value.lng] : DEFAULT_CENTER
    const map = L.map(mapEl.current, { zoomControl: false, scrollWheelZoom: false }).setView(center, value ? 15 : 12)
    L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
      attribution: '© OpenStreetMap contributors © CARTO', maxZoom: 20,
    }).addTo(map)
    if (!readOnly) L.control.zoom({ position: 'topright' }).addTo(map)
    mapRef.current = map
    if (value) drawMarker(value.lat, value.lng)
    if (!readOnly) {
      map.on('click', (e: L.LeafletMouseEvent) => {
        map.scrollWheelZoom.enable()
        void placeFromMap(e.latlng.lat, e.latlng.lng, 'pin')
      })
      map.on('mouseout', () => map.scrollWheelZoom.disable())
    }
    setTimeout(() => map.invalidateSize(), 120)
    return () => {
      map.remove()
      mapRef.current = null
      markerRef.current = null
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    const id = window.setTimeout(() => mapRef.current?.invalidateSize(), 80)
    return () => window.clearTimeout(id)
  }, [tab])

  // Debounced forward geocode while typing — pin moves on the map in real time.
  useEffect(() => {
    if (tab !== 'type') return
    const query = manualAddress.trim()
    if (query.length < 5) {
      setGeocodeError(query.length >= 3 ? 'Keep typing — add area and city for a better match.' : null)
      return
    }

    const seq = ++geocodeSeq.current
    setResolving(true)
    setGeocodeError(null)

    const timer = window.setTimeout(async () => {
      try {
        const r = await forwardGeocode(query)
        if (seq !== geocodeSeq.current) return
        if (r.source === 'unavailable' || !r.lat || !r.lng) {
          setGeocodeError('Address not found on map — try adding area and city (e.g. Model Town, Lahore).')
          return
        }
        setCoords({ lat: r.lat, lng: r.lng })
        setMethod('manual')
        setAddress(pickAddress(r) ?? query)
        drawMarker(r.lat, r.lng)
      } catch {
        if (seq !== geocodeSeq.current) return
        setGeocodeError('Could not locate address — check spelling or use the map.')
      } finally {
        if (seq === geocodeSeq.current) setResolving(false)
      }
    }, 600)

    return () => window.clearTimeout(timer)
  }, [manualAddress, tab, drawMarker])

  const useMyLocation = () => {
    if (!navigator.geolocation) {
      setDenied(true)
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => void placeFromMap(pos.coords.latitude, pos.coords.longitude, 'gps'),
      () => setDenied(true),
    )
  }

  const canConfirm =
    tab === 'map'
      ? Boolean(coords && !resolving)
      : Boolean(coords && manualAddress.trim().length >= 3 && !resolving && !geocodeError)

  const handleConfirm = () => {
    if (!coords) return
    if (tab === 'type') {
      onConfirm?.({
        lat: coords.lat,
        lng: coords.lng,
        method: 'manual',
        address: manualAddress.trim() || address,
      })
      return
    }
    onConfirm?.({ lat: coords.lat, lng: coords.lng, method, address })
  }

  if (readOnly) {
    return (
      <div className="space-y-2">
        <div ref={mapEl} className="h-48 w-full overflow-hidden rounded-xl ring-1 ring-border" />
        {(address || coords) && (
          <div className="flex items-center gap-1 text-sm text-muted-foreground">
            <MapPin className="h-4 w-4 text-primary" />
            {address || (coords && `${coords.lat.toFixed(5)}, ${coords.lng.toFixed(5)}`)}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-3 rounded-xl border border-border p-3">
      <p className="text-xs text-muted-foreground">
        Pin the exact spot, use GPS, or type your address — the map updates as you type.
      </p>

      {/* Map always visible */}
      <div ref={mapEl} className="h-56 w-full overflow-hidden rounded-xl ring-1 ring-border" />

      {/* Toggle: map/GPS vs type address (controls below map) */}
      <div className="grid grid-cols-2 gap-1 rounded-xl bg-muted p-1">
        <button
          type="button"
          onClick={() => setTab('map')}
          className={cn(
            'flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-semibold transition-colors',
            tab === 'map' ? 'bg-primary text-primary-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground',
          )}
        >
          <Crosshair className="h-4 w-4" /> Use map / GPS
        </button>
        <button
          type="button"
          onClick={() => {
            setTab('type')
            if (address && !manualAddress) setManualAddress(address)
          }}
          className={cn(
            'flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-semibold transition-colors',
            tab === 'type' ? 'bg-primary text-primary-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground',
          )}
        >
          <Keyboard className="h-4 w-4" /> Type address
        </button>
      </div>

      {tab === 'map' && (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Button size="sm" variant="outline" onClick={useMyLocation} leftIcon={<Crosshair className="h-4 w-4" />}>
              Use my location
            </Button>
            <span className="text-xs text-muted-foreground">or tap the map to drop a pin</span>
          </div>
          {denied && !coords && (
            <p className="text-xs text-muted-foreground">
              Location unavailable — drop a pin on the map, or switch to “Type address”.
            </p>
          )}
        </div>
      )}

      {tab === 'type' && (
        <div className="space-y-2">
          <label htmlFor="manual-address" className="text-xs font-medium text-muted-foreground">
            Enter your full address
          </label>
          <Input
            id="manual-address"
            autoFocus
            placeholder="e.g. House 12, Model Town, Lahore"
            value={manualAddress}
            onChange={(e) => setManualAddress(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && canConfirm && !submitting) {
                e.preventDefault()
                handleConfirm()
              }
            }}
          />
          {resolving && (
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Spinner size="sm" /> Locating on map…
            </div>
          )}
          {geocodeError && !resolving && (
            <p className="text-xs text-amber-600 dark:text-amber-400">{geocodeError}</p>
          )}
        </div>
      )}

      {coords && (
        <div className="rounded-lg bg-muted/50 p-3 text-sm">
          <div className="flex items-center gap-1 font-medium">
            <MapPin className="h-4 w-4 text-primary" /> Selected location
          </div>
          {resolving && tab === 'map' ? (
            <div className="mt-1 flex items-center gap-2 text-muted-foreground">
              <Spinner size="sm" /> resolving address…
            </div>
          ) : (
            <div className="mt-1 text-muted-foreground">
              {tab === 'type' ? manualAddress.trim() || address : address || `${coords.lat.toFixed(5)}, ${coords.lng.toFixed(5)}`}
            </div>
          )}
        </div>
      )}

      <Button fullWidth disabled={!canConfirm} loading={submitting} onClick={handleConfirm}>
        {tab === 'type' ? 'Confirm address' : 'Confirm location'}
      </Button>
    </div>
  )
}
