import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { card, mockFetch, renderWithProviders } from '../test/utils'
import ApplicationForm from './ApplicationForm'
import KanbanBoard from './KanbanBoard'
import MatchResultView from './MatchResultView'

describe('KanbanBoard', () => {
  it('renders all six columns with their cards and counts', () => {
    renderWithProviders(
      <KanbanBoard
        apps={[card({ id: 1, company: 'Shopify' }), card({ id: 2, company: 'Cohere', status: 'offer' })]}
        onMove={() => {}}
      />,
    )
    for (const name of ['Wishlist', 'Applied', 'Online Assessment', 'Interview', 'Offer', 'Rejected']) {
      expect(screen.getByRole('region', { name })).toBeInTheDocument()
    }
    const offer = screen.getByRole('region', { name: 'Offer' })
    expect(offer).toHaveTextContent('Cohere')
    expect(offer).toHaveTextContent('1')
    expect(screen.getByText('Shopify').closest('a')).toHaveAttribute('href', '/applications/1')
  })
})

describe('ApplicationForm', () => {
  it('submits cleaned values', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)
    renderWithProviders(<ApplicationForm submitLabel="Add" onSubmit={onSubmit} />)
    await userEvent.type(screen.getByLabelText(/Company/), '  Shopify ')
    await userEvent.type(screen.getByLabelText(/^Role/), 'Backend Intern')
    await userEvent.type(screen.getByLabelText(/Salary min/), '60000')
    await userEvent.click(screen.getByRole('button', { name: 'Add' }))
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ company: 'Shopify', role: 'Backend Intern', salary_min: 60000, salary_max: null }),
    )
  })

  it('blocks min salary > max salary', async () => {
    const onSubmit = vi.fn()
    renderWithProviders(<ApplicationForm submitLabel="Add" onSubmit={onSubmit} />)
    await userEvent.type(screen.getByLabelText(/Company/), 'A')
    await userEvent.type(screen.getByLabelText(/^Role/), 'B')
    await userEvent.type(screen.getByLabelText(/Salary min/), '90000')
    await userEvent.type(screen.getByLabelText(/Salary max/), '50000')
    await userEvent.click(screen.getByRole('button', { name: 'Add' }))
    expect(screen.getByText(/Minimum salary is higher/)).toBeInTheDocument()
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('auto-fills from pasted text via the API', async () => {
    const calls = mockFetch({
      'POST /ai/extract': {
        body: { company: 'Cohere', role: 'ML Intern', location: 'Toronto, ON', job_description: 'LLMs', source: 'keyword' },
      },
    })
    renderWithProviders(<ApplicationForm submitLabel="Add" onSubmit={vi.fn()} showAutofill />)
    await userEvent.type(screen.getByLabelText(/Auto-fill/), 'Some posting text')
    await userEvent.click(screen.getByRole('button', { name: 'Auto-fill' }))
    await waitFor(() => expect(screen.getByLabelText(/Company/)).toHaveValue('Cohere'))
    expect(screen.getByLabelText(/^Role/)).toHaveValue('ML Intern')
    expect(calls[0]).toMatchObject({ method: 'POST', path: '/ai/extract', body: { text: 'Some posting text' } })
  })
})

describe('MatchResultView', () => {
  it('shows score and keywords', () => {
    renderWithProviders(
      <MatchResultView
        result={{ score: 62, matched_keywords: ['Python'], missing_keywords: ['Docker'], summary: 'Decent', source: 'keyword' }}
      />,
    )
    expect(screen.getByLabelText('Match score 62 out of 100')).toBeInTheDocument()
    expect(screen.getByText('✓ Python')).toBeInTheDocument()
    expect(screen.getByText('+ Docker')).toBeInTheDocument()
  })
})
