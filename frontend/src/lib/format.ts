import type { Status } from '../types'

export const STATUS_LABEL: Record<Status, string> = {
  wishlist: 'Wishlist',
  applied: 'Applied',
  oa: 'Online Assessment',
  interview: 'Interview',
  offer: 'Offer',
  rejected: 'Rejected',
}

export function formatSalary(min: number | null, max: number | null): string {
  const k = (n: number) => (n >= 1000 ? `$${Math.round(n / 1000)}k` : `$${n}`)
  if (min != null && max != null) return min === max ? k(min) : `${k(min)}–${k(max)}`
  if (min != null) return `${k(min)}+`
  if (max != null) return `up to ${k(max)}`
  return ''
}

/** "2026-11-27" -> "Nov 27, 2026" without timezone surprises. */
export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

export const percent = (x: number) => `${Math.round(x * 100)}%`

/** Days from today until an ISO date (negative = in the past). */
export function daysUntil(iso: string, today = new Date()): number {
  const [y, m, d] = iso.split('-').map(Number)
  const target = Date.UTC(y, m - 1, d)
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate())
  return Math.round((target - now) / 86_400_000)
}

/** Turn "" into null for optional numeric form fields. */
export const numOrNull = (v: string): number | null => (v.trim() === '' ? null : Number(v))
