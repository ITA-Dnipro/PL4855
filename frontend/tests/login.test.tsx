import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import LoginPage from '../src/pages/Login'
import { login, loginUrl } from '../src/features/auth/login.api'
import type { LoginTransport } from '../src/features/auth/login.api'
import { mockLogin } from '../src/features/auth/login.mock'
import { validateLogin } from '../src/features/auth/login.validation'

afterEach(cleanup)

function renderLogin(transport: LoginTransport, onAuthenticated?: (data: unknown, rememberMe: boolean) => void) {
  const user = userEvent.setup()
  render(
    <MemoryRouter initialEntries={['/login']}>
      <Routes>
        <Route path="/login" element={<LoginPage transport={transport} onAuthenticated={onAuthenticated} />} />
        <Route path="/forgot-password" element={<h1>Відновлення пароля</h1>} />
        <Route path="/register" element={<h1>Реєстрація</h1>} />
      </Routes>
    </MemoryRouter>,
  )
  return user
}

async function fillValid(user: ReturnType<typeof userEvent.setup>, email = 'startup@example.com') {
  await user.type(screen.getByLabelText('Електронна пошта'), email)
  await user.type(screen.getByLabelText('Пароль', { exact: true }), 'DemoPass123!')
}

describe('Login validation', () => {
  it('rejects missing, malformed email and short password', () => {
    expect(validateLogin({ email: '', password: '' })).toEqual({
      email: 'Введіть електронну пошту',
      password: 'Введіть пароль',
    })
    expect(validateLogin({ email: 'exgmail.com', password: 'short' })).toHaveProperty('email')
    expect(validateLogin({ email: 'a@example.com', password: 'short' })).toHaveProperty('password')
    expect(validateLogin({ email: 'a@example.com', password: 'DemoPass123!' })).toEqual({})
  })
})

