import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import NotificationTestPanel from '../components/NotificationTestPanel'

afterEach(() => vi.restoreAllMocks())
function mock(role = 'admin', enabled = true) {
  const writes: unknown[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (String(input).endsWith('/auth/me')) return new Response(JSON.stringify({ role }))
    if (init?.method === 'POST') {
      writes.push(JSON.parse(String(init.body)) as unknown)
      return new Response('{"id":4,"status":"pending"}', { status: 202 })
    }
    return new Response(
      JSON.stringify({
        enabled,
        channels: { telegram: true, ntfy: false, email: false, sms: false },
        items: [],
      }),
    )
  })
  return writes
}
test('confirmation avant file, pas de fausse preuve de livraison', async () => {
  const writes = mock()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  render(<NotificationTestPanel token="mock" />)
  const button = await screen.findByRole('button', { name: 'Envoyer le test confirmé' })
  await waitFor(() => expect(button).toBeEnabled())
  fireEvent.click(button)
  await screen.findByText(/Test #4 mis en file/)
  expect(writes).toEqual([{ channel: 'telegram', confirm: true }])
  expect(window.confirm).toHaveBeenCalledOnce()
  expect(screen.queryByText('mock')).not.toBeInTheDocument()
})
test('annulation et flags off empêchent les demandes', async () => {
  const writes = mock()
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  render(<NotificationTestPanel token="mock" />)
  const button = await screen.findByRole('button', { name: 'Envoyer le test confirmé' })
  await waitFor(() => expect(button).toBeEnabled())
  fireEvent.click(button)
  expect(writes).toEqual([])
})
test('serveur off : bouton inactif', async () => {
  mock('admin', false)
  render(<NotificationTestPanel token="mock" />)
  expect(await screen.findByRole('button', { name: 'Envoyer le test confirmé' })).toBeDisabled()
})
test('opérateur sans accès au test ni historique admin', async () => {
  mock('operator')
  render(<NotificationTestPanel token="mock" />)
  await waitFor(() =>
    expect(screen.queryByRole('region', { name: 'Test de notification' })).not.toBeInTheDocument(),
  )
  expect(globalThis.fetch).toHaveBeenCalledTimes(1)
})
test('erreur de transport affichée, jamais convertie en succès', async () => {
  vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))
  render(<NotificationTestPanel token="mock" />)
  await screen.findByText('Tests de notification indisponibles.')
  expect(screen.queryByRole('button', { name: 'Envoyer le test confirmé' })).not.toBeInTheDocument()
})
