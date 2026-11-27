import type { ReactElement } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import type { ApplicationSummary } from '../types'

export function renderWithProviders(ui: ReactElement, route = '/') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  )
}

/** Replace global fetch with a router of fake API responses: { 'POST /auth/login': body } */
export function mockFetch(routes: Record<string, { status?: number; body?: unknown }>) {
  const calls: { method: string; path: string; body: unknown }[] = []
  const fn = vi.fn(async (url: string, init?: RequestInit) => {
    const method = init?.method ?? 'GET'
    const path = url.replace(/^.*\/api/, '')
    const raw = init?.body
    calls.push({ method, path, body: typeof raw === 'string' ? JSON.parse(raw) : raw?.toString() })
    const route = routes[`${method} ${path}`]
    if (!route) return new Response(JSON.stringify({ detail: 'not mocked' }), { status: 404 })
    const status = route.status ?? 200
    return new Response(status === 204 ? null : JSON.stringify(route.body ?? {}), { status })
  })
  vi.stubGlobal('fetch', fn)
  return calls
}

export function card(overrides: Partial<ApplicationSummary> = {}): ApplicationSummary {
  return {
    id: 1,
    company: 'Shopify',
    role: 'Backend Intern',
    location: 'Toronto, ON',
    status: 'applied',
    position: 0,
    applied_date: '2026-11-20',
    follow_up_date: null,
    salary_min: null,
    salary_max: null,
    updated_at: '2026-11-20T00:00:00Z',
    ...overrides,
  }
}