describe('LoginPage', () => {
  it('shows required errors and never sends an invalid form', async () => {
    const transport = vi.fn<LoginTransport>()
    const user = renderLogin(transport)
    await user.click(screen.getByRole('button', { name: 'Увійти' }))
    expect(screen.getByText('Введіть електронну пошту')).toBeVisible()
    expect(screen.getByText('Введіть пароль')).toBeVisible()
    expect(screen.getByLabelText('Електронна пошта')).toHaveFocus()
    expect(transport).not.toHaveBeenCalled()
  })

  it('shows format and min-length errors, then marks corrected fields valid', async () => {
    const transport = vi.fn<LoginTransport>()
    const user = renderLogin(transport)
    const email = screen.getByLabelText('Електронна пошта')
    const password = screen.getByLabelText('Пароль', { exact: true })
    await user.type(email, 'exgmail.com')
    await user.type(password, 'short')
    await user.click(screen.getByRole('button', { name: 'Увійти' }))
    expect(email).toHaveAttribute('aria-invalid', 'true')
    expect(email).toHaveClass('login-page__input--invalid')
    expect(password).toHaveClass('login-page__input--invalid')
    expect(screen.getByText(/name@example.com/)).toBeVisible()
    expect(screen.getByText(/щонайменше 8 символів/)).toBeVisible()
    expect(transport).not.toHaveBeenCalled()
    await user.clear(email)
    await user.type(email, 'a@example.com')
    await user.clear(password)
    await user.type(password, 'DemoPass123!')
    expect(email).toHaveClass('login-page__input--valid')
    expect(password).toHaveClass('login-page__input--valid')
    expect(screen.queryByText(/name@example.com/)).not.toBeInTheDocument()
  })

  it('toggles password visibility without submitting', async () => {
    const transport = vi.fn<LoginTransport>()
    const user = renderLogin(transport)
    const password = screen.getByLabelText('Пароль', { exact: true })
    await user.type(password, 'DemoPass123!')
    expect(password).toHaveAttribute('type', 'password')
    await user.click(screen.getByRole('button', { name: 'Показати пароль' }))
    expect(password).toHaveAttribute('type', 'text')
    expect(password).toHaveValue('DemoPass123!')
    await user.click(screen.getByRole('button', { name: 'Приховати пароль' }))
    expect(password).toHaveAttribute('type', 'password')
    expect(transport).not.toHaveBeenCalled()
  })

  it.each([
    [401, 'Електронна пошта чи пароль вказані некоректно'],
    [429, 'Забагато спроб входу. Спробуйте пізніше.'],
    [423, 'Забагато спроб входу. Спробуйте пізніше.'],
    [503, 'Не вдалося увійти. Спробуйте ще раз пізніше.'],
  ])('handles HTTP %s', async (status, message) => {
    const transport = vi.fn<LoginTransport>().mockResolvedValue(new Response(null, { status }))
    const user = renderLogin(transport)
    await fillValid(user)
    await user.click(screen.getByRole('button', { name: 'Увійти' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(screen.getByRole('button', { name: 'Увійти' })).toBeEnabled()
  })

  it('shows a loading state, prevents duplicate submits, and passes remember-me to the auth integration', async () => {
    let finish!: (response: Response) => void
    const transport = vi.fn<LoginTransport>().mockImplementation(() => new Promise((resolve) => { finish = resolve }))
    const authenticated = vi.fn()
    const user = renderLogin(transport, authenticated)
    await fillValid(user)
    await user.click(screen.getByRole('checkbox', { name: 'Запам’ятати мене' }))
    await user.click(screen.getByRole('button', { name: 'Увійти' }))
    const busyButton = screen.getByRole('button', { name: 'Вхід…' })
    expect(busyButton).toBeDisabled()
    expect(screen.getByLabelText('Пароль', { exact: true })).toBeDisabled()
    await user.click(busyButton)
    expect(transport).toHaveBeenCalledTimes(1)
    const payload = { user: { role: 'startup' } }
    finish(Response.json(payload))
    expect(await screen.findByRole('status')).toHaveTextContent('Дані входу підтверджено.')
    expect(authenticated).toHaveBeenCalledWith(payload, true)
    expect(screen.getByLabelText('Пароль', { exact: true })).toHaveValue('')
  })

  it.each(['startup', 'investor'])('supports %s login with the same mock form', async (role) => {
    const authenticated = vi.fn()
    const user = renderLogin(mockLogin, authenticated)
    await fillValid(user, `${role}@example.com`)
    await user.click(screen.getByRole('button', { name: 'Увійти' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Демонстраційний вхід успішний.')
    expect(authenticated).toHaveBeenCalledWith(expect.objectContaining({
      user: expect.objectContaining({ role }),
      mock: true,
    }), false)
  })

  it('navigates to the password reset page', async () => {
    const user = renderLogin(vi.fn())
    await user.click(screen.getByRole('link', { name: 'Забули пароль?' }))
    expect(screen.getByRole('heading', { name: 'Відновлення пароля' })).toBeVisible()
  })

  it('navigates to the registration page', async () => {
    const user = renderLogin(vi.fn())
    await user.click(screen.getByRole('link', { name: 'Зареєструйтесь' }))
    expect(screen.getByRole('heading', { name: 'Реєстрація' })).toBeVisible()
  })
})

describe('Login API', () => {
  it('normalizes base URLs and posts the correct payload; sends remember without a role', async () => {
    const transport = vi.fn<LoginTransport>().mockResolvedValue(Response.json({ access: 'test-token' }))
    expect(loginUrl('http://localhost:8000/api/')).toBe('http://localhost:8000/api/auth/login/')
    expect(loginUrl('')).toBe('/api/auth/login/')
    const result = await login({ email: ' a@example.com ', password: ' password ' }, 'http://localhost:8000/api/', transport)
    expect(result.ok).toBe(true)
    expect(transport).toHaveBeenCalledWith('http://localhost:8000/api/auth/login/', expect.objectContaining({
      method: 'POST',
      credentials: 'include',
      body: JSON.stringify({ email: 'a@example.com', password: ' password ', remember: false }),
    }))
  })

  it('maps connection failures to unavailable', async () => {
    const transport = vi.fn<LoginTransport>().mockRejectedValue(new Error('Network error'))
    expect(await login({ email: 'a@example.com', password: 'DemoPass123!' }, '', transport)).toEqual({
      ok: false, reason: 'unavailable',
    })
  })
})
