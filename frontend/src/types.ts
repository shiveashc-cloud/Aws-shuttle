export type Availability = 'Available' | 'Unavailable' | 'Status unknown'

export type Direction = 'Towards Campus' | 'Towards Hostel' | 'Direction unknown'

export interface LatLng {
  latitude: number
  longitude: number
}

export interface ShuttleStatus {
  shuttleId: string
  availability: Availability
  direction: Direction
  latitude: number | null
  longitude: number | null
  lastUpdatedAt: string | null
  lastUpdatedSecondsAgo: number | null
  message: string
  referencePoints?: {
    campus: LatLng
    hostel: LatLng
  }
}

export interface ApiErrorBody {
  error: string
  message?: string
}

export type FetchState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'not-found'; message: string }
  | { kind: 'ready'; status: ShuttleStatus }
