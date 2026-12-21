import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from './auth.context'

export default function ProtectedRoute() {
  const { isAuthenticated } = useAuth()
  const { pathname, search, hash } = useLocation()

  return isAuthenticated
    ? <Outlet />
    : <Navigate to="/login" replace state={{ from: pathname + search + hash }} />
}
