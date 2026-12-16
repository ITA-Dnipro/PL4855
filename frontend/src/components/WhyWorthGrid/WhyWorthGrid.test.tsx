import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { WHY_WORTH_MOCK } from './mockData'
import WhyWorthGrid from './WhyWorthGrid'

const API_ITEMS = [
  { title: 'API title one', desc: 'API description one' },
  { title: 'API title two', desc: 'API description two' },
]

function mockFetchResponse(body: unknown, ok = true) {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok,
      status: ok ? 200 : 500,
      json: () => Promise.resolve(body),
    }),
  )
}

describe('WhyWorthGrid', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('shows skeleton placeholders while loading', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))

    render(<WhyWorthGrid />)

    expect(screen.getAllByTestId('why-worth-skeleton')).toHaveLength(6)
    expect(screen.getByRole('region', { name: 'Чому варто' })).toHaveAttribute(
      'aria-busy',
      'true',
    )
  })

  it('renders items from the API', async () => {
    mockFetchResponse({ why_worth: API_ITEMS })

    render(<WhyWorthGrid />)

    expect(await screen.findByText('API title one')).toBeInTheDocument()
    expect(screen.getByText('API description two')).toBeInTheDocument()
    expect(screen.queryAllByTestId('why-worth-skeleton')).toHaveLength(0)
    expect(screen.getByRole('region', { name: 'Чому варто' })).toHaveAttribute(
      'aria-busy',
      'false',
    )
    expect(fetch).toHaveBeenCalledWith(
      '/api/content/landing/',
      expect.any(Object),
    )
  })

  it('falls back to mock data when the request fails', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Network error')))

    render(<WhyWorthGrid />)

    expect(await screen.findByText(WHY_WORTH_MOCK[0].title)).toBeInTheDocument()
    expect(screen.getAllByRole('article')).toHaveLength(WHY_WORTH_MOCK.length)
  })

  it('falls back to mock data when the API returns an error status', async () => {
    mockFetchResponse({}, false)

    render(<WhyWorthGrid />)

    expect(await screen.findByText(WHY_WORTH_MOCK[0].title)).toBeInTheDocument()
  })

  it('falls back to mock data when the API returns no items', async () => {
    mockFetchResponse({ why_worth: [] })

    render(<WhyWorthGrid />)

    expect(await screen.findByText(WHY_WORTH_MOCK[0].title)).toBeInTheDocument()
  })

  it('makes every card keyboard-focusable and named by its title', async () => {
    mockFetchResponse({ why_worth: API_ITEMS })

    render(<WhyWorthGrid />)

    const card = await screen.findByRole('article', { name: 'API title one' })
    expect(card).toHaveAttribute('tabIndex', '0')
    card.focus()
    expect(card).toHaveFocus()
  })
})
