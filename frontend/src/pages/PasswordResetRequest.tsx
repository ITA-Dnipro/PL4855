import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router'
import { validateEmail } from '../features/auth/login.validation'
import { requestPasswordReset } from '../features/auth/passwordReset.api'
import type { PasswordResetResult } from '../features/auth/passwordReset.api'
import './Login.css'

type Status = 'idle' | 'loading' | PasswordResetResult

export default function PasswordResetRequest() {
  const [email, setEmail] = useState('')
  const [emailError, setEmailError] = useState<string>()
  const [status, setStatus] = useState<Status>('idle')
  const emailRef = useRef<HTMLInputElement>(null)
  const loading = status === 'loading'

  function handleChange(value: string) {
    setEmail(value)
    setEmailError(undefined)
    setStatus('idle')
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const error = validateEmail(email)
    setEmailError(error)
    if (error) {
      setStatus('idle')
      emailRef.current?.focus()
      return
    }

    setStatus('loading')
    const result = await requestPasswordReset(email.trim())
    setStatus(result)
    if (result === 'invalid') setEmailError('Перевірте адресу електронної пошти')
  }

  return (
    <main className="login-page" lang="uk">
      <div className="login-page__content">
        <section className="login-page__card" aria-labelledby="reset-heading">
          <h1 id="reset-heading" className="login-page__title">Відновлення пароля</h1>

          <form noValidate onSubmit={handleSubmit} aria-busy={loading}>
            <div className="login-page__fields">
              <p>Введіть електронну адресу, вказану при реєстрації. Ми надішлемо на неї посилання для зміни пароля.</p>

              <div className="login-page__field">
                <label htmlFor="reset-email">Електронна пошта</label>
                <input
                  ref={emailRef}
                  id="reset-email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="Введіть свою електронну пошту"
                  required
                  value={email}
                  onChange={(event) => handleChange(event.target.value)}
                  disabled={loading}
                  aria-invalid={Boolean(emailError)}
                  aria-describedby={emailError ? 'reset-email-error' : undefined}
                  className={emailError ? 'login-page__input--invalid' : ''}
                />
                <div aria-live="polite">
                  {emailError && <p className="login-page__error" id="reset-email-error">{emailError}</p>}
                  {status === 'limited' && <p className="login-page__error">Забагато спроб. Спробуйте пізніше.</p>}
                  {status === 'error' && <p className="login-page__error">Не вдалося надіслати запит. Спробуйте ще раз пізніше.</p>}
                  {status === 'sent' && (
                    <p className="login-page__success">
                      Якщо ця адреса зареєстрована, ми надіслали на неї лист із посиланням. Перевірте пошту.
                    </p>
                  )}
                </div>
              </div>
            </div>

            <div className="login-page__actions">
              <button type="submit" className="btn login-page__submit" disabled={loading}>
                {loading && <span className="login-page__spinner" aria-hidden="true" />}
                {loading ? 'Надсилаємо…' : 'Надіслати'}
              </button>
            </div>
          </form>
        </section>

        <p className="login-page__register">
          Згадали пароль? <Link to="/login">Увійдіть</Link>
        </p>
      </div>
    </main>
  )
}
