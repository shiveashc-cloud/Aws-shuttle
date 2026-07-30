/** Format a whole number of seconds as a short relative-time string, e.g.
 * "12 seconds ago", "1 minute ago", "3 minutes ago". */
export function formatSecondsAgo(seconds: number | null): string {
  if (seconds === null) return 'never'
  if (seconds < 1) return 'just now'
  if (seconds < 60) return `${seconds} second${seconds === 1 ? '' : 's'} ago`

  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes} minute${minutes === 1 ? '' : 's'} ago`

  const hours = Math.floor(minutes / 60)
  return `${hours} hour${hours === 1 ? '' : 's'} ago`
}

/** Format an ISO-8601 UTC timestamp for display, e.g. "10:30:00 UTC". */
export function formatTimestamp(isoTimestamp: string | null): string {
  if (!isoTimestamp) return '—'
  const date = new Date(isoTimestamp)
  if (Number.isNaN(date.getTime())) return '—'
  return `${date.toLocaleTimeString(undefined, { hour12: false })} UTC`
}
