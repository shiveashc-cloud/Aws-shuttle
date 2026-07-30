import { useEffect, useRef, useState } from 'react'
import type { ShuttleStatus } from '../types'
import { loadGoogleMaps } from '../loadGoogleMaps'

const DEFAULT_CAMPUS = { latitude: 12.9716, longitude: 77.5946 }
const DEFAULT_HOSTEL = { latitude: 12.9352, longitude: 77.6146 }

// A muted, low-contrast map style so pins and the dark UI stay readable.
const MAP_STYLE: google.maps.MapTypeStyle[] = [
  { elementType: 'geometry', stylers: [{ color: '#1d2438' }] },
  { elementType: 'labels.text.fill', stylers: [{ color: '#8791b4' }] },
  { elementType: 'labels.text.stroke', stylers: [{ color: '#0e1220' }] },
  { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#2a3152' }] },
  { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#111729' }] },
  { featureType: 'poi', stylers: [{ visibility: 'off' }] },
  { featureType: 'transit', stylers: [{ visibility: 'off' }] },
]

type LoadState = 'loading' | 'ready' | 'error'

export function DirectionCard({ status }: { status: ShuttleStatus }) {
  const mapContainerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<google.maps.Map | null>(null)
  const shuttleMarkerRef = useRef<google.maps.Marker | null>(null)
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [errorMessage, setErrorMessage] = useState('')

  const campus = status.referencePoints?.campus ?? DEFAULT_CAMPUS
  const hostel = status.referencePoints?.hostel ?? DEFAULT_HOSTEL

  // Load the map + static markers once.
  useEffect(() => {
    let cancelled = false

    loadGoogleMaps()
      .then((maps) => {
        if (cancelled || !mapContainerRef.current) return

        const map = new maps.Map(mapContainerRef.current, {
          center: {
            lat: (campus.latitude + hostel.latitude) / 2,
            lng: (campus.longitude + hostel.longitude) / 2,
          },
          zoom: 13,
          disableDefaultUI: true,
          zoomControl: true,
          styles: MAP_STYLE,
        })
        mapRef.current = map

        new maps.Marker({
          map,
          position: { lat: campus.latitude, lng: campus.longitude },
          title: 'Campus',
          label: { text: 'C', color: '#0e1220', fontWeight: '700' },
          icon: {
            path: maps.SymbolPath.CIRCLE,
            scale: 9,
            fillColor: '#46e8b0',
            fillOpacity: 1,
            strokeWeight: 0,
          },
        })

        new maps.Marker({
          map,
          position: { lat: hostel.latitude, lng: hostel.longitude },
          title: 'Hostel',
          label: { text: 'H', color: '#0e1220', fontWeight: '700' },
          icon: {
            path: maps.SymbolPath.CIRCLE,
            scale: 9,
            fillColor: '#f5a83c',
            fillOpacity: 1,
            strokeWeight: 0,
          },
        })

        setLoadState('ready')
      })
      .catch((err: Error) => {
        if (cancelled) return
        setErrorMessage(err.message)
        setLoadState('error')
      })

    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Update (or create) the shuttle marker whenever we get a new position.
  useEffect(() => {
    if (loadState !== 'ready' || !mapRef.current) return
    if (status.latitude === null || status.longitude === null) return

    const position = { lat: status.latitude, lng: status.longitude }
    const fillColor = status.availability === 'Available' ? '#46e8b0' : '#f5636b'

    if (!shuttleMarkerRef.current) {
      shuttleMarkerRef.current = new google.maps.Marker({
        map: mapRef.current,
        position,
        title: 'Shuttle A',
        icon: {
          path: google.maps.SymbolPath.CIRCLE,
          scale: 8,
          fillColor,
          fillOpacity: 1,
          strokeColor: '#0e1220',
          strokeWeight: 2,
        },
        zIndex: 10,
      })
    } else {
      shuttleMarkerRef.current.setPosition(position)
      shuttleMarkerRef.current.setIcon({
        path: google.maps.SymbolPath.CIRCLE,
        scale: 8,
        fillColor,
        fillOpacity: 1,
        strokeColor: '#0e1220',
        strokeWeight: 2,
      })
    }
  }, [loadState, status.latitude, status.longitude, status.availability])

  return (
    <section className="card" aria-label="Shuttle location and direction">
      <p className="direction-card-label">Live location</p>

      <div className="map-container">
        {loadState === 'error' && (
          <div className="map-fallback">
            <p className="state-body">Map unavailable: {errorMessage}</p>
          </div>
        )}
        {status.latitude === null && loadState === 'ready' && (
          <div className="map-fallback-overlay">
            <p className="state-body">No location received yet</p>
          </div>
        )}
        <div
          ref={mapContainerRef}
          className="map-canvas"
          role="img"
          aria-label={`Map showing Shuttle A ${status.direction.toLowerCase()}`}
        />
      </div>

      <p className="direction-caption">{status.direction}</p>
    </section>
  )
}
