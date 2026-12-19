export const MIN_PASSWORD_LENGTH = 8

export type LoginCredentials = {
  email: string
  password: string
}

export type LoginErrors = Partial<Record<keyof LoginCredentials, string>>

export function validateLogin({ email, password }: LoginCredentials): LoginErrors {
  const errors: LoginErrors = {}

  if (!email.trim()) {
    errors.email = 'Введіть електронну пошту'
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
    errors.email = 'Введіть адресу електронної пошти у форматі name@example.com'
  }

  if (!password) {
    errors.password = 'Введіть пароль'
  } else if (password.length < MIN_PASSWORD_LENGTH) {
    errors.password = `Пароль має містити щонайменше ${MIN_PASSWORD_LENGTH} символів`
  }

  return errors
}
