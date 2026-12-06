import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import UsersPanel from '../components/UsersPanel'

afterEach(() => {
  vi.restoreAllMocks()
})

test('admin : liste sans secret et création de compte', async () => {
  const users = [{ id: 1, username: 'admin', role: 'admin', is_active: true }]
  const spy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (String(input).endsWith('/auth/me')) return new Response(JSON.stringify(users[0]))
    if (init?.method === 'POST') {
      const data = JSON.parse(String(init.body)) as { username: string; role: string }
      users.push({ id: 2, username: data.username, role: data.role, is_active: true })
      return new Response(JSON.stringify(users[1]), { status: 201 })
    }
    return new Response(JSON.stringify(users))
  })
  render(<UsersPanel token="mock-access" />)
  expect(await screen.findByRole('heading', { name: 'Gestion des comptes' })).toBeInTheDocument()
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Désactiver' })).toBeDisabled()
  fireEvent.change(screen.getByLabelText('Nouveau compte'), { target: { value: 'lecteur' } })
  fireEvent.change(screen.getByLabelText('Mot de passe initial'), {
    target: { value: 'long-test-password' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Créer le compte' }))
  expect(await screen.findByText('lecteur')).toBeInTheDocument()
  expect(screen.getByLabelText('Mot de passe initial')).toHaveValue('')
  expect(spy).toHaveBeenCalled()
})

test('un lecteur ne charge pas la liste administrateur', async () => {
  const spy = vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValue(new Response(JSON.stringify({ id: 2, role: 'reader' })))
  render(<UsersPanel token="mock-access" />)
  await waitFor(() => {
    expect(spy).toHaveBeenCalledTimes(1)
  })
  expect(screen.queryByRole('heading', { name: 'Gestion des comptes' })).not.toBeInTheDocument()
})
