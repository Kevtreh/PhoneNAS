import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import MaintenancePanel from '../components/MaintenancePanel'
import LogsPanel from '../components/LogsPanel'

afterEach(() => {
  vi.restoreAllMocks()
})

test('aperçu avant confirmation ; jeton non affiché, commande structurée', async () => {
  const requests: { url: string; body: unknown }[] = []
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (init?.method === 'POST')
      requests.push({ url, body: JSON.parse(String(init.body)) as unknown })
    if (url.endsWith('/auth/me')) return new Response('{"role":"operator"}')
    if (url.endsWith('/cleanup/roots'))
      return new Response('{"items":["cache"],"enabled":true,"heavy_allowed":true}')
    if (url.endsWith('/cleanup/preview'))
      return new Response(
        JSON.stringify({
          token: 'not-to-be-displayed-preview-capability',
          expires_in_s: 120,
          files: [{ name: 'old.tmp', bytes: 20 }],
          bytes: 20,
        }),
      )
    if (url.endsWith('/cleanup/execute'))
      return new Response('{"status":"ok","deleted":1,"bytes":20}')
    if (url.endsWith('/tasks/status')) return new Response('{"enabled":false}')
    return new Response('[]')
  })
  render(<MaintenancePanel token="mock-access" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Prévisualiser sans supprimer' }))
  expect(await screen.findByText('old.tmp — 20 octets')).toBeInTheDocument()
  expect(requests).toHaveLength(1)
  expect(screen.queryByText('not-to-be-displayed-preview-capability')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Confirmer la suppression de cet aperçu' }))
  expect(await screen.findByText(/Nettoyage ok : 1 fichier/)).toBeInTheDocument()
  expect(requests[1].body).toEqual({
    token: 'not-to-be-displayed-preview-capability',
    confirm: true,
  })
  expect(window.confirm).toHaveBeenCalledOnce()
})

test('maintenance masquée au lecteur', async () => {
  const spy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{"role":"reader"}'))
  render(<MaintenancePanel token="mock-access" />)
  await waitFor(() => {
    expect(spy).toHaveBeenCalledTimes(1)
  })
  expect(screen.queryByRole('heading', { name: 'Maintenance PhoneNAS' })).not.toBeInTheDocument()
})

test('tail SSE structuré, filtre sans token URL', async () => {
  const urls: string[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    urls.push(url)
    if (url.endsWith('/service-logs')) return new Response('{"items":["app"]}')
    return new Response(
      'data: {"status":"ok","items":[{"ts":"2026-11-30T12:00:00","level":"INFO","action":"login","status":"ok"}]}\n\n',
    )
  })
  render(<LogsPanel token="mock-access" />)
  expect(await screen.findByText(/2026-11-30T12:00:00 · INFO · login · ok/)).toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Filtrer les événements'), { target: { value: 'denied' } })
  await waitFor(() => {
    expect(urls).toContain('/api/v1/service-logs/app/stream?q=denied')
  })
  expect(urls.every((url) => !url.includes('mock-access'))).toBe(true)
})

test('workers et services : sauvegarde sans effet, aperçu puis confirmation par service', async () => {
  const mutations: { url: string; body: unknown }[] = []
  const profile = {
    name: 'eco',
    interval_s: 30,
    workers: 1,
    service_states: { sync: 'down' },
    pause_heavy: false,
    thermal_limit_c: 60,
    is_active: true,
    version: 4,
  }
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (init?.method === 'POST' || init?.method === 'PUT') {
      mutations.push({ url, body: JSON.parse(String(init.body)) as unknown })
      return new Response('{"status":"ok"}')
    }
    if (url.endsWith('/auth/me')) return new Response('{"role":"operator"}')
    if (url.endsWith('/power/catalog')) return new Response('{"items":["sync"],"enabled":true}')
    if (url.endsWith('/power/eco/services'))
      return new Response(
        '{"version":4,"enabled":true,"items":[{"name":"sync","current":"up","desired":"down"}]}',
      )
    if (url.endsWith('/power')) return new Response(JSON.stringify([profile]))
    if (url.endsWith('/cleanup/roots'))
      return new Response('{"items":[],"enabled":false,"heavy_allowed":true}')
    if (url.endsWith('/tasks/status')) return new Response('{"enabled":false}')
    return new Response('[]')
  })
  render(<MaintenancePanel token="mock" />)
  fireEvent.change(await screen.findByLabelText('Workers collecte eco'), { target: { value: '2' } })
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer eco' }))
  await screen.findByText('Modification enregistrée et auditée.')
  expect(mutations).toEqual([
    {
      url: '/api/v1/maintenance/power/eco',
      body: {
        interval_s: 30,
        workers: 2,
        service_states: { sync: 'down' },
        pause_heavy: false,
        thermal_limit_c: 60,
      },
    },
  ])
  fireEvent.click(screen.getByRole('button', { name: 'Aperçu services eco' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Appliquer sync' }))
  await waitFor(() => expect(mutations).toHaveLength(2))
  expect(mutations[1]).toEqual({
    url: '/api/v1/maintenance/power/eco/services/sync',
    body: { version: 4, expected_state: 'up', confirm: true },
  })
  expect(window.confirm).toHaveBeenCalledOnce()
  await waitFor(() =>
    expect(screen.queryByRole('button', { name: 'Appliquer sync' })).not.toBeInTheDocument(),
  )
})

test('changer la récursivité invalide un aperçu de nettoyage existant', async () => {
  const previews: unknown[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (url.endsWith('/auth/me')) return new Response('{"role":"operator"}')
    if (url.endsWith('/cleanup/roots'))
      return new Response('{"items":["cache"],"enabled":true,"heavy_allowed":true}')
    if (url.endsWith('/cleanup/preview')) {
      previews.push(JSON.parse(String(init?.body)) as unknown)
      return new Response(
        '{"token":"private-capability","files":[{"name":"nested/cache.bin","bytes":10}],"bytes":10,"expires_in_s":120}',
      )
    }
    if (url.endsWith('/tasks/status')) return new Response('{"enabled":false}')
    return new Response('[]')
  })
  render(<MaintenancePanel token="mock" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Prévisualiser sans supprimer' }))
  await screen.findByText('nested/cache.bin — 10 octets')
  fireEvent.click(screen.getByLabelText('Inclure les sous-dossiers (8 niveaux maximum)'))
  expect(screen.queryByText('nested/cache.bin — 10 octets')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Prévisualiser sans supprimer' }))
  await screen.findByText('nested/cache.bin — 10 octets')
  expect(previews).toEqual([
    { root: 'cache', min_age_hours: 24, recursive: false },
    { root: 'cache', min_age_hours: 24, recursive: true },
  ])
})
