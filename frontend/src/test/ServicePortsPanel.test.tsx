import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import ServicePortsPanel from '../components/ServicePortsPanel'

afterEach(() => vi.restoreAllMocks())
test('inventaire explicite et diagnostic partiel sans fausse absence', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(
      JSON.stringify({
        status: 'partial',
        timestamp: '2026-11-30T00:00:00Z',
        service_sample_stale: true,
        unresolved_services: ['sshd'],
        items: [
          { protocol: 'tcp', family: 'ipv4', port: 8022, binding: 'wildcard', services: ['sshd'] },
          { protocol: 'udp', family: 'ipv6', port: 53, binding: 'specific', services: [] },
        ],
      }),
    ),
  )
  render(<ServicePortsPanel token="private-token" />)
  expect(fetch).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Lire les ports locaux' }))
  await screen.findByText(/État : partial/)
  expect(screen.getByText(/rattachement désactivé/)).toBeInTheDocument()
  expect(screen.getByText(/Non attribué$/)).toBeInTheDocument()
  expect(screen.queryByText('private-token')).not.toBeInTheDocument()
})
test('accès refusé ne devient pas une liste vide valide', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 403 }))
  render(<ServicePortsPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Lire les ports locaux' }))
  await screen.findByText(/Inventaire indisponible ou accès refusé/)
  expect(screen.queryByText(/État :/)).not.toBeInTheDocument()
})
