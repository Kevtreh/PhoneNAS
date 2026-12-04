import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import Dashboard from '../pages/Dashboard'

afterEach(() => vi.restoreAllMocks())

test('login transmet le facteur seulement dans le corps POST explicite', async () => {
  const fetch = vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValue(new Response('{"detail":"Identifiants invalides"}', { status: 401 }))
  render(<Dashboard />)
  fireEvent.change(screen.getByLabelText('Utilisateur'), { target: { value: 'admin' } })
  fireEvent.change(screen.getByLabelText('Mot de passe'), { target: { value: 'test-password' } })
  fireEvent.change(screen.getByLabelText('Code TOTP (si configuré)'), {
    target: { value: '123456' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Se connecter' }))
  await screen.findByText('Connexion refusée')
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/auth/login',
    expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ username: 'admin', password: 'test-password', otp: '123456' }),
    }),
  )
  expect(fetch).toHaveBeenCalledTimes(1)
})
