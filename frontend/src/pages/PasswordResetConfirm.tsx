import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation } from 'react-router'
import { confirmPasswordReset } from '../features/auth/passwordReset.api'
import { parseResetLink, validateNewPassword } from '../features/auth/passwordReset.validation'
import type { NewPasswordErrors, NewPasswordForm } from '../features/auth/passwordReset.validation'
import './Login.css'

type Status = 'idle' | 'loading' | 'saved' | 'weakPassword' | 'invalidLink' | 'limited' | 'error'

type PasswordFieldProps = {
  name: 'password' | 'repeat'
  label: string
  hint?: string
  value: string
  error?: string
  disabled: boolean
  onChange: (value: string) => void
}

function PasswordField({ name, label, hint, value, error, disabled, onChange }: PasswordFieldProps) {
  const [visible, setVisible] = useState(false)
  const id = `new-${name}`
  const descriptions = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ')

  return (
    <div className="login-page__field">
      <label htmlFor={id}>{label}</label>
      {hint && <small id={`${id}-hint`}>{hint}</small>}
      <div className="login-page__password">
        <input
          id={id}
          name={name}
          type={visible ? 'text' : 'password'}
          autoComplete="new-password"
          required
          value={value}
          onChange={(event) => onChange(event.target.value)}
          disabled={disabled}
          aria-invalid={Boolean(error)}
          aria-describedby={descriptions || undefined}
          className={error ? 'login-page__input--invalid' : ''}
        />
        <button
          type="button"
          className="login-page__visibility"
          aria-label={`${visible ? 'Приховати' : 'Показати'}: ${label}`}
          aria-pressed={visible}
          disabled={disabled}
          onClick={() => setVisible(!visible)}
        >
          <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z" />
            <circle cx="12" cy="12" r="2.5" />
            {!visible && <path d="m3 3 18 18" />}
          </svg>
        </button>
      </div>
      <div aria-live="polite">
        {error && <p className="login-page__error" id={`${id}-error`}>{error}</p>}
      </div>
    </div>
  )
}

type ResultCardProps = {
  title: string
  text: string
  linkTo: string
  linkText: string
}

function ResultCard({ title, text, linkTo, linkText }: ResultCardProps) {
  const headingRef = useRef<HTMLHeadingElement>(null)

  useEffect(() => {
    headingRef.current?.focus()
  }, [])

  return (
    <main className="login-page" lang="uk">
      <div className="login-page__content">
        <section className="login-page__card" aria-labelledby="confirm-heading">
          <h1
            ref={headingRef}
            id="confirm-heading"
            className="login-page__title"
            tabIndex={-1}
            aria-describedby="confirm-result"
          >
            {title}
          </h1>
          <div className="login-page__fields">
            <p id="confirm-result">{text}</p>
          </div>
          <div className="login-page__actions">
            <Link to={linkTo} className="btn login-page__submit">{linkText}</Link>
          </div>
        </section>
      </div>
    </main>
  )
}

export default function PasswordResetConfirm() {
  const location = useLocation()
  const [form, setForm] = useState<NewPasswordForm>({ link: '', password: '', repeat: '' })
  const [errors, setErrors] = useState<NewPasswordErrors>({})
  const [status, setStatus] = useState<Status>('idle')
  const formRef = useRef<HTMLFormElement>(null)
  const loading = status === 'loading'
  const urlParams = parseResetLink(location.search) ?? parseResetLink(location.hash)

  useEffect(() => {
    if (status === 'weakPassword') {
      formRef.current?.querySelector<HTMLInputElement>('[name="password"]')?.focus()
    }
  }, [status])

  function update(field: keyof NewPasswordForm, value: string) {
    setForm((previous) => ({ ...previous, [field]: value }))
    setErrors((previous) => ({ ...previous, [field]: undefined }))
    setStatus('idle')
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const params = urlParams ?? parseResetLink(form.link)
    const newErrors = validateNewPassword(form)
    if (!params) newErrors.link = 'Вставте повне посилання з листа'
    setErrors(newErrors)

    const firstError = (['link', 'password', 'repeat'] as const).find((field) => newErrors[field])
    if (!params || firstError) {
      setStatus('idle')
      event.currentTarget.querySelector<HTMLInputElement>(`[name="${firstError}"]`)?.focus()
      return
    }

    setStatus('loading')
    const result = await confirmPasswordReset({ ...params, password: form.password })
    if (result.status === 'weakPassword') {
      setErrors({ password: result.message })
    }
    setStatus(result.status)
  }

  if (status === 'saved') {
    return (
      <ResultCard
        title="Пароль збережено"
        text="Ваш новий пароль успішно збережено"
        linkTo="/login"
        linkText="Повернутися до входу"
      />
    )
  }

  if (status === 'invalidLink') {
    return (
      <ResultCard
        title="Посилання не діє"
        text="Посилання неправильне, застаріле або вже використане. Замовте новий лист для зміни пароля."
        linkTo="/forgot-password"
        linkText="Надіслати лист ще раз"
      />
    )
  }

  return (
    <main className="login-page" lang="uk">
      <div className="login-page__content">
        <section className="login-page__card" aria-labelledby="confirm-heading">
          <h1 id="confirm-heading" className="login-page__title">Відновлення пароля</h1>

          <form ref={formRef} noValidate onSubmit={handleSubmit} aria-busy={loading}>
            <div className="login-page__fields">
              {!urlParams && (
                <div className="login-page__field">
                  <label htmlFor="reset-link">Посилання з листа</label>
                  <input
                    id="reset-link"
                    name="link"
                    type="text"
                    autoComplete="off"
                    placeholder="Вставте посилання з листа"
                    required
                    value={form.link}
                    onChange={(event) => update('link', event.target.value)}
                    disabled={loading}
                    aria-invalid={Boolean(errors.link)}
                    aria-describedby={errors.link ? 'reset-link-error' : undefined}
                    className={errors.link ? 'login-page__input--invalid' : ''}
                  />
                  <div aria-live="polite">
                    {errors.link && <p className="login-page__error" id="reset-link-error">{errors.link}</p>}
                  </div>
                </div>
              )}

              <PasswordField
                name="password"
                label="Новий пароль"
                hint="Пароль повинен мати 8+ символів, містити велику, малу літеру (A-Z, a-z) та цифру (0-9)."
                value={form.password}
                error={errors.password}
                disabled={loading}
                onChange={(value) => update('password', value)}
              />
              <PasswordField
                name="repeat"
                label="Повторіть новий пароль"
                value={form.repeat}
                error={errors.repeat}
                disabled={loading}
                onChange={(value) => update('repeat', value)}
              />
            </div>

            <div className="login-page__actions">
              <button type="submit" className="btn login-page__submit" disabled={loading}>
                {loading && <span className="login-page__spinner" aria-hidden="true" />}
                {loading ? 'Зберігаємо…' : 'Зберегти пароль'}
              </button>
              <div aria-live="polite">
                {status === 'limited' && <p className="login-page__error">Забагато спроб. Спробуйте пізніше.</p>}
                {status === 'error' && <p className="login-page__error">Не вдалося зберегти пароль. Спробуйте ще раз пізніше.</p>}
              </div>
            </div>
          </form>
        </section>

        <p className="login-page__register">
          <Link to="/login">Повернутися до входу</Link>
        </p>
      </div>
    </main>
  )
}
