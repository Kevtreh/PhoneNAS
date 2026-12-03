import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import AutoRepairPanel from '../components/AutoRepairPanel'

afterEach(() => vi.restoreAllMocks())
function mock(role = 'admin') {
  const writes: unknown[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (String(input).endsWith('/auth/me')) return new Response(JSON.stringify({ role }))
    if (init?.method === 'PUT') {
      writes.push(JSON.parse(String(init.body)) as unknown)
      return new Response('{}')
    }
    return new Response('{"enabled":false,"actions_enabled":false,"catalog":["sync"],"items":[]}')
  })
  return writes
}
test('politique créée off sans action réseau service', async () => {
  const writes = mock()
  render(<AutoRepairPanel token="mock" />)
  fireEvent.click(
    await screen.findByRole('button', { name: 'Enregistrer la politique de réparation' }),
  )
  await screen.findByText(/Politique enregistrée et auditée/)
  expect(writes).toEqual([{ enabled: false, down_duration_s: 30 }])
})
test('activation exige confirmation explicite et peut être annulée', async () => {
  const writes = mock()
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  render(<AutoRepairPanel token="mock" />)
  fireEvent.click(await screen.findByLabelText('Autoriser l’auto-réparation de ce service'))
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer la politique de réparation' }))
  expect(confirm).toHaveBeenCalledOnce()
  expect(writes).toEqual([])
  confirm.mockReturnValue(true)
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer la politique de réparation' }))
  await waitFor(() => expect(writes).toEqual([{ enabled: true, down_duration_s: 30 }]))
})
test('lecteur voit le statut sans contrôle de modification', async () => {
  mock('reader')
  render(<AutoRepairPanel token="mock" />)
  await screen.findByRole('button', { name: 'Actualiser l’auto-réparation' })
  await waitFor(() => expect(globalThis.fetch).toHaveBeenCalledTimes(2))
  expect(
    screen.queryByRole('button', { name: 'Enregistrer la politique de réparation' }),
  ).not.toBeInTheDocument()
})

test('suppression d’une politique désactivée retirée du catalogue, confirmation et version', async () => {
  let deleted = false
  const writes: { method: string | undefined; body: unknown }[] = []
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (String(input).endsWith('/auth/me')) return new Response('{"role":"admin"}')
    if (init?.method === 'DELETE') {
      writes.push({ method: init.method, body: JSON.parse(String(init.body)) as unknown })
      deleted = true
      return new Response('{"status":"ok"}')
    }
    return new Response(
      JSON.stringify({
        enabled: false,
        actions_enabled: false,
        catalog: [],
        items: deleted
          ? []
          : [
              {
                service: 'old',
                version: 3,
                enabled: false,
                down_duration_s: 30,
                observed_state: 'unknown',
                last_result: null,
                last_attempt_at: null,
              },
            ],
      }),
    )
  })
  render(<AutoRepairPanel token="mock" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Supprimer réparation old' }))
  expect(writes).toEqual([])
  confirm.mockReturnValue(true)
  fireEvent.click(screen.getByRole('button', { name: 'Supprimer réparation old' }))
  await screen.findByText('Politique supprimée et audit conservé.')
  expect(writes).toEqual([{ method: 'DELETE', body: { version: 3, confirm: true } }])
  expect(screen.queryByRole('button', { name: 'Supprimer réparation old' })).not.toBeInTheDocument()
})

test('une erreur de lecture ne signifie pas automatisation désactivée', async () => {
  vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))
  render(<AutoRepairPanel token="mock" />)
  await screen.findByText('État auto-réparation indisponible.')
  expect(screen.getByRole('region', { name: 'Auto-réparation' })).toHaveTextContent(
    'Automatisation serveur : indisponible',
  )
})
