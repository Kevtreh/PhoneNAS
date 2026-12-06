import { afterEach, expect, it, vi } from 'vitest'
import { refreshSession } from '../lib/session'
afterEach(() => {
  vi.restoreAllMocks()
  vi.useRealTimers()
})
it('coalesces overlapping restorations without aborting another subscriber', async () => {
  const fetch = vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValue(new Response(JSON.stringify({ access_token: 'renewed' })))
  const first = refreshSession()
  const second = refreshSession()
  expect(first).toBe(second)
  expect(await first).toBe('renewed')
  expect(fetch).toHaveBeenCalledTimes(1)
})
it('bounds hanging restoration and lets the next attempt retry', async () => {
  vi.useFakeTimers()
  vi.spyOn(globalThis, 'fetch').mockImplementation(
    (_url, init) =>
      new Promise((_resolve, reject) =>
        init?.signal?.addEventListener('abort', () => reject(new Error('timeout'))),
      ),
  )
  const first = refreshSession()
  await vi.advanceTimersByTimeAsync(10001)
  expect(await first).toBeNull()
  vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ access_token: 'retry' })))
  expect(await refreshSession()).toBe('retry')
})
it('fails closed on expired or malformed refresh response', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 401 }))
  expect(await refreshSession()).toBeNull()
  vi.mocked(fetch).mockResolvedValue(new Response('{}'))
  expect(await refreshSession()).toBeNull()
})
it('requests the shared browser lock before rotating the cookie', async () => {
  const request = vi.fn(
    async (_name: string, _options: unknown, callback: () => Promise<string | null>) =>
      await callback(),
  )
  const original = Object.getOwnPropertyDescriptor(navigator, 'locks')
  Object.defineProperty(navigator, 'locks', { configurable: true, value: { request } })
  try {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ access_token: 'locked' })),
    )
    expect(await refreshSession()).toBe('locked')
    expect(request.mock.calls[0][0]).toBe('phonenas-refresh')
  } finally {
    if (original) Object.defineProperty(navigator, 'locks', original)
    else Reflect.deleteProperty(navigator, 'locks')
  }
})
