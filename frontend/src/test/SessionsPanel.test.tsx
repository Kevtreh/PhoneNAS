import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import SessionsPanel from '../components/SessionsPanel'

afterEach(() => vi.restoreAllMocks())

test('catalogue privé et révocation courante confirmée sans réutiliser le bearer', async () => {
  const deletes: string[] = []
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (init?.method === 'DELETE') {
      deletes.push(String(input))
      return new Response(null, { status: 204 })
    }
    return new Response('{"items":[{"id":"session-id","expires_at":"2026-12-01","current":true}]}')
  })
  render(<SessionsPanel token="private-access" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire mes sessions' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Révoquer la session courante' }))
  await screen.findByText('Session courante révoquée. Reconnectez-vous.')
  expect(deletes).toEqual(['/api/v1/auth/sessions/session-id'])
  expect(screen.queryByText('private-access')).not.toBeInTheDocument()
})

test('annuler ne révoque rien', async () => {
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  const fetch = vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValue(
      new Response('{"items":[{"id":"other","expires_at":"2026-12-01","current":false}]}'),
    )
  render(<SessionsPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire mes sessions' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Révoquer other' }))
  expect(fetch).toHaveBeenCalledTimes(1)
})
