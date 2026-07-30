import { describe, expect, it } from 'vitest'
import { formatSecondsAgo, formatTimestamp } from '../src/formatTime'

describe('formatSecondsAgo', () => {
  it('returns "never" for null', () => {
    expect(formatSecondsAgo(null)).toBe('never')
  })

  it('returns "just now" for 0 seconds', () => {
    expect(formatSecondsAgo(0)).toBe('just now')
  })

  it('formats singular second', () => {
    expect(formatSecondsAgo(1)).toBe('1 second ago')
  })

  it('formats plural seconds', () => {
    expect(formatSecondsAgo(12)).toBe('12 seconds ago')
  })

  it('formats minutes', () => {
    expect(formatSecondsAgo(125)).toBe('2 minutes ago')
  })

  it('formats hours', () => {
    expect(formatSecondsAgo(7300)).toBe('2 hours ago')
  })
})

describe('formatTimestamp', () => {
  it('returns an em-dash for null', () => {
    expect(formatTimestamp(null)).toBe('—')
  })

  it('returns an em-dash for an invalid timestamp', () => {
    expect(formatTimestamp('not-a-date')).toBe('—')
  })

  it('formats a valid ISO timestamp with UTC suffix', () => {
    expect(formatTimestamp('2026-07-28T10:30:00Z')).toMatch(/UTC$/)
  })
})
