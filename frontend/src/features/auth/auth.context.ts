import { createContext, useContext } from 'react'
import type { AuthUser } from './auth.session'
import type { AuthClient } from './auth.client'

export type AuthContextValue = {
  user: AuthUser | null
  accessToken: string | null
  isAuthenticated: boolean
  logoutFailed: boolean
  login: AuthClient['login']
  refresh: () => Promise<boolean>
  logout: () => Promise<boolean>
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
