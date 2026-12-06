/** Single flight per tab, and cookie-rotation serialization across supporting browsers.
 * Tokens stay in memory. A component unmount must not abort another subscriber's rotation.
 */
let pending: Promise<string | null> | null = null
export function refreshSession(): Promise<string | null> {
  if (pending) return pending
  const rotate = async () => {
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), 10000)
    try {
      const response = await fetch('/api/v1/auth/refresh', {
        method: 'POST',
        signal: controller.signal,
      })
      if (!response.ok) return null
      const data = (await response.json()) as { access_token?: unknown }
      return typeof data.access_token === 'string' && data.access_token.length > 0
        ? data.access_token
        : null
    } catch {
      return null
    } finally {
      clearTimeout(timeout)
    }
  }
  // Bound lock acquisition too; a suspended background tab must not freeze the login screen.
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 10000)
  const operation =
    typeof navigator !== 'undefined' && navigator.locks
      ? (async () =>
          await navigator.locks.request(
            'phonenas-refresh',
            { signal: controller.signal },
            rotate,
          ))()
      : rotate()
  pending = operation
    .catch(() => null)
    .finally(() => {
      clearTimeout(timeout)
      pending = null
    })
  return pending
}
