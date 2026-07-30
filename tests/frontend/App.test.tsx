import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App'

describe('App', () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('shows a loading state before the first fetch resolves', () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => new Promise(() => {})), // never resolves
    )
    render(<App />)
    expect(screen.getByText(/checking the shuttle/i)).toBeInTheDocument()
  })

  it('renders the available state with direction and status word', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: true,
        status: 200,
        json: async () => ({
          shuttleId: 'shuttle-a',
          availability: 'Available',
          direction: 'Towards Campus',
          latitude: 12.96,
          longitude: 77.6,
          lastUpdatedAt: '2026-07-28T10:30:00Z',
          lastUpdatedSecondsAgo: 12,
          message: 'GPS tracker is sending live updates',
          referencePoints: {
            campus: { latitude: 12.9716, longitude: 77.5946 },
            hostel: { latitude: 12.9352, longitude: 77.6146 },
          },
        }),
      })),
    )

    render(<App />)

    await waitFor(() => expect(screen.getByText('Available')).toBeInTheDocument())
    expect(screen.getByText('Towards Campus')).toBeInTheDocument()
    expect(screen.getByText(/12 seconds ago/i)).toBeInTheDocument()
  })

  it('renders a not-found state with a 404 response', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: false,
        status: 404,
        json: async () => ({ error: 'shuttle_not_found', message: 'No data yet.' }),
      })),
    )

    render(<App />)

    await waitFor(() => expect(screen.getByText(/isn't set up yet/i)).toBeInTheDocument())
  })

  it('renders an error state and allows retry when the request fails', async () => {
    const fetchMock = vi.fn(async () => {
      throw new Error('Network unreachable')
    })
    vi.stubGlobal('fetch', fetchMock)

    render(<App />)

    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
    expect(screen.getByText(/network unreachable/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /try again/i })).toBeInTheDocument()
  })
})
