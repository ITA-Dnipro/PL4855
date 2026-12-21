import type { LoginTransport } from './login.api'
import type { LoginCredentials } from './login.validation'

export const mockLogin: LoginTransport = async (url, init) => {
  if (!url.endsWith('/api/auth/login/') || init.method !== 'POST') {
    return new Response(null, { status: 405 })
  }

  await new Promise<void>((resolve, reject) => {
    if (init.signal?.aborted) {
      reject(new DOMException('Request aborted', 'AbortError'))
      return
    }

    function onAbort() {
      clearTimeout(timer)
      reject(new DOMException('Request aborted', 'AbortError'))
    }

    const timer = setTimeout(() => {
      init.signal?.removeEventListener('abort', onAbort)
      resolve()
    }, 450)
    init.signal?.addEventListener('abort', onAbort, { once: true })
  })

  const { email, password } = JSON.parse(String(init.body)) as LoginCredentials
  const normalizedEmail = email.toLowerCase()

  if (normalizedEmail === 'locked@example.com') return new Response(null, { status: 429 })
  if (normalizedEmail === 'error@example.com') return new Response(null, { status: 503 })

  const role = normalizedEmail === 'startup@example.com' ? 'startup'
    : normalizedEmail === 'investor@example.com' ? 'investor' : null

  if (!role || password !== 'DemoPass123!') {
    return new Response(null, { status: 401 })
  }

  // No real account, session or tokens are created in mock mode.
  return Response.json({ user: { email: normalizedEmail, role }, mock: true })
}
