import { MIN_PASSWORD_LENGTH } from './login.validation'

export type NewPasswordForm = {
  link: string
  password: string
  repeat: string
}

export type NewPasswordErrors = Partial<Record<keyof NewPasswordForm, string>>

export function parseResetLink(link: string): { uid: string; token: string } | null {
  const params = new URLSearchParams(link.trim().replace(/^.*?[?#]/, ''))
  const uid = params.get('uid')
  const token = params.get('token')
  return uid && token ? { uid, token } : null
}

export function validateNewPassword({ password, repeat }: NewPasswordForm): NewPasswordErrors {
  const errors: NewPasswordErrors = {}

  const strong = password.length >= MIN_PASSWORD_LENGTH
    && /[A-Z]/.test(password)
    && /[a-z]/.test(password)
    && /\d/.test(password)

  if (!password) errors.password = 'Введіть новий пароль'
  else if (!strong) errors.password = 'Пароль не відповідає вимогам'

  if (!repeat) errors.repeat = 'Повторіть новий пароль'
  else if (repeat !== password) {
    errors.repeat = 'Паролі не співпадають. Будь ласка, введіть однакові паролі в обидва поля'
  }

  return errors
}
