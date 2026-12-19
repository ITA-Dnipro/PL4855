import type { LoginCredentials } from './login.validation'

export type LoginTransport = (url: string, init: RequestInit) => Promise<Response>

export type LoginResult =
  | { ok: true; data: unknown }
  | { ok: false; reason: 'credentials' | 'locked' | 'unavailable' }

export function loginUrl(base: string): string {
  const root = base.trim().replace(/\/+$/, '').replace(/\/api$/, '')
  return `${root}/api/auth/login/`
}

export async function login(
  credentials: LoginCredentials,
  base: string,
  transport: LoginTransport = fetch,
  signal?: AbortSignal,
  remember = false,
): Promise<LoginResult> {
  try {
    const response = await transport(loginUrl(base), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      credentials: 'include',
      body: JSON.stringify({
        email: credentials.email.trim(),
        password: credentials.password,
        remember,
      }),
      signal,
    })

    if (response.status === 401) return { ok: false, reason: 'credentials' }
    if (response.status === 429 || response.status === 423) {
      return { ok: false, reason: 'locked' }
    }
    if (!response.ok) return { ok: false, reason: 'unavailable' }

    // The AuthProvider validates and owns this response. Never log credentials or tokens.
    return { ok: true, data: await response.json() }
  } catch {
    return { ok: false, reason: 'unavailable' }
  }
}
