export const authConfig = {
  mock: import.meta.env.VITE_LOGIN_MOCK === 'true'
    || (import.meta.env.DEV && import.meta.env.VITE_LOGIN_MOCK !== 'false'),
  base: import.meta.env.VITE_API_URL || 'http://localhost:8000',
}
