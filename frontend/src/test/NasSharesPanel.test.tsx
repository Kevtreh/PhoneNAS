import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import NasSharesPanel from '../components/NasSharesPanel'
import SharedFile from '../pages/SharedFile'

afterEach(() => {
  vi.restoreAllMocks()
  window.history.replaceState(null, '', '/')
})

function catalog(role = 'operator') {
  const writes: unknown[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input)
    if (path.endsWith('/auth/me')) return new Response(JSON.stringify({ role }))
    if (init?.method === 'POST') {
      writes.push(JSON.parse(String(init.body)) as unknown)
      return new Response(JSON.stringify({ fragment: 'A'.repeat(43) }))
    }
    return new Response('{"enabled":true,"items":[]}')
  })
  return writes
}

test('création confirmée seulement, secret masquable et pas de mot de passe renvoyé', async () => {
  const writes = catalog()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  render(<NasSharesPanel token="private-access" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire mes partages' }))
  fireEvent.change(await screen.findByLabelText('Alias de racine'), { target: { value: 'docs' } })
  fireEvent.change(screen.getByLabelText('Chemin relatif du fichier'), {
    target: { value: 'a.txt' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Créer le lien confirmé' }))
  const link = await screen.findByRole('link')
  expect(link.getAttribute('href')).toContain('/shared#' + 'A'.repeat(43))
  expect(writes).toEqual([
    {
      root: 'docs',
      path: 'a.txt',
      expires_s: 3600,
      max_downloads: 1,
      password: null,
      confirm: true,
    },
  ])
  fireEvent.click(screen.getByRole('button', { name: 'Masquer le lien' }))
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
  expect(screen.queryByText('private-access')).not.toBeInTheDocument()
})

test('annuler la confirmation ne crée rien et lecteur sans formulaire', async () => {
  const writes = catalog()
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  const view = render(<NasSharesPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire mes partages' }))
  await screen.findByLabelText('Alias de racine')
  fireEvent.submit(screen.getByRole('button', { name: 'Créer le lien confirmé' }).closest('form')!)
  expect(writes).toEqual([])
  view.unmount()
  vi.restoreAllMocks()
  catalog('reader')
  render(<NasSharesPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire mes partages' }))
  await screen.findByText(/Gestion des partages réservée/)
  expect(screen.queryByLabelText('Alias de racine')).not.toBeInTheDocument()
})

test('destinataire efface le fragment et ne met le secret que dans un POST explicite', async () => {
  const secret = 'A'.repeat(43)
  window.history.replaceState(null, '', '/shared#' + secret)
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 404 }))
  render(<SharedFile />)
  await waitFor(() => expect(window.location.hash).toBe(''))
  expect(fetch).not.toHaveBeenCalled()
  expect(screen.queryByText(secret)).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Télécharger le fichier partagé' }))
  await screen.findByText('Partage indisponible, expiré ou accès refusé.')
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/nas/shares/download',
    expect.objectContaining({
      method: 'POST',
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
      body: JSON.stringify({ token: secret, password: '' }),
    }),
  )
})

test('lien absent ne déclenche pas de requête', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch')
  render(<SharedFile />)
  fireEvent.click(screen.getByRole('button', { name: 'Télécharger le fichier partagé' }))
  await screen.findByText(/Lien absent ou invalide/)
  expect(fetch).not.toHaveBeenCalled()
})
