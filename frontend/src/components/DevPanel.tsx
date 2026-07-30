import { useState } from 'react'
import { seedMockState } from '../api'

const PRESETS: Array<{ key: Parameters<typeof seedMockState>[0]; label: string }> = [
  { key: 'available-towards-campus', label: 'Available · Towards Campus' },
  { key: 'available-towards-hostel', label: 'Available · Towards Hostel' },
  { key: 'unavailable', label: 'Unavailable' },
  { key: 'unknown', label: 'Status unknown' },
]

/**
 * Local-development-only panel for demoing the three required states
 * without needing the real GPS simulator running. Only rendered when
 * VITE_SHOW_DEV_PANEL=true (see .env.example) -- never shown to students
 * in a production build.
 */
export function DevPanel({ onSeeded }: { onSeeded: () => void }) {
  const [pending, setPending] = useState<string | null>(null)

  async function handleSeed(state: Parameters<typeof seedMockState>[0]) {
    setPending(state)
    try {
      await seedMockState(state)
      onSeeded()
    } finally {
      setPending(null)
    }
  }

  return (
    <section className="card dev-panel" aria-label="Local demo panel">
      <p className="dev-panel-label">Dev / demo panel</p>
      <p className="dev-panel-hint">
        Local development only — seeds the mock API with a demo state. Not shown to students.
      </p>
      <div className="dev-panel-buttons">
        {PRESETS.map((preset) => (
          <button
            key={preset.key}
            type="button"
            onClick={() => handleSeed(preset.key)}
            disabled={pending === preset.key}
          >
            {pending === preset.key ? 'Seeding…' : preset.label}
          </button>
        ))}
      </div>
    </section>
  )
}
