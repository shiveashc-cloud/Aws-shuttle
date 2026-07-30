import { StatusCard } from './components/StatusCard'
import { DirectionCard } from './components/DirectionCard'
import { MetaCard } from './components/MetaCard'
import { LoadingCard, ErrorCard, NotFoundCard } from './components/StateCards'
import { DevPanel } from './components/DevPanel'
import { useShuttleStatus } from './useShuttleStatus'

const SHUTTLE_ID = 'shuttle-a'
const SHOW_DEV_PANEL = import.meta.env.VITE_SHOW_DEV_PANEL === 'true'

function App() {
  const { state, refresh } = useShuttleStatus(SHUTTLE_ID)

  return (
    <div className="app-shell">
      <main className="app-column">
        <header className="app-header">
          <span className="app-eyebrow">Live Status</span>
          <h1 className="app-title">Campus Shuttle Live Status</h1>
        </header>

        {state.kind === 'loading' && <LoadingCard />}
        {state.kind === 'error' && <ErrorCard message={state.message} onRetry={refresh} />}
        {state.kind === 'not-found' && <NotFoundCard message={state.message} />}
        {state.kind === 'ready' && (
          <>
            <StatusCard status={state.status} />
            <DirectionCard status={state.status} />
            <MetaCard status={state.status} />
          </>
        )}

        {SHOW_DEV_PANEL && <DevPanel onSeeded={refresh} />}

        <p className="app-footer">Refreshes automatically every 5 seconds</p>
      </main>
    </div>
  )
}

export default App
