import '@testing-library/jest-dom/vitest'
import { act, cleanup, render, renderHook, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import type { ReactNode } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import AuthProvider from '../src/features/auth/AuthProvider'
import AuthLoginPage from '../src/features/auth/AuthLoginPage'
import AuthActions from '../src/features/auth/AuthActions'
import ProtectedRoute from '../src/features/auth/ProtectedRoute'
import { useAuth } from '../src/features/auth/auth.context'
import { createAuthClient } from '../src/features/auth/auth.client'
import type { AuthClient } from '../src/features/auth/auth.client'
import type { LoginTransport } from '../src/features/auth/login.api'
import { mockAuthTransport } from '../src/features/auth/login.mock'
import { accessExpiry } from '../src/features/auth/auth.session'
import { safeReturnTo } from '../src/features/auth/returnTo'

const credentials = { email: 'startup@example.com', password: 'DemoPass123!' }
const user = { id: 1, email: credentials.email, role: 'startup' }
function access(seconds = 100) {
  const payload = btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + seconds }))
    .replace(/=/g, '').replace(/\+/g, '-').replace(/\//g, '_')
  return `header.${payload}.test-only`
}
function mockClient() {
  return {
    login: vi.fn<AuthClient['login']>().mockImplementation(async () => ({
      ok: true,
      data: { user, access: access(), refresh: 'refresh-token' },
    })),
    refresh: vi.fn<AuthClient['refresh']>().mockImplementation(async () => ({ access: access() })),
    logout: vi.fn<AuthClient['logout']>().mockResolvedValue(undefined),
  }
}
function renderAuth(client: AuthClient) {
  return renderHook(() => useAuth(), {
    wrapper: ({ children }: { children: ReactNode }) => <AuthProvider client={client}>{children}</AuthProvider>,
  })
}
function renderRoutes(client: AuthClient, path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider client={client}>
        <Routes>
          <Route path="/" element={<><h1>Головна</h1><AuthActions /></>} />
          <Route path="/login" element={<AuthLoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route path="/dashboard" element={<><h1>Мій профіль</h1><AuthActions /></>} />
            <Route path="/messages" element={<h1>Повідомлення</h1>} />
          </Route>
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

async function performLogin() {
  const ui = userEvent.setup()
  await ui.type(screen.getByLabelText('Електронна пошта'), credentials.email)
  await ui.type(screen.getByLabelText('Пароль', { exact: true }), credentials.password)
  await ui.click(screen.getByRole('checkbox', { name: 'Запам’ятати мене' }))
  await ui.click(screen.getByRole('button', { name: 'Увійти' }))
  return ui
}

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('AuthProvider', () => {
  it('starts logged out and stores the validated session in memory only', async () => {
    const storage = vi.spyOn(Storage.prototype, 'setItem')
    const client = mockClient()
    const { result } = renderAuth(client)
    expect(result.current.isAuthenticated).toBe(false)
    await act(async () => { await result.current.login(credentials, true) })
    expect(result.current.isAuthenticated).toBe(true)
    expect(result.current.user).toEqual(user)
    expect(result.current.accessToken).toBeTruthy()
    expect(client.login).toHaveBeenCalledWith(credentials, true, expect.any(AbortSignal))
    expect(storage).not.toHaveBeenCalled()
  })

  it('rejects a malformed login response', async () => {
    const client = mockClient()
    client.login.mockResolvedValue({ ok: true, data: { access: 'invalid' } })
    const { result } = renderAuth(client)
    await act(async () => {
      expect(await result.current.login(credentials, false)).toEqual({ ok: false, reason: 'unavailable' })
    })
    expect(result.current.isAuthenticated).toBe(false)
  })

  it('automatically refreshes before access expiry (fake timers)', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-17T12:00:00Z'))
    const client = mockClient()
    const { result } = renderAuth(client)
    await act(async () => { await result.current.login(credentials, false) })
    const old = result.current.accessToken
    await act(async () => { await vi.advanceTimersByTimeAsync(79_000) })
    expect(client.refresh).not.toHaveBeenCalled()
    await act(async () => { await vi.advanceTimersByTimeAsync(1_000) })
    expect(client.refresh).toHaveBeenCalledTimes(1)
    expect(client.refresh).toHaveBeenCalledWith('refresh-token', expect.any(AbortSignal))
    expect(result.current.accessToken).not.toEqual(old)
    expect(result.current.isAuthenticated).toBe(true)
    await act(async () => { await vi.advanceTimersByTimeAsync(21_000) })
    expect(result.current.isAuthenticated).toBe(true)
  })

  it('logs out automatically on invalid refresh', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-17T12:00:00Z'))
    const client = mockClient()
    client.refresh.mockRejectedValue(new Error('401'))
    const { result } = renderAuth(client)
    await act(async () => { await result.current.login(credentials, false) })
    await act(async () => { await vi.advanceTimersByTimeAsync(80_000) })
    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.accessToken).toBeNull()
    expect(result.current.user).toBeNull()
  })

  it('clears an expired session even if refresh never resolves', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-17T12:00:00Z'))
    const client = mockClient()
    client.refresh.mockImplementation(() => new Promise(() => {}))
    const { result } = renderAuth(client)
    await act(async () => { await result.current.login(credentials, false) })
    await act(async () => { await vi.advanceTimersByTimeAsync(100_000) })
    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.accessToken).toBeNull()
  })

  it('deduplicates concurrent refreshes and supports refresh token rotation', async () => {
    const client = mockClient()
    client.refresh.mockResolvedValue({ access: access(120), refresh: 'rotated-token' })
    const { result } = renderAuth(client)
    await act(async () => { await result.current.login(credentials, true) })
    await act(async () => {
      const first = result.current.refresh()
      const second = result.current.refresh()
      expect(first).toBe(second)
      expect(await first).toBe(true)
    })
    expect(client.refresh).toHaveBeenCalledTimes(1)
    await act(async () => { expect(await result.current.logout()).toBe(true) })
    expect(client.logout).toHaveBeenCalledWith('rotated-token', expect.any(AbortSignal))
    expect(result.current.isAuthenticated).toBe(false)
  })

  it('never restores a session after logout when an old refresh resolves', async () => {
    const client = mockClient()
    let resolveRefresh!: (value: unknown) => void
    client.refresh.mockImplementation(() => new Promise((resolve) => { resolveRefresh = resolve }))
    const { result } = renderAuth(client)
    await act(async () => { await result.current.login(credentials, false) })
    let pending!: Promise<boolean>
    await act(async () => { pending = result.current.refresh(); await Promise.resolve() })
    await act(async () => { await result.current.logout() })
    await act(async () => { resolveRefresh({ access: access(120) }); await pending })
    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.accessToken).toBeNull()
  })

  it('never restores a session after logout when the login request resolves late', async () => {
    const client = mockClient()
    let complete!: (result: Awaited<ReturnType<AuthClient['login']>>) => void
    client.login.mockImplementation(() => new Promise((resolve) => { complete = resolve }))
    const { result } = renderAuth(client)
    let pending!: ReturnType<AuthClient['login']>
    await act(async () => { pending = result.current.login(credentials, false); await Promise.resolve() })
    await act(async () => { await result.current.logout() })
    await act(async () => {
      complete({ ok: true, data: { user, access: access(), refresh: 'refresh-token' } })
      await pending
    })
    expect(result.current.isAuthenticated).toBe(false)
  })

  it('clears local auth on server logout failure and exposes the failure', async () => {
    const client = mockClient()
    client.logout.mockRejectedValue(new Error('503'))
    const { result } = renderAuth(client)
    await act(async () => { await result.current.login(credentials, false) })
    await act(async () => { expect(await result.current.logout()).toBe(false) })
    expect(result.current.isAuthenticated).toBe(false)
    expect(result.current.logoutFailed).toBe(true)
  })
})

