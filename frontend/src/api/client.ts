// A tiny fetch wrapper. Every API call goes through `api()`, so auth headers,
// JSON parsing and error messages are handled in exactly one place.

const TOKEN_KEY = 'jobtrack_token'
const BASE = import.meta.env.VITE_API_URL ?? '' // '' = same origin (dev proxy / nginx)

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

type Options = {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
  body?: unknown
  form?: Record<string, string> // sent as application/x-www-form-urlencoded
}

/** FastAPI errors look like {detail: "msg"} or {detail: [{msg, loc}, ...]} */
function errorMessage(data: unknown, fallback: string): string {
  const detail = (data as { detail?: unknown })?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map((d: { msg?: string; loc?: string[] }) => {
        const field = d.loc?.filter((x) => x !== 'body').join('.')
        const msg = (d.msg ?? 'Invalid value').replace(/^Value error, /, '')
        return field ? `${field}: ${msg}` : msg
      })
      .join('; ')
  }
  return fallback
}

export async function api<T>(path: string, opts: Options = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`

  let body: BodyInit | undefined
  if (opts.form) {
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
    body = new URLSearchParams(opts.form)
  } else if (opts.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(opts.body)
  }

  const res = await fetch(`${BASE}/api${path}`, { method: opts.method ?? 'GET', headers, body })

  if (res.status === 401 && token) {
    // Token expired or invalid -> log out everywhere.
    tokenStore.clear()
    window.dispatchEvent(new Event('jobtrack:logout'))
  }
  if (res.status === 204) return undefined as T

  const data = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, errorMessage(data, `Request failed (${res.status})`))
  return data as T
}
