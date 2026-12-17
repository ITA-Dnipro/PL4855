import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router'
import { login } from '../features/auth/login.api'
import type { LoginResult, LoginTransport } from '../features/auth/login.api'
import { mockLogin } from '../features/auth/login.mock'
import { authConfig } from '../features/auth/auth.config'
import { validateLogin } from '../features/auth/login.validation'
import type { LoginCredentials } from '../features/auth/login.validation'
import './Login.css'

type LoginPageProps = {
  transport?: LoginTransport
  authenticate?: (credentials: LoginCredentials, remember: boolean, signal: AbortSignal) => Promise<LoginResult>
  // Optional standalone completion callback.
  onAuthenticated?: (data: unknown, rememberMe: boolean) => void
}

type Field = keyof LoginCredentials
type Status = 'idle' | 'loading' | 'credentials' | 'locked' | 'unavailable' | 'success'

const serverErrors = {
  credentials: 'Електронна пошта чи пароль вказані некоректно',
  locked: 'Забагато спроб входу. Спробуйте пізніше.',
  unavailable: 'Не вдалося увійти. Спробуйте ще раз пізніше.',
}

export default function LoginPage({
  transport = authConfig.mock ? mockLogin : fetch,
  authenticate,
  onAuthenticated,
}: LoginPageProps) {
  const [credentials, setCredentials] = useState<LoginCredentials>({ email: '', password: '' })
  const [touched, setTouched] = useState<Partial<Record<Field, boolean>>>({})
  const [rememberMe, setRememberMe] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [status, setStatus] = useState<Status>('idle')
  const emailRef = useRef<HTMLInputElement>(null)
  const passwordRef = useRef<HTMLInputElement>(null)
  const requestRef = useRef<AbortController | null>(null)
  const errors = validateLogin(credentials)
  const emailError = touched.email ? errors.email : undefined
  const passwordError = touched.password ? errors.password : undefined
  const valid = !errors.email && !errors.password
  const loading = status === 'loading'
  const serverError = status === 'credentials' || status === 'locked' || status === 'unavailable'
    ? serverErrors[status] : undefined

  useEffect(() => () => requestRef.current?.abort(), [])

  function update(field: Field, value: string) {
    setCredentials((previous) => ({ ...previous, [field]: value }))
    setStatus('idle')
  }

  function touch(field: Field) {
    setTouched((previous) => ({ ...previous, [field]: true }))
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (requestRef.current) return

    setTouched({ email: true, password: true })
    if (!valid) {
      setStatus('idle')
      if (errors.email) emailRef.current?.focus()
      else passwordRef.current?.focus()
      return
    }

    const controller = new AbortController()
    requestRef.current = controller
    setStatus('loading')
    try {
      const result = authenticate
        ? await authenticate(credentials, rememberMe, controller.signal)
        : await login(credentials, authConfig.base, transport, controller.signal, rememberMe)
      if (controller.signal.aborted) return

      if (!result.ok) {
        setStatus(result.reason)
        return
      }

      setCredentials((previous) => ({ ...previous, password: '' }))
      setTouched({})
      setShowPassword(false)
      setStatus('success')
      onAuthenticated?.(result.data, rememberMe)
    } finally {
      if (requestRef.current === controller) requestRef.current = null
    }
  }

  return (
    <main className="login-page" lang="uk">
      <div className="login-page__content">
        <section className="login-page__card" aria-labelledby="login-heading">
          <h1 id="login-heading" className="login-page__title">Вхід на платформу</h1>

          <form noValidate onSubmit={handleSubmit} aria-busy={loading}>
            <div className="login-page__fields">
              <div className="login-page__field">
                <label htmlFor="login-email">Електронна пошта</label>
                <input
                  ref={emailRef}
                  id="login-email"
                  name="email"
                  type="email"
                  autoComplete="username"
                  placeholder="Введіть свою електронну пошту"
                  required
                  value={credentials.email}
                  onChange={(event) => update('email', event.target.value)}
                  onBlur={() => touch('email')}
                  disabled={loading}
                  aria-invalid={Boolean(emailError) || status === 'credentials'}
                  aria-describedby={emailError ? 'login-email-error' : status === 'credentials' ? 'login-server-error' : undefined}
                  className={emailError ? 'login-page__input--invalid' : touched.email && !errors.email && status !== 'credentials' ? 'login-page__input--valid' : ''}
                />
                {emailError && <p className="login-page__error" id="login-email-error" aria-live="polite">{emailError}</p>}
              </div>

              <div className="login-page__field">
                <label htmlFor="login-password">Пароль</label>
                <div className="login-page__password">
                  <input
                    ref={passwordRef}
                    id="login-password"
                    name="password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    placeholder="Введіть пароль"
                    required
                    value={credentials.password}
                    onChange={(event) => update('password', event.target.value)}
                    onBlur={() => touch('password')}
                    disabled={loading}
                    aria-invalid={Boolean(passwordError) || status === 'credentials'}
                    aria-describedby={passwordError ? 'login-password-error' : status === 'credentials' ? 'login-server-error' : undefined}
                    className={passwordError ? 'login-page__input--invalid' : touched.password && !errors.password ? 'login-page__input--valid' : ''}
                  />
                  <button
                    type="button"
                    className="login-page__visibility"
                    aria-label={showPassword ? 'Приховати пароль' : 'Показати пароль'}
                    aria-pressed={showPassword}
                    disabled={loading}
                    onClick={() => setShowPassword((previous) => !previous)}
                  >
                    <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z" />
                      <circle cx="12" cy="12" r="2.5" />
                      {!showPassword && <path d="m3 3 18 18" />}
                    </svg>
                  </button>
                </div>
                {passwordError && <p className="login-page__error" id="login-password-error" aria-live="polite">{passwordError}</p>}
                {serverError && <p role="alert" className="login-page__error" id="login-server-error">{serverError}</p>}
              </div>

              <div className="login-page__options">
                <label className="login-page__remember">
                  <input type="checkbox" name="rememberMe" checked={rememberMe} onChange={(event) => setRememberMe(event.target.checked)} disabled={loading} />
                  Запам’ятати мене
                </label>
                <Link to="/forgot-password">Забули пароль?</Link>
              </div>
            </div>

            <div className="login-page__actions">
              <button
                type="submit"
                className={`btn login-page__submit${!valid && !loading ? ' login-page__submit--idle' : ''}`}
                disabled={loading}
              >
                {loading && <span className="login-page__spinner" aria-hidden="true" />}
                {loading ? 'Вхід…' : 'Увійти'}
              </button>
              {status === 'success' && (
                <p className="login-page__success" role="status">
                  {transport === mockLogin ? 'Демонстраційний вхід успішний.' : 'Дані входу підтверджено.'}
                </p>
              )}
            </div>
          </form>
        </section>

        <p className="login-page__register">
          Вперше на нашому сайті? <Link to="/register">Зареєструйтесь</Link>
        </p>
      </div>
    </main>
  )
}
