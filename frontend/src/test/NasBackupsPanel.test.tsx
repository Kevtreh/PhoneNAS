import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import NasBackupsPanel from '../components/NasBackupsPanel'

afterEach(() => vi.restoreAllMocks())

function server(role = 'operator', enabled = true) {
  const commands: unknown[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (String(input).endsWith('/auth/me')) return new Response(JSON.stringify({ role }))
    if (init?.method === 'POST') {
      commands.push(JSON.parse(String(init.body)) as unknown)
      return new Response(JSON.stringify({ id: 'new-run', status: 'ok' }))
    }
    if (String(input).endsWith('/runs'))
      return new Response(
        JSON.stringify([
          {
            id: 'a'.repeat(48),
            profile: 'daily',
            operation: 'backup',
            status: 'ok',
            started_at: '2026-11-30',
            bytes: 8,
          },
        ]),
      )
    return new Response(
      JSON.stringify({
        enabled,
        profiles: [
          {
            name: 'daily',
            root: 'private',
            path: 'source',
            cron: '0 3 * * *',
            enabled: true,
            max_bytes: 64,
          },
        ],
      }),
    )
  })
  return commands
}

test('sauvegarde et restauration explicites, pas de commande libre', async () => {
  const commands = server()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  render(<NasBackupsPanel token="private-access" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire les profils et rapports' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Sauvegarder daily' }))
  await screen.findByText(/Rapport new-run : ok/)
  expect(commands).toEqual([{ operation: 'backup', snapshot: '', destination: '', confirm: true }])
  fireEvent.change(screen.getByLabelText(/Nouveau dossier de restauration/), {
    target: { value: 'restored' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Restaurer ' + 'a'.repeat(48) }))
  await screen.findByText(/Rapport new-run : ok/)
  expect(commands[1]).toEqual({
    operation: 'restore',
    snapshot: 'a'.repeat(48),
    destination: 'restored',
    confirm: true,
  })
  expect(screen.queryByText('private-access')).not.toBeInTheDocument()
})

test('annulation sans mutation, lecteur sans commandes', async () => {
  const commands = server()
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  const view = render(<NasBackupsPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire les profils et rapports' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Sauvegarder daily' }))
  expect(commands).toEqual([])
  view.unmount()
  vi.restoreAllMocks()
  server('reader')
  render(<NasBackupsPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire les profils et rapports' }))
  await screen.findByText(/daily — private/)
  expect(screen.queryByRole('button', { name: 'Sauvegarder daily' })).not.toBeInTheDocument()
})
