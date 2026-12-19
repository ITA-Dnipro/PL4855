import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import WhyWorthGrid from '../src/components/WhyWorthGrid/WhyWorthGrid'
import { whyWorthMock } from '../src/components/WhyWorthGrid/whyWorth.mock'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('shows loading text before data arrives', () => {
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))

  render(<WhyWorthGrid />)

  expect(screen.getByText('Завантаження...')).toBeInTheDocument()
})

test('shows items from the API', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ why_worth: [{ title: 'From API', desc: 'Text' }] }),
    }),
  )

  render(<WhyWorthGrid />)

  expect(await screen.findByText('From API')).toBeInTheDocument()
})

test('shows mock items when the API is not available', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Network error')))

  render(<WhyWorthGrid />)

  expect(await screen.findByText(whyWorthMock[0].title)).toBeInTheDocument()
})

test('shows mock items when the API returns an error', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false }))

  render(<WhyWorthGrid />)

  expect(await screen.findByText(whyWorthMock[0].title)).toBeInTheDocument()
})

test('cards can be focused with the keyboard', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Network error')))

  render(<WhyWorthGrid />)

  const cards = await screen.findAllByRole('article')
  expect(cards[0]).toHaveAttribute('tabIndex', '0')
})
