export function LoadingCard() {
  return (
    <section className="card state-card" aria-live="polite" aria-busy="true">
      <span className="live-badge" data-state="unknown">
        <span className="live-dot" aria-hidden="true" />
        Connecting
      </span>
      <div className="skeleton" role="presentation" />
      <p className="state-body">Checking the shuttle&apos;s live status…</p>
    </section>
  )
}

export function ErrorCard({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <section className="card state-card" role="alert">
      <span className="live-badge" data-state="error">
        <span className="live-dot" aria-hidden="true" />
        Connection error
      </span>
      <p className="state-title">Couldn&apos;t reach the shuttle status service</p>
      <p className="state-body">{message}</p>
      <button className="retry-button" onClick={onRetry} type="button">
        Try again
      </button>
    </section>
  )
}

export function NotFoundCard({ message }: { message: string }) {
  return (
    <section className="card state-card" role="alert">
      <span className="live-badge" data-state="unknown">
        <span className="live-dot" aria-hidden="true" />
        Not found
      </span>
      <p className="state-title">Shuttle A isn&apos;t set up yet</p>
      <p className="state-body">{message}</p>
    </section>
  )
}
