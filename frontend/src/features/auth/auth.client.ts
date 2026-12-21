import { login, loginUrl } from './login.api'
import type { LoginResult, LoginTransport } from './login.api'
import type { LoginCredentials } from './login.validation'
import { authConfig } from './auth.config'
import { mockAuthTransport } from './login.mock'

export type AuthClient = {
  login: (credentials: LoginCredentials, remember: boolean, signal?: AbortSignal) => Promise<LoginResult>
  refresh: (refresh: string, signal?: AbortSignal) => Promise<unknown>
  logout: (refresh: string, signal?: AbortSignal) => Promise<void>
}

export function createAuthClient(
  base = authConfig.base,
  transport: LoginTransport = authConfig.mock ? mockAuthTransport : fetch,
): AuthClient {
  async function tokenRequest(action: 'refresh' | 'logout', token: string, signal?: AbortSignal) {
    const response = await transport(loginUrl(base).replace(/login\/$/, `${action}/`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ refresh: token }),
      signal,
    })
    if (!response.ok) throw new Error('Authentication request failed')
    return response
  }

  return {
    login: (credentials, remember, signal) => login(credentials, base, transport, signal, remember),
    async refresh(token, signal) {
      return (await tokenRequest('refresh', token, signal)).json()
    },
    async logout(token, signal) {
      await tokenRequest('logout', token, signal)
    },
  }
}
