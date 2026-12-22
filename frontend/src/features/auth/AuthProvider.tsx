import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { AuthContext } from './auth.context'
import type { AuthContextValue } from './auth.context'
import { createAuthClient } from './auth.client'
import type { AuthClient } from './auth.client'
import { parseLoginSession, parseRefreshSession, refreshDelay } from './auth.session'
import type { AuthSession } from './auth.session'

const defaultClient = createAuthClient()
const REQUEST_TIMEOUT_MS = 10_000
const MAX_TIMER_MS = 2_147_483_647

export default function AuthProvider({ children, client = defaultClient }: {
  children: ReactNode
  client?: AuthClient
}) {
  const [session, setSession] = useState<AuthSession | null>(null)
  const [logoutFailed, setLogoutFailed] = useState(false)
  const sessionRef = useRef<AuthSession | null>(null)
  const generation = useRef(0)
  const loginRequest = useRef<AbortController | null>(null)
  const flight = useRef<{ controller: AbortController; promise: Promise<boolean> } | null>(null)

  const replaceSession = useCallback((next: AuthSession | null) => {
    sessionRef.current = next
    setSession(next)
  }, [])

  const cancelPending = useCallback(() => {
    generation.current += 1
    loginRequest.current?.abort()
    loginRequest.current = null
    flight.current?.controller.abort()
    flight.current = null
  }, [])

  const clearSession = useCallback(() => {
    cancelPending()
    replaceSession(null)
  }, [cancelPending, replaceSession])

  useEffect(() => () => {
    cancelPending()
    sessionRef.current = null
  }, [cancelPending])

  const login = useCallback<AuthClient['login']>(async (credentials, remember, externalSignal) => {
    clearSession()
    setLogoutFailed(false)
    const version = generation.current
    const controller = new AbortController()
    loginRequest.current = controller
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)
    const signal = externalSignal ? AbortSignal.any([controller.signal, externalSignal]) : controller.signal

    try {
      const result = await client.login(credentials, remember, signal)
      if (signal.aborted || generation.current !== version) return { ok: false, reason: 'unavailable' }
      if (!result.ok) return result
      const next = parseLoginSession(result.data)
      if (!next) return { ok: false, reason: 'unavailable' }
      replaceSession(next)
      return result
    } catch {
      return { ok: false, reason: 'unavailable' }
    } finally {
      clearTimeout(timeout)
      if (loginRequest.current === controller) loginRequest.current = null
    }
  }, [clearSession, client, replaceSession])

  const refresh = useCallback((): Promise<boolean> => {
    const current = sessionRef.current
    if (!current) return Promise.resolve(false)
    if (current.expiresAt <= Date.now()) {
      clearSession()
      return Promise.resolve(false)
    }
    if (flight.current) return flight.current.promise

    const version = generation.current
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)
    const promise = Promise.resolve().then(async () => {
      try {
        const response = await client.refresh(current.refresh, controller.signal)
        if (controller.signal.aborted || generation.current !== version || sessionRef.current !== current) {
          // A timeout is an authentication failure, but never clear a newer login.
          if (generation.current === version && sessionRef.current === current) clearSession()
          return false
        }
        const next = parseRefreshSession(response, current)
        if (!next || current.expiresAt <= Date.now()) {
          clearSession()
          return false
        }
        replaceSession(next)
        return true
      } catch {
        if (generation.current === version) clearSession()
        return false
      } finally {
        clearTimeout(timeout)
        if (flight.current?.controller === controller) flight.current = null
      }
    })

    flight.current = { controller, promise }
    return promise
  }, [clearSession, client, replaceSession])

  useEffect(() => {
    if (!session) return
    const expiresAt = session.expiresAt
    let expiryTimer: ReturnType<typeof setTimeout>
    let refreshTimer: ReturnType<typeof setTimeout>

    function expire() {
      if (sessionRef.current !== session) return
      if (Date.now() >= expiresAt) clearSession()
      else expiryTimer = setTimeout(expire, Math.min(MAX_TIMER_MS, expiresAt - Date.now()))
    }

    function renew() {
      if (sessionRef.current !== session) return
      const delay = refreshDelay(expiresAt)
      if (delay > MAX_TIMER_MS) refreshTimer = setTimeout(renew, MAX_TIMER_MS)
      else void refresh()
    }

    refreshTimer = setTimeout(renew, Math.min(MAX_TIMER_MS, refreshDelay(expiresAt)))
    expiryTimer = setTimeout(expire, Math.min(MAX_TIMER_MS, Math.max(0, expiresAt - Date.now())))

    function checkOnResume() {
      if (sessionRef.current !== session) return
      if (Date.now() >= expiresAt) clearSession()
      else if (expiresAt - Date.now() <= 30_000) void refresh()
    }
    window.addEventListener('focus', checkOnResume)
    document.addEventListener('visibilitychange', checkOnResume)

    return () => {
      window.removeEventListener('focus', checkOnResume)
      document.removeEventListener('visibilitychange', checkOnResume)
      clearTimeout(refreshTimer)
      clearTimeout(expiryTimer)
    }
  }, [session, refresh, clearSession])

  const logout = useCallback(async () => {
    const current = sessionRef.current
    clearSession()
    setLogoutFailed(false)
    const version = generation.current
    if (!current) return true
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)
    try {
      await client.logout(current.refresh, controller.signal)
      const revoked = !controller.signal.aborted
      if (!revoked && generation.current === version) setLogoutFailed(true)
      return revoked
    } catch {
      // Local logout succeeds even if server revocation fails.
      if (generation.current === version) setLogoutFailed(true)
      return false
    } finally {
      clearTimeout(timeout)
    }
  }, [clearSession, client])

  const value = useMemo<AuthContextValue>(() => ({
    user: session?.user ?? null,
    accessToken: session?.access ?? null,
    isAuthenticated: session !== null,
    logoutFailed,
    login,
    refresh,
    logout,
  }), [session, logoutFailed, login, refresh, logout])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
