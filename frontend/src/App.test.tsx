import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import App from './App'
import { AuthProvider } from './auth/AuthContext'
import { card, mockFetch, renderWithProviders } from './test/utils'

const user = {
  id: 1,
  email: 'sean@example.com',
  full_name: 'Sean',
  email_reminders: true,
  has_resume: false,
  created_at: '2026-11-01T00:00:00Z',
}

describe('App', () => {
  it('redirects guests to the login page', async () => {
    mockFetch({})
    renderWithProviders(
      <AuthProvider>
        <App />
      </AuthProvider>,
    )
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
  })

  it('logs in and shows the board', async () => {
    const calls = mockFetch({
      'POST /auth/login': { body: { access_token: 'tok', token_type: 'bearer' } },
      'GET /users/me': { body: user },
      'GET /applications': { body: [card({ company: 'Shopify' })] },
      'GET /reminders': { body: [] },
    })
    renderWithProviders(
      <AuthProvider>
        <App />
      </AuthProvider>,
      '/login',
    )
    await userEvent.type(await screen.findByLabelText('Email'), 'sean@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'password123')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))

    expect(await screen.findByRole('heading', { name: 'Applications' })).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('Shopify')).toBeInTheDocument())
    expect(localStorage.getItem('jobtrack_token')).toBe('tok')
    const login = calls.find((c) => c.path === '/auth/login')
    expect(login?.body).toBe('username=sean%40example.com&password=password123')
  })

  it('shows the API error on bad login', async () => {
    mockFetch({ 'POST /auth/login': { status: 401, body: { detail: 'Incorrect email or password' } } })
    renderWithProviders(
      <AuthProvider>
        <App />
      </AuthProvider>,
      '/login',
    )
    await userEvent.type(await screen.findByLabelText('Email'), 'x@y.com')
    await userEvent.type(screen.getByLabelText('Password'), 'wrongpass')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByText('Incorrect email or password')).toBeInTheDocument()
  })
})
