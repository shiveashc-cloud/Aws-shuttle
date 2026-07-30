import type { ShuttleStatus } from '../types'
import { formatSecondsAgo, formatTimestamp } from '../formatTime'

export function MetaCard({ status }: { status: ShuttleStatus }) {
  return (
    <section className="card" aria-label="Last update details">
      <div className="meta-row">
        <span className="meta-label">Last location update</span>
        <span className="meta-value">{formatSecondsAgo(status.lastUpdatedSecondsAgo)}</span>
      </div>
      <div className="meta-row">
        <span className="meta-label">Timestamp</span>
        <span className="meta-value">{formatTimestamp(status.lastUpdatedAt)}</span>
      </div>
    </section>
  )
}
