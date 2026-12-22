export type AuthUser = {
  id: number | string
  email: string
  role: string
}

export type AuthSession = {
  access: string
  refresh: string
  user: AuthUser
  expiresAt: number
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isToken(value: unknown): value is string {
  return typeof value === 'string' && value.length > 0 && value.trim() === value
}

// Decode exp only to schedule renewal. JWT signature verification belongs to the API.
export function accessExpiry(token: string): number | null {
  try {
    const parts = token.split('.')
    if (parts.length !== 3 || parts.some((part) => !part)) return null
    const payload: unknown = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/')))
    if (!isRecord(payload) || typeof payload.exp !== 'number') return null
    const expiresAt = payload.exp * 1000
    return Number.isFinite(expiresAt) && expiresAt > Date.now() ? expiresAt : null
  } catch {
    return null
  }
}

export function parseLoginSession(data: unknown): AuthSession | null {
  if (!isRecord(data) || !isToken(data.access) || !isToken(data.refresh) || !isRecord(data.user)) return null
  const { id, email, role } = data.user
  if ((typeof id !== 'number' && typeof id !== 'string') || typeof email !== 'string' || typeof role !== 'string') return null
  if (!email || !role || id === '') return null
  const expiresAt = accessExpiry(data.access)
  if (expiresAt === null) return null
  return { access: data.access, refresh: data.refresh, user: { id, email, role }, expiresAt }
}

export function parseRefreshSession(data: unknown, previous: AuthSession): AuthSession | null {
  if (!isRecord(data) || !isToken(data.access)) return null
  const expiresAt = accessExpiry(data.access)
  if (expiresAt === null || expiresAt <= Date.now() + 1000) return null
  if ('refresh' in data && !isToken(data.refresh)) return null
  return {
    ...previous,
    access: data.access,
    refresh: isToken(data.refresh) ? data.refresh : previous.refresh,
    expiresAt,
  }
}

// Refresh up to 30 seconds early, but not immediately for short-lived demo tokens.
export function refreshDelay(expiresAt: number): number {
  const remaining = Math.max(0, expiresAt - Date.now())
  return Math.max(0, remaining - Math.min(30_000, Math.max(1000, Math.floor(remaining / 5))))
}
