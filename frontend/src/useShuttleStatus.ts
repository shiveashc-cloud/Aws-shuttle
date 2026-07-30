import { useCallback, useEffect, useRef, useState } from 'react'
import { fetchShuttleStatus, ShuttleNotFoundError } from './api'
import type { FetchState } from './types'

const POLL_INTERVAL_MS = 5000

export function useShuttleStatus(shuttleId: string) {
  const [state, setState] = useState<FetchState>({ kind: 'loading' })
  const isFirstLoad = useRef(true)

  const load = useCallback(async () => {
    try {
      const status = await fetchShuttleStatus(shuttleId)
      setState({ kind: 'ready', status })
    } catch (err) {
      if (err instanceof ShuttleNotFoundError) {
        setState({ kind: 'not-found', message: err.message })
        return
      }
      const message = err instanceof Error ? err.message : 'Unknown error'
      setState({ kind: 'error', message })
    } finally {
      isFirstLoad.current = false
    }
  }, [shuttleId])

  useEffect(() => {
    load()
    const intervalId = setInterval(load, POLL_INTERVAL_MS)
    return () => clearInterval(intervalId)
  }, [load])

  return { state, refresh: load }
}