describe('Protected routes and login integration', () => {
  it('redirects a logged-out visitor and returns to the requested protected route after login', async () => {
    renderRoutes(mockClient(), '/dashboard?tab=profile#details')
    expect(screen.getByRole('heading', { name: 'Вхід на платформу' })).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'Мій профіль' })).not.toBeInTheDocument()
    const ui = await performLogin()
    expect(await screen.findByRole('heading', { name: 'Мій профіль' })).toBeVisible()
    await ui.click(screen.getByRole('button', { name: 'Вийти' }))
    expect(await screen.findByRole('heading', { name: 'Вхід на платформу' })).toBeVisible()
  })

  it('navigates to home after a normal login', async () => {
    const client = mockClient()
    renderRoutes(client, '/login')
    await performLogin()
    expect(await screen.findByRole('heading', { name: 'Головна' })).toBeVisible()
    expect(client.login).toHaveBeenCalledWith(credentials, true, expect.any(AbortSignal))
  })

  it('guards messages as well as dashboard', () => {
    renderRoutes(mockClient(), '/messages')
    expect(screen.getByRole('heading', { name: 'Вхід на платформу' })).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'Повідомлення' })).not.toBeInTheDocument()
  })
})

describe('Auth API and safe redirects', () => {
  it('sends remember on login and the refresh token to refresh and logout endpoints', async () => {
    const transport = vi.fn<LoginTransport>()
      .mockResolvedValueOnce(Response.json({ user, access: access(), refresh: 'refresh-token' }))
      .mockResolvedValueOnce(Response.json({ access: access(120) }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
    const client = createAuthClient('http://example.test/api/', transport)
    await client.login(credentials, true)
    await client.refresh('refresh-token')
    await client.logout('refresh-token')
    expect(transport.mock.calls.map(([url, init]) => [url, JSON.parse(String(init.body))])).toEqual([
      ['http://example.test/api/auth/login/', { ...credentials, remember: true }],
      ['http://example.test/api/auth/refresh/', { refresh: 'refresh-token' }],
      ['http://example.test/api/auth/logout/', { refresh: 'refresh-token' }],
    ])
  })

  it.each(['startup', 'investor'])('mock logout revokes the %s demo refresh token', async (role) => {
    const client = createAuthClient('', mockAuthTransport)
    const result = await client.login({ ...credentials, email: `${role}@example.com` }, false)
    expect(result.ok).toBe(true)
    if (!result.ok) throw new Error('Mock login failed')
    const payload = result.data as { refresh: string; user: { role: string } }
    expect(payload.user.role).toBe(role)
    expect(await client.refresh(payload.refresh)).toHaveProperty('access')
    await client.logout(payload.refresh)
    await expect(client.refresh(payload.refresh)).rejects.toThrow()
  })

  it('rejects expired or malformed access tokens', () => {
    expect(accessExpiry('bad-token')).toBeNull()
    expect(accessExpiry(access(-10))).toBeNull()
    expect(accessExpiry(access(100))).toBeGreaterThan(Date.now())
  })

  it.each(['//evil.example', '/\\evil.example', 'https://evil.example', '/login', '/a/../login', '/a/..//evil.example', '/%2Fevil.example', '/%5Cevil.example'])(
    'rejects unsafe return location %s', (from) => expect(safeReturnTo({ from })).toBe('/'),
  )
  it('preserves a safe internal return URL', () => {
    expect(safeReturnTo({ from: '/dashboard?tab=profile#details' })).toBe('/dashboard?tab=profile#details')
  })
})
