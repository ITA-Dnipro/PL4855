import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import App from '../src/App'
import { heroContent } from '../src/components/Hero/hero.mock'

vi.mock('../src/features/auth/auth.config', () => ({
  authConfig: { mock: true, base: '' },
}))

beforeEach(() => {
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.includes('/api/startups/')) {
      return Response.json({ count: 0, next: null, previous: null, results: [] })
    }
    return Response.json({
      hero: { ...heroContent, title: 'Test hero' },
      for_whom: [],
      why_worth: [],
      footer_links: { left: [], right: [] },
    })
  })
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  window.history.replaceState(null, '', '/')
})

function openPage(path: string) {
  window.history.replaceState(null, '', path)
  render(<App />)
}

it('renders the landing sections and navigates to registration with shared layout', async () => {
  const user = userEvent.setup()
  openPage('/')
  const home = within(screen.getByRole('main'))
  expect(await home.findByRole('heading', { name: 'Test hero' })).toBeVisible()
  for (const name of ['Нові учасники', 'Для кого', 'Чому варто']) {
    expect(home.getByRole('heading', { name })).toBeVisible()
  }
  const header = screen.getByRole('banner')
  const footer = screen.getByRole('contentinfo')
  await user.click(home.getByRole('link', { name: 'Долучитися' }))
  expect(window.location.pathname).toBe('/register')
  expect(screen.getByRole('heading', { name: 'Реєстрація' })).toBeVisible()
  expect(header).toBeVisible()
  expect(footer).toBeVisible()
})

it.each([
  ['/about', 'Про нас'],
  ['/startups', 'Підприємства та сектори'],
  ['/startups/42', 'Підприємство'],
  ['/forgot-password', 'Відновлення пароля'],
  ['/missing', 'Сторінку не знайдено'],
])('renders the expected page for %s', async (path, name) => {
  openPage(path)
  expect(await screen.findByRole('heading', { name })).toBeVisible()
})

it('displays the search query from the URL', async () => {
  openPage('/search?q=local+business')
  expect(await screen.findByRole('heading', { name: 'Пошук' })).toBeVisible()
  expect(screen.getByText('local business')).toBeVisible()
})

it.each([
  ['/dashboard', 'Мій профіль'],
  ['/messages', 'Повідомлення'],
])('requires login and restores %s with its query and hash', async (path, name) => {
  const user = userEvent.setup()
  const destination = path + '?page=2#latest'
  openPage(destination)
  expect(await screen.findByRole('heading', { name: 'Вхід на платформу' })).toBeVisible()
  expect(window.location.pathname).toBe('/login')
  const login = within(screen.getByRole('main'))
  await user.type(login.getByLabelText('Електронна пошта'), 'startup@example.com')
  await user.type(login.getByLabelText('Пароль'), 'DemoPass123!')
  await user.click(login.getByRole('button', { name: 'Увійти' }))
  expect(await screen.findByRole('heading', { name }, { timeout: 3000 })).toBeVisible()
  const { pathname, search, hash } = window.location
  expect(pathname + search + hash).toBe(destination)
})
