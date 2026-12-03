import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import NasPanel from '../components/NasPanel'

afterEach(() => vi.restoreAllMocks())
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
