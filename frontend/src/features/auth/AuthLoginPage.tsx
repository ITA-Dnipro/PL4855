import { Navigate, useLocation } from 'react-router'
import LoginPage from '../../pages/Login'
import { useAuth } from './auth.context'
import { safeReturnTo } from './returnTo'

export default function AuthLoginPage() {
  const auth = useAuth()
  const location = useLocation()
  if (auth.isAuthenticated) return <Navigate to={safeReturnTo(location.state)} replace />
  return (
    <>
      {auth.logoutFailed && <p role="status">Ви вийшли локально, але не вдалося відкликати сесію на сервері.</p>}
      <LoginPage authenticate={auth.login} />
    </>
  )
}
