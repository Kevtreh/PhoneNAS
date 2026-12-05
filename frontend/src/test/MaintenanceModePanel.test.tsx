import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import MaintenanceModePanel from '../components/MaintenanceModePanel'

afterEach(() => vi.restoreAllMocks())
const active = {
  enabled: true,
  version: 1,
  backup_status: 'none',
  backup_configured: true,
  backup_at: null,
  backup_bytes: null,
}

test('activation explicite puis copie non chiffrée, aucun restart demandé', async () => {
  let mode = { ...active, enabled: false, version: 0 }
  const writes: { url: string; method: string; body: unknown }[] = []
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    if (url.endsWith('/auth/me')) return new Response('{"role":"admin"}')
    if (init?.method) {
      writes.push({ url, method: init.method, body: JSON.parse(String(init.body)) as unknown })
      mode = {
        ...active,
        version: writes.length === 1 ? 1 : 3,
        backup_status: writes.length === 1 ? 'none' : 'ready',
      }
    }
    return new Response(JSON.stringify(mode))
  })
  render(<MaintenanceModePanel token="mock" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Activer la maintenance' }))
  await screen.findByRole('alert')
  fireEvent.click(screen.getByRole('button', { name: 'Créer la copie SQLite préalable' }))
  await screen.findByText('Copie SQLite vérifiée créée. Aucun redémarrage exécuté.')
  expect(writes).toEqual([
    {
      url: '/api/v1/maintenance/mode',
      method: 'PUT',
      body: { version: 0, confirm: true, enabled: true },
    },
    { url: '/api/v1/maintenance/mode/backup', method: 'POST', body: { version: 1, confirm: true } },
  ])
  expect(window.confirm).toHaveBeenCalledTimes(2)
})

test('bannière lecteur sans mutations', async () => {
  vi.spyOn(globalThis, 'fetch').mockImplementation(
    async (input) =>
      new Response(
        String(input).endsWith('/auth/me') ? '{"role":"reader"}' : JSON.stringify(active),
      ),
  )
  render(<MaintenanceModePanel token="reader" />)
  expect(await screen.findByRole('alert')).toHaveTextContent('Maintenance active')
  expect(screen.queryByRole('button', { name: 'Quitter la maintenance' })).not.toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Créer la copie SQLite préalable' }),
  ).not.toBeInTheDocument()
})

test('échec copie ne signifie pas maintenance quittée ou sauvegarde prête', async () => {
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(
    async (input, init) =>
      new Response(
        String(input).endsWith('/auth/me')
          ? '{"role":"admin"}'
          : JSON.stringify(
              init?.method ? { ...active, version: 3, backup_status: 'failed' } : active,
            ),
      ),
  )
  render(<MaintenanceModePanel token="admin" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Créer la copie SQLite préalable' }))
  await screen.findByText('Sauvegarde failed : ne pas redémarrer. Le mode maintenance reste actif.')
  expect(screen.getByRole('alert')).toBeInTheDocument()
})

test('confirmation annulée, aucune requête de mutation', async () => {
  const writes: string[] = []
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (init?.method) writes.push(init.method)
    return new Response(
      String(input).endsWith('/auth/me') ? '{"role":"admin"}' : JSON.stringify(active),
    )
  })
  render(<MaintenanceModePanel token="mock" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Quitter la maintenance' }))
  expect(writes).toEqual([])
  expect(screen.getByRole('alert')).toBeInTheDocument()
})

test('erreur serveur affichée comme inconnue, pas inactive', async () => {
  vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))
  render(<MaintenanceModePanel token="mock" />)
  await waitFor(() =>
    expect(screen.getByRole('status')).toHaveTextContent('État maintenance indisponible'),
  )
  expect(screen.getByText('État : indisponible.')).toBeInTheDocument()
})

test('réponse incompatible rejetée, jamais présentée comme mode inactif', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('[]'))
  render(<MaintenanceModePanel token="mock" />)
  await waitFor(() =>
    expect(screen.getByRole('status')).toHaveTextContent('État maintenance indisponible'),
  )
  expect(screen.getByText('État : indisponible.')).toBeInTheDocument()
})
