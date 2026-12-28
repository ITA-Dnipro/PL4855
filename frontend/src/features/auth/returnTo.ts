export function safeReturnTo(state: unknown): string {
  if (typeof state !== 'object' || state === null || !('from' in state)) return '/'
  const { from } = state
  if (typeof from !== 'string' || !from.startsWith('/') || from.startsWith('//')) return '/'
  if (/[\\\s]/.test(from) || Array.from(from).some((char) => char.charCodeAt(0) < 32 || char.charCodeAt(0) === 127)) return '/'
  try {
    const url = new URL(from, 'https://app.example')
    const decodedPath = decodeURIComponent(url.pathname)
    if (url.origin !== 'https://app.example' || decodedPath.startsWith('//')
      || decodedPath.includes('\\') || decodedPath.replace(/\/+$/, '').toLowerCase() === '/login') return '/'
    return url.pathname + url.search + url.hash
  } catch {
    return '/'
  }
}
