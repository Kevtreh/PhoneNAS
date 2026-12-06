import { MemoryRouter } from 'react-router-dom'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import Dashboard from '../pages/Dashboard'
import HistoryChart from '../components/HistoryChart'

const sample = {
  timestamp: '2026-11-30T12:00:00Z',
  metrics: { cpu: { usage_percent: 25 }, memory: { free_bytes: 1073741824 } },
}
afterEach(() => {
  vi.restoreAllMocks()
})

test('recette fonctionnelle mock : login → SSE/historique/services arrêtés → logout', async () => {
  const requests: string[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input)
    requests.push(url)
    if (url.endsWith('/auth/login'))
      return new Response(JSON.stringify({ access_token: 'mock-access' }))
    if (url.endsWith('/auth/me')) return new Response(JSON.stringify({ id: 2, role: 'reader' }))
    if (url.endsWith('/system/stream'))
      return new Response(`data: ${JSON.stringify(sample)}\n\n`, {
        headers: { 'Content-Type': 'text/event-stream' },
      })
    if (url.includes('/system/metrics')) return new Response(JSON.stringify([sample]))
    if (url.endsWith('/services/events'))
      return new Response(
        JSON.stringify([
          { id: 1, ts: sample.timestamp, name: 'test-api', state: 'down', previous_state: 'up' },
        ]),
      )
    if (url.endsWith('/services'))
      return new Response(
        JSON.stringify({
          items: [{ name: 'test-api', state: 'down', pid: null, uptime_s: 10 }],
          stale: false,
        }),
      )
    if (url.endsWith('/auth/logout')) return new Response(null, { status: 204 })
    return new Response(null, { status: 404 })
  })
  render(
    <MemoryRouter>
      <Dashboard />
    </MemoryRouter>,
  )
  fireEvent.change(await screen.findByLabelText('Utilisateur'), { target: { value: 'reader' } })
  fireEvent.change(screen.getByLabelText('Mot de passe'), { target: { value: 'test-password' } })
  fireEvent.click(screen.getByRole('button', { name: 'Se connecter' }))
  expect(await screen.findByText('Un service supervisé est arrêté.')).toBeInTheDocument()
  expect(
    await screen.findByRole('img', { name: /Historique cpu.usage_percent/ }),
  ).toBeInTheDocument()
  await waitFor(() => {
    expect(screen.getByText('25.0')).toBeInTheDocument()
  })
  expect(screen.queryByRole('heading', { name: 'Gestion des comptes' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Période'), { target: { value: '720' } })
  await waitFor(() => {
    expect(requests).toContain('/api/v1/system/metrics?hours=720')
  })
  fireEvent.click(screen.getByRole('button', { name: 'Déconnexion' }))
  expect(await screen.findByRole('heading', { name: 'Connexion sécurisée' })).toBeInTheDocument()
})

test('zoom clavier et sélection de métrique', () => {
  render(
    <HistoryChart
      history={[sample, { ...sample, timestamp: '2026-11-30T13:00:00Z' }]}
      hours="24"
      onHours={() => {}}
      onDownload={() => {}}
    />,
  )
  const range = screen.getByLabelText(/Début du zoom/)
  fireEvent.change(range, { target: { value: '50' } })
  expect(screen.getByRole('img', { name: /zoom de 50 à 100/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Réinitialiser le zoom' }))
  expect(range).toHaveValue('0')
  fireEvent.change(screen.getByLabelText('Métrique'), { target: { value: 'memory.free_bytes' } })
  expect(screen.getByRole('img', { name: /Historique memory.free_bytes/ })).toBeInTheDocument()
})
