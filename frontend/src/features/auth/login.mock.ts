import type { LoginTransport } from './login.api'
import type { LoginCredentials } from './login.validation'
import type { AuthUser } from './auth.session'

const sessions = new Map<string, { user: AuthUser; expiresAt: number }>()
const ACCESS_TTL_SECONDS = 60

function demoAccess(user: AuthUser): string {
  // Intentionally NOT a signed JWT. Demo tokens must never authenticate on a real server.
  const encode = (value: unknown) => btoa(JSON.stringify(value)).replace(/=/g, '').replace(/\+/g, '-').replace(/\//g, '_')
  return `${encode({ alg: 'DEMO', typ: 'JWT' })}.${encode({ sub: user.id, exp: Math.floor(Date.now() / 1000) + ACCESS_TTL_SECONDS })}.demo-only`
}

function delay(signal?: AbortSignal | null) {
  return new Promise<void>((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException('Request aborted', 'AbortError'))
      return
    }

    function onAbort() {
      clearTimeout(timer)
      reject(new DOMException('Request aborted', 'AbortError'))
    }

    const timer = setTimeout(() => {
      signal?.removeEventListener('abort', onAbort)
      resolve()
    }, 450)
    signal?.addEventListener('abort', onAbort, { once: true })
  })
}

export const mockLogin: LoginTransport = async (url, init) => {
  if (!url.endsWith('/api/auth/login/') || init.method !== 'POST') {
    return new Response(null, { status: 405 })
  }
  await delay(init.signal)

  const { email, password, remember } = JSON.parse(String(init.body)) as LoginCredentials & { remember?: boolean }
  const normalizedEmail = email.toLowerCase()
  if (normalizedEmail === 'locked@example.com') return new Response(null, { status: 429 })
  if (normalizedEmail === 'error@example.com') return new Response(null, { status: 503 })

  const role = normalizedEmail === 'startup@example.com' ? 'startup'
    : normalizedEmail === 'investor@example.com' ? 'investor' : null

  if (!role || password !== 'DemoPass123!') return new Response(null, { status: 401 })

  // Mock refresh sessions exist in memory only; prune expired entries.
  for (const [key, session] of sessions) {
    if (session.expiresAt <= Date.now()) sessions.delete(key)
  }
  const user = { id: role === 'startup' ? 1 : 2, email: normalizedEmail, role }
  const refresh = `demo-refresh-${crypto.randomUUID()}`
  sessions.set(refresh, { user, expiresAt: Date.now() + (remember ? 60 : 15) * 60_000 })
  return Response.json({ user, access: demoAccess(user), refresh, mock: true })
}

export const mockAuthTransport: LoginTransport = async (url, init) => {
  if (url.endsWith('/api/auth/login/')) return mockLogin(url, init)
  if (init.method !== 'POST') return new Response(null, { status: 405 })
  await delay(init.signal)
  const { refresh } = JSON.parse(String(init.body)) as { refresh?: string }
  if (!refresh) return new Response(null, { status: 401 })
  const session = sessions.get(refresh)
  if (!session || session.expiresAt <= Date.now()) {
    sessions.delete(refresh)
    return new Response(null, { status: 401 })
  }
  if (url.endsWith('/api/auth/refresh/')) return Response.json({ access: demoAccess(session.user) })
  if (url.endsWith('/api/auth/logout/')) {
    sessions.delete(refresh)
    return new Response(null, { status: 204 })
  }
  return new Response(null, { status: 404 })
}
