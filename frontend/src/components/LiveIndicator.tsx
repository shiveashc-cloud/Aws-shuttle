import type { Availability } from '../types'

function badgeState(availability: Availability | 'error'): string {
  if (availability === 'Available') return 'available'
  if (availability === 'Unavailable') return 'unavailable'
  if (availability === 'error') return 'error'
  return 'unknown'
}

function badgeLabel(availability: Availability | 'error'): string {
  if (availability === 'Available') return 'Live'
  if (availability === 'Unavailable') return 'Idle'
  if (availability === 'error') return 'Error'
  return 'Unknown'
}

export function LiveIndicator({ availability }: { availability: Availability | 'error' }) {
  const state = badgeState(availability)
  return (
    <span className="live-badge" data-state={state}>
      <span className="live-dot" aria-hidden="true" />
      {badgeLabel(availability)}
    </span>
  )
}
