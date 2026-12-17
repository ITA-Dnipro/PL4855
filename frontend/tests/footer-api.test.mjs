import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  apiUrl,
  loadFooterLinks,
  readFooterLinks,
  subscribeEmail,
} from '../src/components/Footer/footer.api.ts'

test('builds the same endpoint with or without an /api base', () => {
  for (const base of ['', '/', '/api/', 'http://localhost:8000/api/']) {
    const expected = base.startsWith('http') ? 'http://localhost:8000' : ''
    assert.equal(apiUrl(base, '/api/subscribe/'), expected + '/api/subscribe/')
  }
})

test('accepts the backend contract and filters unsupported URLs', () => {
  const home = { label: 'Головна', url: '/' }
  const links = readFooterLinks({
    footer_links: {
      left: [home, { label: 'Unsafe', url: 'javascript:alert(1)' }],
      right: [{ label: 'Login', url: '/login' }],
    },
  })
  assert.deepEqual(links.left, [home])
  assert.deepEqual(links.right, [{ label: 'Login', url: '/login' }])
  assert.throws(() => readFooterLinks({ footer_links: { left: [] } }))
})

test('GETs landing content and detects API errors', async () => {
  const links = { left: [], right: [] }
  const controller = new AbortController()
  const transport = async (url, init) => {
    assert.equal(url, 'http://localhost:8000/api/content/landing/')
    assert.equal(init.signal, controller.signal)
    assert.equal(init.headers.Accept, 'application/json')
    return Response.json({ footer_links: links })
  }
  assert.deepEqual(await loadFooterLinks('http://localhost:8000', controller.signal, transport), links)
  await assert.rejects(loadFooterLinks('', undefined, async () => new Response(null, { status: 500 })))
})

test('subscription sends POST with JSON email', async () => {
  let sent = false
  await subscribeEmail(' test@example.com ', '', async (url, init) => {
    sent = true
    assert.equal(url, '/api/subscribe/')
    assert.equal(init.method, 'POST')
    assert.equal(init.headers['Content-Type'], 'application/json')
    assert.deepEqual(JSON.parse(init.body), { email: 'test@example.com' })
    return new Response(null, { status: 201 })
  })
  assert.equal(sent, true)
})

test('mock supports success and failure without storing subscriber data', async () => {
  await assert.doesNotReject(subscribeEmail('test@example.com', ''))
  await assert.rejects(subscribeEmail('error@example.com', ''))
  await assert.rejects(subscribeEmail('invalid-email', ''))
})

test('subscription reports transport errors', async () => {
  await assert.rejects(subscribeEmail('test@example.com', '', async () => {
    throw new Error('Offline')
  }))
})
