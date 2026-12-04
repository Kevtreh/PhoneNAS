import { runInNewContext } from 'node:vm'
import { describe, expect, it, vi } from 'vitest'
import { workerSource } from '../../preview-pwa'

type WorkerEvent = {
  waitUntil?: (promise: Promise<unknown>) => void
  request?: { url: string; method: string }
  respondWith?: (promise: Promise<unknown>) => void
  data?: string
}
function worker() {
  const handlers = new Map<string, (event: WorkerEvent) => void>()
  const entries = new Map<string, unknown>()
  const cache = {
    put: vi.fn(async (url: string, response: unknown) => {
      entries.set(url, response)
    }),
    match: vi.fn(async (url: string) => entries.get(url)),
  }
  const caches = {
    open: vi.fn(async () => cache),
    keys: vi.fn(async () => ['other-app', 'phonenas-demo-old', 'phonenas-demo-test']),
    delete: vi.fn(async () => true),
  }
  const response = {
    ok: true,
    redirected: false,
    clone: () => ({ text: async () => '<title>PhoneNAS demo</title>' }),
  }
  const fetch = vi.fn(async () => response)
  const self = {
    location: { origin: 'https://demo.test' },
    addEventListener: (type: string, handler: (event: WorkerEvent) => void) =>
      handlers.set(type, handler),
    skipWaiting: vi.fn(),
    clients: { claim: vi.fn() },
  }
  class Request {
    constructor(
      public url: string,
      public options: unknown,
    ) {}
  }
  runInNewContext(workerSource('test', ['/', '/index.html', '/assets/demo.js']), {
    self,
    caches,
    fetch,
    Request,
    URL,
  })
  async function lifecycle(name: string) {
    let pending: Promise<unknown> | undefined
    handlers.get(name)?.({
      waitUntil: (promise) => {
        pending = promise
      },
    })
    await pending
  }
  return { handlers, entries, caches, cache, fetch, self, lifecycle, response }
}
describe('Service worker limité aux ressources démo statiques', () => {
  it('précache uniquement la liste versionnée sans credentials et sert hors ligne', async () => {
    const w = worker()
    await w.lifecycle('install')
    expect(w.fetch).toHaveBeenCalledTimes(3)
    expect(w.fetch.mock.calls[0]).toBeDefined()
    const request = (w.fetch.mock.calls as unknown as [{ options: unknown }][])[0][0]
    expect(request.options).toEqual({ cache: 'reload', credentials: 'omit', redirect: 'error' })
    w.fetch.mockRejectedValue(new Error('offline'))
    const respondWith = vi.fn()
    w.handlers.get('fetch')?.({
      request: { url: 'https://demo.test/', method: 'GET' },
      respondWith,
    })
    expect(respondWith).toHaveBeenCalledOnce()
    await expect(respondWith.mock.calls[0][0]).resolves.toBe(w.response)
  })
  it('ne capture ni API, ni partage, ni mutation, ni origine externe, ni URL avec query', () => {
    const w = worker()
    for (const [url, method] of [
      ['https://demo.test/api/v1/auth/me', 'GET'],
      ['https://demo.test/shared', 'GET'],
      ['https://demo.test/', 'POST'],
      ['https://other.test/', 'GET'],
      ['https://demo.test/?secret=not-real', 'GET'],
    ]) {
      const respondWith = vi.fn()
      w.handlers.get('fetch')?.({ request: { url, method }, respondWith })
      expect(respondWith).not.toHaveBeenCalled()
    }
    expect(w.fetch).not.toHaveBeenCalled()
  })
  it('refuse les pages remplacées par un écran login et les erreurs serveur', async () => {
    const w = worker()
    w.fetch.mockResolvedValue({
      ...w.response,
      clone: () => ({ text: async () => '<title>Login</title>' }),
    })
    await expect(w.lifecycle('install')).rejects.toThrow('Not a demo page')
    const second = worker()
    second.fetch.mockResolvedValue({ ...second.response, ok: false })
    await expect(second.lifecycle('install')).rejects.toThrow('Static precache failed')
  })
  it('nettoie seulement ses anciennes versions et active la mise à jour sur message explicite', async () => {
    const w = worker()
    await w.lifecycle('activate')
    expect(w.caches.delete).toHaveBeenCalledExactlyOnceWith('phonenas-demo-old')
    expect(w.self.clients.claim).toHaveBeenCalledOnce()
    expect(w.self.skipWaiting).not.toHaveBeenCalled()
    w.handlers.get('message')?.({ data: 'unknown' })
    expect(w.self.skipWaiting).not.toHaveBeenCalled()
    w.handlers.get('message')?.({ data: 'ACTIVATE_DEMO_UPDATE' })
    expect(w.self.skipWaiting).toHaveBeenCalledOnce()
  })
})
