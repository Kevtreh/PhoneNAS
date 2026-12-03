import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import AutomationsPanel from '../components/AutomationsPanel'

afterEach(() => vi.restoreAllMocks())
function mock(role = 'admin') {
  const writes: unknown[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    if (path.endsWith('/auth/me')) return new Response(JSON.stringify({ role }))
    if (init?.method === 'PUT') {
      writes.push(JSON.parse(String(init.body)) as unknown)
      return new Response('{}')
    }
    if (path.endsWith('/runs')) return new Response('[]')
    if (path.endsWith('/rules')) return new Response('[{"id":1,"name":"Chaleur"}]')
    return new Response(
      JSON.stringify({ enabled: false, services: ['sshd'], roots: ['cache'], items: [] }),
    )
  })
  return writes
}
test('association désactivée par défaut sans effet implicite', async () => {
  const writes = mock()
  render(<AutomationsPanel token="secret-token" />)
  fireEvent.change(await screen.findByLabelText('Règle source'), { target: { value: '1' } })
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer l’action' }))
  await waitFor(() => expect(writes).toHaveLength(1))
  expect(writes[0]).toEqual({
    enabled: false,
    kind: 'power.eco',
    target: '',
    cooldown_s: 900,
    min_age_hours: 24,
  })
  expect(screen.queryByText('secret-token')).not.toBeInTheDocument()
})
test('annulation activation ne transmet rien', async () => {
  const writes = mock()
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  render(<AutomationsPanel token="mock" />)
  fireEvent.change(await screen.findByLabelText('Règle source'), { target: { value: '1' } })
  fireEvent.click(screen.getByLabelText('Autoriser cette action'))
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer l’action' }))
  expect(window.confirm).toHaveBeenCalledOnce()
  expect(writes).toEqual([])
})
test('opérateur lecture seule et lecteur sans accès', async () => {
  mock('operator')
  const view = render(<AutomationsPanel token="mock" />)
  await screen.findByText(/Exécution serveur : désactivée/)
  expect(screen.queryByLabelText('Règle source')).not.toBeInTheDocument()
  view.unmount()
  vi.restoreAllMocks()
  mock('viewer')
  render(<AutomationsPanel token="mock" />)
  await waitFor(() =>
    expect(screen.queryByRole('region', { name: 'Règles actionnables' })).not.toBeInTheDocument(),
  )
  expect(globalThis.fetch).toHaveBeenCalledTimes(1)
})
test('erreur réseau sans faux succès', async () => {
  vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))
  render(<AutomationsPanel token="mock" />)
  await screen.findByText('Automatisations indisponibles.')
  expect(screen.queryByText(/Opération enregistrée/)).not.toBeInTheDocument()
})
