import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import NasPanel from '../components/NasPanel'

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})
function mock(role = 'operator', enabled = true) {
  const calls: string[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    calls.push(`${init?.method ?? 'GET'} ${path}`)
    if (path.endsWith('/auth/me')) return new Response(JSON.stringify({ role }))
    if (path.endsWith('/nas/roots'))
      return new Response(
        JSON.stringify({
          enabled,
          items: enabled ? ['private'] : [],
          quota_bytes: 1000,
          upload_max_bytes: 100,
        }),
      )
    if (path.endsWith('/nas/uploads')) return new Response('[]')
    if (path.endsWith('/nas/trash')) return new Response('[]')
    if (path.includes('/nas/entries'))
      return new Response(
        JSON.stringify({ items: [{ name: 'hello.txt', kind: 'file', bytes: 5 }] }),
      )
    return new Response('{}', { status: 403 })
  })
  return calls
}
test('NAS off sans fuite de chemin ni requête implicite', async () => {
  const calls = mock('operator', false)
  render(<NasPanel token="secret-token" />)
  expect(calls).toEqual([])
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  await screen.findByText('NAS désactivé ou aucune racine autorisée.')
  expect(screen.queryByText('secret-token')).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Envoyer des fichiers')).not.toBeInTheDocument()
})
test('lecteur sans mutation même si le serveur décrit des fichiers', async () => {
  mock('reader')
  render(<NasPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  await screen.findByRole('button', { name: 'Télécharger hello.txt' })
  expect(screen.queryByRole('button', { name: 'Corbeille hello.txt' })).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Envoyer des fichiers')).not.toBeInTheDocument()
})
test('annulation humaine avant corbeille ne produit pas de mutation', async () => {
  const calls = mock()
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  render(<NasPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Corbeille hello.txt' }))
  expect(window.confirm).toHaveBeenCalledOnce()
  expect(calls.some((call) => call.startsWith('POST'))).toBe(false)
})

test('réservations après reconnexion et réconciliation confirmée sans commande libre', async () => {
  const writes: { url: string; body: unknown }[] = []
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    if (path.endsWith('/auth/me')) return new Response('{"role":"operator"}')
    if (path.endsWith('/nas/roots'))
      return new Response(
        '{"enabled":true,"items":["private"],"quota_bytes":1000,"upload_max_bytes":100}',
      )
    if (path.endsWith('/nas/trash')) return new Response('[]')
    if (path.includes('/nas/entries')) return new Response('{"items":[]}')
    if (path.endsWith('/nas/uploads'))
      return new Response(
        JSON.stringify([
          {
            id: 'opaque-id',
            root: 'private',
            path: 'file.txt',
            size: 6,
            offset: 6,
            status: 'publishing',
            expires_at: 'demain',
          },
        ]),
      )
    if (path.endsWith('/reconcile')) {
      writes.push({ url: path, body: JSON.parse(String(init?.body)) as unknown })
      return new Response('{"status":"completed"}')
    }
    return new Response('{}', { status: 404 })
  })
  render(<NasPanel token="secret-token" />)
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Réconcilier file.txt' }))
  await screen.findByRole('button', { name: 'Relire les réservations' })
  expect(window.confirm).toHaveBeenCalledOnce()
  expect(writes).toEqual([
    { url: '/api/v1/nas/uploads/opaque-id/reconcile', body: { confirm: true } },
  ])
  expect(screen.queryByText('secret-token')).not.toBeInTheDocument()
})

test('fichier de mauvaise taille ne déclenche pas de reprise', async () => {
  const writes: string[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    if (init?.method) writes.push(init.method)
    if (path.endsWith('/auth/me')) return new Response('{"role":"operator"}')
    if (path.endsWith('/nas/roots'))
      return new Response(
        '{"enabled":true,"items":["private"],"quota_bytes":1000,"upload_max_bytes":100}',
      )
    if (path.endsWith('/nas/trash')) return new Response('[]')
    if (path.includes('/nas/entries')) return new Response('{"items":[]}')
    if (path.endsWith('/nas/uploads'))
      return new Response(
        JSON.stringify([
          {
            id: 'opaque-id',
            root: 'private',
            path: 'file.txt',
            size: 6,
            offset: 3,
            status: 'active',
            expires_at: 'demain',
          },
        ]),
      )
    return new Response('{}', { status: 404 })
  })
  render(<NasPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  const input = await screen.findByLabelText('Reprendre file.txt')
  fireEvent.change(input, { target: { files: [new File(['bad'], 'file.txt')] } })
  await screen.findByText('Taille différente du transfert réservé.')
  expect(writes).toEqual([])
})

