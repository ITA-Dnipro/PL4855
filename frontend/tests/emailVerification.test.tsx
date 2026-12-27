import '@testing-library/jest-dom/vitest'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import userEvent from '@testing-library/user-event'
import VerifyEmailNotice from '../src/components/EmailVerification/VerifyEmailNotice'
import ResendVerification from '../src/components/EmailVerification/ResendVerification'
import VerifyEmailConfirm from '../src/components/EmailVerification/VerifyEmailConfirm'

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

function mockFetch(status: number) {
  const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status }))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('VerifyEmailNotice', () => {
  it('shows the title', () => {
    render(
      <MemoryRouter>
        <VerifyEmailNotice />
      </MemoryRouter>,
    )

    expect(screen.getByRole('heading', { name: 'Реєстрація майже завершена' })).toBeVisible()
  })

  it('links to login', () => {
    render(
      <MemoryRouter>
        <VerifyEmailNotice />
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: 'Повернутися до входу' })).toHaveAttribute('href', '/login')
  })

  it('passes the email to the resend page', async () => {
    render(
      <MemoryRouter initialEntries={[{ pathname: '/verify-email', state: { email: 'user@example.com' } }]}>
        <Routes>
          <Route path="/verify-email" element={<VerifyEmailNotice />} />
          <Route path="/resend-verification" element={<ResendVerification />} />
        </Routes>
      </MemoryRouter>,
    )

    await userEvent.click(screen.getByRole('link', { name: 'Надіслати ще раз' }))

    expect(screen.getByLabelText('Електронна пошта')).toHaveValue('user@example.com')
  })

  it('opens the manual token form', async () => {
    render(
      <MemoryRouter initialEntries={['/verify-email']}>
        <Routes>
          <Route path="/verify-email" element={<VerifyEmailNotice />} />
          <Route path="/verify-email/confirm" element={<VerifyEmailConfirm />} />
        </Routes>
      </MemoryRouter>,
    )

    await userEvent.click(screen.getByRole('link', { name: 'Ввести вручну' }))

    expect(screen.getByLabelText('Код підтвердження')).toBeVisible()
  })
})

describe('ResendVerification', () => {
  async function submitEmail() {
    render(
      <MemoryRouter>
        <ResendVerification />
      </MemoryRouter>,
    )

    await userEvent.type(screen.getByLabelText('Електронна пошта'), 'user@example.com')
    await userEvent.click(screen.getByRole('button', { name: 'Надіслати' }))
  }

  it('sends the email and shows the success message', async () => {
    const fetchMock = mockFetch(200)
    await submitEmail()

    expect(await screen.findByText('Лист надіслано. Перевірте пошту.')).toBeVisible()
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/auth/resend-verification/'),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ email: 'user@example.com' }),
      }),
    )
  })

  it('shows the rate-limit message on 429', async () => {
    mockFetch(429)
    await submitEmail()

    expect(await screen.findByText('Забагато спроб. Спробуйте пізніше.')).toBeVisible()
  })

  it('shows an error and allows a retry on 500', async () => {
    mockFetch(500)
    await submitEmail()

    expect(await screen.findByText('Не вдалося надіслати лист. Спробуйте ще раз.')).toBeVisible()
    expect(screen.getByRole('button', { name: 'Надіслати' })).toBeEnabled()
  })

  it('disables the button while the request is pending', async () => {
    // Промис без ответа: запрос "висит", пока идёт тест
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise(() => {})))
    await submitEmail()

    expect(screen.getByRole('button', { name: 'Надсилаємо…' })).toBeDisabled()
  })
})

describe('VerifyEmailConfirm', () => {
  function renderConfirm(url: string) {
    render(
      <MemoryRouter initialEntries={[url]}>
        <Routes>
          <Route path="/verify-email/confirm" element={<VerifyEmailConfirm />} />
          <Route path="/login" element={<h1>Вхід</h1>} />
        </Routes>
      </MemoryRouter>,
    )
  }

  function expectTokenSent(fetchMock: ReturnType<typeof mockFetch>, token: string) {
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/auth/verify-email/'),
      expect.objectContaining({ method: 'POST', body: JSON.stringify({ token }) }),
    )
  }

  it('verifies the token from the link and redirects to login', async () => {
    vi.useFakeTimers()
    const fetchMock = mockFetch(200)
    renderConfirm('/verify-email/confirm?token=abc123')

    await act(() => vi.advanceTimersByTimeAsync(0))
    expect(screen.getByRole('heading', { name: 'Реєстрація завершена!' })).toBeVisible()
    expectTokenSent(fetchMock, 'abc123')

    await act(() => vi.advanceTimersByTimeAsync(2000))
    expect(screen.getByRole('heading', { name: 'Вхід' })).toBeVisible()
  })

  it('shows an error with a resend link on an invalid token', async () => {
    mockFetch(400)
    renderConfirm('/verify-email/confirm?token=bad')

    expect(await screen.findByRole('heading', { name: 'Помилка активації' })).toBeVisible()
    expect(screen.getByRole('link', { name: 'Надіслати лист ще раз' })).toHaveAttribute('href', '/resend-verification')
  })

  it('verifies a manually entered token without surrounding spaces', async () => {
    const fetchMock = mockFetch(200)
    renderConfirm('/verify-email/confirm')

    await userEvent.type(screen.getByLabelText('Код підтвердження'), '  abc123  ')
    await userEvent.click(screen.getByRole('button', { name: 'Підтвердити' }))

    expect(await screen.findByRole('heading', { name: 'Реєстрація завершена!' })).toBeVisible()
    expectTokenSent(fetchMock, 'abc123')
  })
})
