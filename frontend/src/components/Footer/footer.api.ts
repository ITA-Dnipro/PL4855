import type { FooterLink, FooterLinks } from './footer.mock'

type Transport = (url: string, init?: RequestInit) => Promise<Response>

export function apiUrl(base: string, path: string): string {
  const root = base.trim().replace(/\/+$/, '').replace(/\/api$/, '')
  return `${root}${path}`
}

function isSafeUrl(url: string): boolean {
  // Allow internal paths and ordinary web links; never executable URL schemes.
  if (url.startsWith('/') && !url.startsWith('//') && !url.includes('\\')) {
    return true
  }

  if (url.startsWith('#')) return url.length > 1

  try {
    const parsed = new URL(url)
    return parsed.protocol === 'https:' || parsed.protocol === 'http:'
  } catch {
    return false
  }
}

function readLinks(value: unknown): FooterLink[] | undefined {
  if (!Array.isArray(value)) return undefined

  return value.filter((item): item is FooterLink => (
    typeof item === 'object' &&
    item !== null &&
    typeof item.label === 'string' &&
    item.label.trim().length > 0 &&
    typeof item.url === 'string' &&
    isSafeUrl(item.url)
  ))
}

export function readFooterLinks(value: unknown): FooterLinks {
  if (typeof value !== 'object' || value === null || !('footer_links' in value)) {
    throw new Error('Invalid landing content')
  }

  const links = value.footer_links
  if (typeof links !== 'object' || links === null) {
    throw new Error('Invalid footer links')
  }

  const left = readLinks('left' in links ? links.left : undefined)
  const right = readLinks('right' in links ? links.right : undefined)

  if (!left || !right) throw new Error('Invalid footer link groups')

  return { left, right }
}

export async function loadFooterLinks(
  base: string,
  signal?: AbortSignal,
  transport: Transport = fetch,
): Promise<FooterLinks> {
  const response = await transport(apiUrl(base, '/api/content/landing/'), {
    signal,
    headers: { Accept: 'application/json' },
  })

  if (!response.ok) throw new Error('Could not load footer links')

  return readFooterLinks(await response.json())
}

export const mockSubscribe: Transport = async (url, init) => {
  if (!url.endsWith('/api/subscribe/') || init?.method !== 'POST') {
    return new Response(null, { status: 405 })
  }

  const { email } = JSON.parse(String(init.body)) as { email?: string }

  if (!email || !/^[^\s@]+@[^\s@]+$/.test(email)) {
    return new Response(null, { status: 400 })
  }

  // Deterministic failure scenario for manual QA; no subscriber data is stored.
  await new Promise((resolve) => setTimeout(resolve, 350))
  return new Response(null, { status: email === 'error@example.com' ? 503 : 201 })
}

export async function subscribeEmail(
  email: string,
  base: string,
  transport: Transport = mockSubscribe,
): Promise<void> {
  const response = await transport(apiUrl(base, '/api/subscribe/'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ email: email.trim() }),
  })

  if (!response.ok) throw new Error('Subscription failed')
}
