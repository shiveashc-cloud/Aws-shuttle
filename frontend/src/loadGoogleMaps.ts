/// <reference types="google.maps" />

let loadPromise: Promise<typeof google.maps> | null = null

/**
 * Loads the Google Maps JavaScript API script exactly once and resolves
 * with the `google.maps` namespace. Reads the API key from
 * VITE_GOOGLE_MAPS_API_KEY -- never hardcoded.
 */
export function loadGoogleMaps(): Promise<typeof google.maps> {
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY

  if (!apiKey) {
    return Promise.reject(
      new Error('VITE_GOOGLE_MAPS_API_KEY is not set. Add it to frontend/.env (see .env.example).'),
    )
  }

  if (loadPromise) return loadPromise

  loadPromise = new Promise((resolve, reject) => {
    const existing = document.getElementById('google-maps-script')
    if (existing) {
      existing.addEventListener('load', () => resolve(google.maps))
      existing.addEventListener('error', () => reject(new Error('Failed to load Google Maps script')))
      return
    }

    const script = document.createElement('script')
    script.id = 'google-maps-script'
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(apiKey)}&v=weekly`
    script.async = true
    script.onload = () => resolve(google.maps)
    script.onerror = () => reject(new Error('Failed to load Google Maps script'))
    document.head.appendChild(script)
  })

  return loadPromise
}
