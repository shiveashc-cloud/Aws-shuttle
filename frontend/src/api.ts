import type { ApiErrorBody, ShuttleStatus } from './types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export class ShuttleNotFoundError extends Error {}
export class ShuttleApiError extends Error {}

/**
 * Fetch the current status of a shuttle from the status API
 * (GET /shuttles/{shuttleId}/status). Works identically against the real
 * API Gateway endpoint or the local mock API server -- only
 * VITE_API_BASE_URL changes.
 */
export async function fetchShuttleStatus(shuttleId: string): Promise<ShuttleStatus> {
  const response = await fetch(`${API_BASE_URL}/shuttles/${encodeURIComponent(shuttleId)}/status`)

  if (response.status === 404) {
    const body = (await safeJson(response)) as ApiErrorBody | null
    throw new ShuttleNotFoundError(body?.message ?? 'Shuttle not found')
  }

  if (!response.ok) {
    const body = (await safeJson(response)) as ApiErrorBody | null
    throw new ShuttleApiError(body?.message ?? `Request failed with status ${response.status}`)
  }

  return (await response.json()) as ShuttleStatus
}

async function safeJson(response: Response): Promise<unknown> {
  try {
    return await response.json()
  } catch {
    return null
  }
}

/** Seed a demo state via the local mock API server's dev-only endpoint. */
export async function seedMockState(
  state: 'available-towards-campus' | 'available-towards-hostel' | 'unavailable' | 'unknown',
): Promise<void> {
  await fetch(`${API_BASE_URL}/mock/seed`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ state }),
  })
}
