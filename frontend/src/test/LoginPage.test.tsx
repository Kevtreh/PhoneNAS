import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import LoginPage from '../pages/LoginPage'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
it.each([false, true])(
  'submits remember=%s without persisting tokens in storage',
  async (remember) => {
    const fetch = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValue(new Response(JSON.stringify({ access_token: 'access' })))
    const onLogin = vi.fn()
    render(<LoginPage onLogin={onLogin} error="" />)
    fireEvent.change(screen.getByLabelText('Utilisateur'), { target: { value: 'admin' } })
    fireEvent.change(screen.getByLabelText('Mot de passe'), {
      target: { value: 'private-password' },
    })
    if (remember) fireEvent.click(screen.getByLabelText('Rester connecté'))
    fireEvent.click(screen.getByRole('button', { name: 'Se connecter' }))
    await waitFor(() => expect(onLogin).toHaveBeenCalledWith('access'))
    expect(JSON.parse(String(fetch.mock.calls[0][1]?.body)).remember_me).toBe(remember)
    expect(screen.getByLabelText('Mot de passe')).toHaveValue('')
  },
)
