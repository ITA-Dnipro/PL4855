import { authConfig } from './auth.config'

const REQUEST_TIMEOUT_MS = 10_000

export type PasswordResetResult = 'sent' | 'invalid' | 'limited' | 'error'

export type PasswordConfirmResult =
  | { status: 'saved' | 'invalidLink' | 'limited' | 'error' }
  | { status: 'weakPassword'; message: string }

type PasswordConfirmData = {
  uid: string
  token: string
  password: string
}

function post(path: string, data: object): Promise<Response> {
  const base = authConfig.base.trim().replace(/\/+$/, '').replace(/\/api$/, '')
  return fetch(`${base}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  })
}

export async function requestPasswordReset(email: string): Promise<PasswordResetResult> {
  try {
    const response = await post('/api/auth/password-reset/', { email })
    if (response.status === 400) return 'invalid'
    if (response.status === 429) return 'limited'
    return response.ok ? 'sent' : 'error'
  } catch {
    return 'error'
  }
}

export async function confirmPasswordReset(data: PasswordConfirmData): Promise<PasswordConfirmResult> {
  try {
    const response = await post('/api/auth/password-reset/confirm/', data)
    if (response.status === 400) {
      const errors = await response.json()
      return Array.isArray(errors.password)
        ? { status: 'weakPassword', message: errors.password.join(' ') }
        : { status: 'invalidLink' }
    }
    if (response.status === 429) return { status: 'limited' }
    return { status: response.ok ? 'saved' : 'error' }
  } catch {
    return { status: 'error' }
  }
}
