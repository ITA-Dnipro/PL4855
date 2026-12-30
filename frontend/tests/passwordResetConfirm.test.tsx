import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import PasswordResetConfirm from '../src/pages/PasswordResetConfirm'

const LINK = '/reset-password?uid=MQ&token=abc-123'
const PASSWORD = 'NewPassw0rd'
const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  fetchMock.mockReset()
})

function renderPage(url = LINK) {
  render(<MemoryRouter initialEntries={[url]}><PasswordResetConfirm /></MemoryRouter>)
  return userEvent.setup()
}

async function submit(user: ReturnType<typeof userEvent.setup>, password = PASSWORD, repeat = password) {
  if (password) await user.type(screen.getByLabelText('Новий пароль'), password)
  if (repeat) await user.type(screen.getByLabelText('Повторіть новий пароль'), repeat)
  await user.click(screen.getByRole('button', { name: 'Зберегти пароль' }))
}

function expectRequest() {
  expect(fetchMock).toHaveBeenCalledWith(
    expect.stringMatching(/\/api\/auth\/password-reset\/confirm\/$/),
    expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ uid: 'MQ', token: 'abc-123', password: PASSWORD }),
    }),
  )
}

describe('PasswordResetConfirm', () => {
  it.each([
    ['query', LINK],
    ['query with a trailing slash', '/reset-password/?token=abc-123&uid=MQ'],
    ['hash', '/reset-password#uid=MQ&token=abc-123'],
  ])('reads the link from the %s and saves the password', async (_, url) => {
    fetchMock.mockResolvedValue(Response.json({ detail: 'ok' }))
    const user = renderPage(url)
    expect(screen.queryByLabelText('Посилання з листа')).not.toBeInTheDocument()
    await submit(user)

    const heading = await screen.findByRole('heading', { name: 'Пароль збережено' })
    expect(heading).toHaveFocus()
    expect(heading).toHaveAccessibleDescription('Ваш новий пароль успішно збережено')
    expect(screen.getByRole('link', { name: 'Повернутися до входу' })).toHaveAttribute('href', '/login')
    expectRequest()
  })

  it('accepts a pasted link when the URL has no token', async () => {
    fetchMock.mockResolvedValue(Response.json({ detail: 'ok' }))
    const user = renderPage('/reset-password')
    await user.type(screen.getByLabelText('Посилання з листа'), `http://localhost:5173${LINK}`)
    await submit(user)

    expect(await screen.findByRole('heading', { name: 'Пароль збережено' })).toBeVisible()
    expectRequest()
  })

  it('asks for the full link when the pasted text has no token', async () => {
    const user = renderPage('/reset-password')
    await user.type(screen.getByLabelText('Посилання з листа'), 'http://localhost:5173/reset-password?uid=MQ')
    await submit(user)

    expect(screen.getByText('Вставте повне посилання з листа')).toBeVisible()
    expect(screen.getByLabelText('Посилання з листа')).toHaveFocus()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it.each(['Short1a', 'nouppercase1', 'NOLOWERCASE1', 'NoDigitsHere'])('rejects the weak password %s', async (password) => {
    const user = renderPage()
    await submit(user, password)

    expect(screen.getByText('Пароль не відповідає вимогам')).toBeVisible()
    expect(screen.getByLabelText('Новий пароль')).toHaveFocus()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('requires both fields', async () => {
    const user = renderPage()
    await submit(user, '', '')

    expect(screen.getByText('Введіть новий пароль')).toBeVisible()
    expect(screen.getAllByText('Повторіть новий пароль')).toHaveLength(2)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('shows an error when the passwords are different and clears it on edit', async () => {
    const user = renderPage()
    await submit(user, PASSWORD, 'Different1')

    expect(screen.getByText(/Паролі не співпадають/)).toBeVisible()
    expect(screen.getByLabelText('Повторіть новий пароль')).toHaveFocus()
    expect(fetchMock).not.toHaveBeenCalled()

    await user.type(screen.getByLabelText('Повторіть новий пароль'), 'a')
    expect(screen.queryByText(/Паролі не співпадають/)).not.toBeInTheDocument()
  })

  it('offers a new email when the link is invalid', async () => {
    fetchMock.mockResolvedValue(Response.json({ token: ['Invalid or expired link.'] }, { status: 400 }))
    await submit(renderPage())

    expect(await screen.findByRole('heading', { name: 'Посилання не діє' })).toBeVisible()
    expect(screen.getByRole('link', { name: 'Надіслати лист ще раз' })).toHaveAttribute('href', '/forgot-password')
  })

  it('shows the password error from the server', async () => {
    fetchMock.mockResolvedValue(Response.json({ password: ['This password is too common.'] }, { status: 400 }))
    await submit(renderPage())

    expect(await screen.findByText('This password is too common.')).toBeVisible()
    const input = screen.getByLabelText('Новий пароль')
    expect(input).toHaveAttribute('aria-invalid', 'true')
    expect(input).toHaveFocus()
    expect(input).toHaveAccessibleDescription(/8\+ символів.*This password is too common\./)
  })

  it.each([
    [429, 'Забагато спроб. Спробуйте пізніше.'],
    [500, 'Не вдалося зберегти пароль. Спробуйте ще раз пізніше.'],
  ])('shows a message for HTTP %s', async (status, message) => {
    fetchMock.mockResolvedValue(new Response(null, { status }))
    await submit(renderPage())

    expect(await screen.findByText(message)).toBeVisible()
  })

  it('shows an error when the server is unreachable', async () => {
    fetchMock.mockRejectedValue(new Error('Network error'))
    await submit(renderPage())

    expect(await screen.findByText(/Не вдалося зберегти пароль/)).toBeVisible()
  })

  it('disables the form while saving', async () => {
    let finish!: (response: Response) => void
    fetchMock.mockImplementation(() => new Promise((resolve) => { finish = resolve }))
    await submit(renderPage())

    expect(screen.getByRole('button', { name: 'Зберігаємо…' })).toBeDisabled()
    expect(screen.getByLabelText('Новий пароль')).toBeDisabled()

    finish(Response.json({ detail: 'ok' }))
    expect(await screen.findByRole('heading', { name: 'Пароль збережено' })).toBeVisible()
  })

  it('shows and hides the password', async () => {
    const user = renderPage()
    const input = screen.getByLabelText('Новий пароль')
    expect(input).toHaveAttribute('type', 'password')

    await user.click(screen.getByRole('button', { name: 'Показати: Новий пароль' }))
    expect(input).toHaveAttribute('type', 'text')
  })
})
