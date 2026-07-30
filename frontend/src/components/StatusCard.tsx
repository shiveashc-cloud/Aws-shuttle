import type { ShuttleStatus } from '../types'
import { LiveIndicator } from './LiveIndicator'

function statusDataState(availability: ShuttleStatus['availability']): string {
  if (availability === 'Available') return 'available'
  if (availability === 'Unavailable') return 'unavailable'
  return 'unknown'
}

export function StatusCard({ status }: { status: ShuttleStatus }) {
  return (
    <section className="card hero-card" aria-live="polite">
      <div className="hero-top-row">
        <span className="shuttle-name">Shuttle A</span>
        <LiveIndicator availability={status.availability} />
      </div>

      <p className="status-word" data-state={statusDataState(status.availability)}>
        {status.availability}
      </p>

      <p className="status-explainer">{status.message}</p>
    </section>
  )
}
