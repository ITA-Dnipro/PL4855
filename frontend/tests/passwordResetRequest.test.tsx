import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import PasswordResetRequest from '../src/pages/PasswordResetRequest'

const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  fetchMock.mockReset()
})

async function submitEmail(email: string) {
  const user = userEvent.setup()
  render(<MemoryRouter><PasswordResetRequest /></MemoryRouter>)
  if (email) await user.type(screen.getByLabelText('Електронна пошта'), email)
  await user.click(screen.getByRole('button', { name: 'Відновити пароль' }))
  return user
}

describe('PasswordResetRequest', () => {
  it.each([
    ['', 'Введіть електронну пошту'],
    ['exgmail.com', 'Введіть адресу електронної пошти у форматі name@example.com'],
  ])('shows an error for "%s" and does not call the API', async (email, message) => {
    await submitEmail(email)

    const input = screen.getByLabelText('Електронна пошта')
    expect(screen.getByText(message)).toBeVisible()
    expect(input).toHaveAttribute('aria-invalid', 'true')
    expect(input).toHaveFocus()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('sends the trimmed email and shows the success message', async () => {
    fetchMock.mockResolvedValue(Response.json({ detail: 'ok' }))
    await submitEmail(' olya@example.com ')

    const heading = await screen.findByRole('heading', { name: 'Відновлення пароля майже завершено' })
    expect(heading).toHaveFocus()
    expect(heading).toHaveAccessibleDescription(/Перевірте пошту/)
    expect(screen.getByRole('link', { name: 'Повернутися до входу' })).toHaveAttribute('href', '/login')
    expect(screen.queryByLabelText('Електронна пошта')).not.toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringMatching(/\/api\/auth\/password-reset\/$/),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ email: 'olya@example.com' }),
      }),
    )
  })

  it.each([
    [400, 'Перевірте адресу електронної пошти'],
    [429, 'Забагато спроб. Спробуйте пізніше.'],
    [500, 'Не вдалося надіслати запит. Спробуйте ще раз пізніше.'],
  ])('shows a message for HTTP %s', async (status, message) => {
    fetchMock.mockResolvedValue(new Response(null, { status }))
    await submitEmail('olya@example.com')

    expect(await screen.findByText(message)).toBeVisible()
    expect(screen.queryByText(/Перевірте пошту/)).not.toBeInTheDocument()
  })

  it('shows an error when the server is unreachable', async () => {
    fetchMock.mockRejectedValue(new Error('Network error'))
    await submitEmail('olya@example.com')

    expect(await screen.findByText(/Не вдалося надіслати запит/)).toBeVisible()
  })

  it('disables the form while the request is in progress', async () => {
    let finish!: (response: Response) => void
    fetchMock.mockImplementation(() => new Promise((resolve) => { finish = resolve }))
    await submitEmail('olya@example.com')

    expect(screen.getByRole('button', { name: 'Надсилаємо…' })).toBeDisabled()
    expect(screen.getByLabelText('Електронна пошта')).toBeDisabled()

    finish(Response.json({ detail: 'ok' }))
    expect(await screen.findByText(/Перевірте пошту/)).toBeVisible()
  })

  it('shows an inactive button until an email is entered', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter><PasswordResetRequest /></MemoryRouter>)
    const button = screen.getByRole('button', { name: 'Відновити пароль' })
    expect(button).toHaveClass('login-page__submit--idle')

    await user.type(screen.getByLabelText('Електронна пошта'), 'olya@example.com')
    expect(button).not.toHaveClass('login-page__submit--idle')
  })

  it('clears the error when the user edits the email', async () => {
    const user = await submitEmail('exgmail.com')
    await user.type(screen.getByLabelText('Електронна пошта'), 'a')

    expect(screen.queryByText(/name@example.com/)).not.toBeInTheDocument()
  })
})
