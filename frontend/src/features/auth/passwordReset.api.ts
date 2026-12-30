import { authConfig } from './auth.config'

const REQUEST_TIMEOUT_MS = 10_000

export type PasswordResetResult = 'sent' | 'invalid' | 'limited' | 'error'

export async function requestPasswordReset(email: string): Promise<PasswordResetResult> {
  const base = authConfig.base.trim().replace(/\/+$/, '').replace(/\/api$/, '')
  try {
    const response = await fetch(`${base}/api/auth/password-reset/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    })
    if (response.status === 400) return 'invalid'
    if (response.status === 429) return 'limited'
    return response.ok ? 'sent' : 'error'
  } catch {
    return 'error'
  }
}