test('préfixe refusé par le serveur : aucun bloc ni publication envoyé', async () => {
  const methods: { path: string; method: string }[] = []
  vi.stubGlobal('crypto', { subtle: { digest: vi.fn().mockResolvedValue(new ArrayBuffer(32)) } })
  vi.spyOn(Blob.prototype, 'slice').mockReturnValue({
    arrayBuffer: async () => new ArrayBuffer(3),
  } as Blob)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    methods.push({ path, method: init?.method ?? 'GET' })
    if (path.endsWith('/auth/me')) return new Response('{"role":"operator"}')
    if (path.endsWith('/nas/roots'))
      return new Response(
        '{"enabled":true,"items":["private"],"quota_bytes":1000,"upload_max_bytes":100}',
      )
    if (path.endsWith('/nas/trash')) return new Response('[]')
    if (path.includes('/nas/entries')) return new Response('{"items":[]}')
    if (path.endsWith('/nas/uploads'))
      return new Response(
        JSON.stringify([
          {
            id: 'opaque-id',
            root: 'private',
            path: 'file.txt',
            size: 6,
            offset: 3,
            status: 'active',
            expires_at: 'demain',
          },
        ]),
      )
    if (path.endsWith('/verify')) return new Response('{}', { status: 409 })
    if (path.endsWith('/uploads/opaque-id')) return new Response('{"offset":3}')
    return new Response('{}', { status: 404 })
  })
  render(<NasPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  fireEvent.change(await screen.findByLabelText('Reprendre file.txt'), {
    target: { files: [new File(['abcdef'], 'file.txt')] },
  })
  await screen.findByText(/NAS : requête refusée \(409\)/)
  expect(methods.some((call) => call.path.endsWith('/verify') && call.method === 'POST')).toBe(true)
  expect(methods.some((call) => call.method === 'PATCH' || call.path.endsWith('/complete'))).toBe(
    false,
  )
  vi.unstubAllGlobals()
})

test('corbeille interrompue : inspection confirmée et aucun replay de suppression', async () => {
  const writes: unknown[] = []
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    if (init?.method === 'POST') {
      writes.push({ path, body: JSON.parse(String(init.body)) as unknown })
      return new Response('{"status":"trashed"}')
    }
    if (path.endsWith('/auth/me')) return new Response('{"role":"operator"}')
    if (path.endsWith('/nas/roots'))
      return new Response(
        '{"enabled":true,"items":["private"],"quota_bytes":1000,"upload_max_bytes":100}',
      )
    if (path.endsWith('/nas/uploads')) return new Response('[]')
    if (path.endsWith('/nas/trash'))
      return new Response(
        '[{"id":"trash-id","root":"private","path":"file.txt","status":"pending"}]',
      )
    return new Response('{"items":[]}')
  })
  render(<NasPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Inspecter file.txt' }))
  await screen.findByRole('button', { name: 'Inspecter file.txt' })
  expect(writes).toEqual([
    { path: '/api/v1/nas/trash/trash-id/reconcile', body: { confirm: true } },
  ])
})

test('aperçu média Range utilise une URL sans bearer et ne charge pas le fichier en Blob', async () => {
  const requests: { path: string; body?: string }[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    requests.push({ path, body: typeof init?.body === 'string' ? init.body : undefined })
    if (path.endsWith('/auth/me')) return new Response('{"role":"reader"}')
    if (path.endsWith('/nas/roots'))
      return new Response(
        '{"enabled":true,"items":["private"],"quota_bytes":1000,"upload_max_bytes":100}',
      )
    if (path.endsWith('/nas/trash')) return new Response('[]')
    if (path.endsWith('/nas/media/grant'))
      return new Response(
        '{"url":"/api/v1/nas/media/stream/public-id","type":"video/mp4","expires_in":60}',
      )
    return new Response('{"items":[{"name":"film.mp4","kind":"file","bytes":10000000}]}')
  })
  const view = render(<NasPanel token="private-access" />)
  fireEvent.click(screen.getByRole('button', { name: 'Ouvrir mon espace NAS' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Aperçu film.mp4' }))
  await screen.findByText(/Lecture HTTP Range/)
  const video = view.container.querySelector('video')
  expect(video?.getAttribute('src')).toBe('/api/v1/nas/media/stream/public-id')
  expect(requests.find((item) => item.path.endsWith('/nas/media/grant'))?.body).toBe(
    JSON.stringify({ root: 'private', path: 'film.mp4' }),
  )
  expect(requests.some((item) => item.path.includes('/nas/preview'))).toBe(false)
  expect(screen.queryByText('private-access')).not.toBeInTheDocument()
})
