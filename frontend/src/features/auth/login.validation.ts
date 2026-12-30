export const MIN_PASSWORD_LENGTH = 8

export type LoginCredentials = {
  email: string
  password: string
}

export type LoginErrors = Partial<Record<keyof LoginCredentials, string>>

export function validateEmail(email: string): string | undefined {
  if (!email.trim()) return 'Введіть електронну пошту'
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
    return 'Введіть адресу електронної пошти у форматі name@example.com'
  }
}

export function validateLogin({ email, password }: LoginCredentials): LoginErrors {
  const errors: LoginErrors = {}

  const emailError = validateEmail(email)
  if (emailError) errors.email = emailError

  if (!password) {
    errors.password = 'Введіть пароль'
  } else if (password.length < MIN_PASSWORD_LENGTH) {
    errors.password = `Пароль має містити щонайменше ${MIN_PASSWORD_LENGTH} символів`
  }

  return errors
}
