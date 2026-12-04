import { afterEach, expect, test, vi } from 'vitest'
import { installPreviewTransport } from '../preview/transport'

const original = globalThis.fetch
afterEach(() => {
  globalThis.fetch = original
  vi.restoreAllMocks()
})

test('prévisualisation synthétique ne délègue jamais au réseau ni aux mutations', async () => {
  const network = vi.fn().mockRejectedValue(new Error('Network must not be called'))
  globalThis.fetch = network
  installPreviewTransport()
  expect(((await (await fetch('/api/v1/auth/me')).json()) as { role: string }).role).toBe('reader')
  expect((await fetch('/api/v1/nas/roots')).status).toBe(200)
  expect(
    (await fetch('/api/v1/nas/uploads', { method: 'POST', body: 'private-content' })).status,
  ).toBe(403)
  expect((await fetch('https://example.invalid/private')).status).toBe(404)
  expect((await fetch('/unknown')).status).toBe(404)
  expect(network).not.toHaveBeenCalled()
})
