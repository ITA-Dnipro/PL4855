import { Link } from 'react-router'
import { useAuth } from './auth.context'
import './AuthActions.css'

export default function AuthActions() {
  const { isAuthenticated, user, logout, logoutFailed } = useAuth()

  return (
    <nav className="auth-actions" aria-label="Обліковий запис">
      {isAuthenticated ? (
        <>
          <span className="auth-actions__email">{user?.email}</span>

          <Link to="/dashboard">Мій профіль</Link>
          <Link to="/messages">Повідомлення</Link>

          <button
            type="button"
            className="btn"
            onClick={() => {
              void logout()
            }}
          >
            Вийти
          </button>
        </>
      ) : (
        <>
          <Link to="/login">Увійти</Link>

          <Link className="btn" to="/register">
            Зареєструватися
          </Link>

          {logoutFailed && (
            <span role="status">
              Ви вийшли локально, але не вдалося відкликати сесію на сервері.
            </span>
          )}
        </>
      )}
    </nav>
  )
}
