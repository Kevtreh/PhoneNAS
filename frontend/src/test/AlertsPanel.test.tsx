import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import AlertsPanel from '../components/AlertsPanel'

afterEach(() => vi.restoreAllMocks())
function mock(role = 'admin') {
  const calls: { url: string; init?: RequestInit }[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = String(input)
    calls.push({ url, init })
    if (url.endsWith('/auth/me')) return new Response(JSON.stringify({ role }))
    if (url.endsWith('/channels')) return new Response('{"enabled":false}')
    if (init?.method) return new Response('{}')
    if (url.endsWith('/rules')) return new Response('[]')
    return new Response(
      '[{"id":7,"metric_key":"battery.temperature_c","severity":"critical","status":"open","opened_at":"2026-11-30"}]',
    )
  })
  return calls
}
test('création explicite désactivée, paramètres structurés, sans secret', async () => {
  const calls = mock()
  render(<AlertsPanel token="mock-access" />)
  fireEvent.change(await screen.findByLabelText('Nom de règle'), {
    target: { value: 'temperature' },
  })
  fireEvent.change(screen.getByLabelText('Métrique provider.key'), {
    target: { value: 'battery.temperature_c' },
  })
  fireEvent.change(screen.getByLabelText('Hystérésis'), { target: { value: '3' } })
  fireEvent.click(screen.getByRole('button', { name: 'Enregistrer la règle' }))
  await screen.findByText('Opération confirmée par le serveur.')
  const post = calls.find((call) => call.init?.method === 'POST')
  expect(post?.url).toBe('/api/v1/alerts/rules')
  expect(JSON.parse(String(post?.init?.body))).toMatchObject({
    name: 'temperature',
    enabled: false,
    hysteresis: 3,
    channels: [],
  })
  expect(screen.queryByText('mock-access')).not.toBeInTheDocument()
})
test('lecteur sans mutations, filtre transmis au serveur', async () => {
  const calls = mock('reader')
  render(<AlertsPanel token="reader" />)
  await screen.findByText(/#7 — battery.temperature_c/)
  expect(screen.queryByRole('button', { name: 'Enregistrer la règle' })).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Acquitter #7' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('État'), { target: { value: 'resolved' } })
  await waitFor(() => expect(calls.some((call) => call.url.includes('status=resolved'))).toBe(true))
})
test('opérateur peut acquitter, résolution exige confirmation', async () => {
  const calls = mock('operator')
  vi.spyOn(window, 'confirm').mockReturnValue(false)
  render(<AlertsPanel token="operator" />)
  fireEvent.click(await screen.findByRole('button', { name: 'Acquitter #7' }))
  await screen.findByText('Opération confirmée par le serveur.')
  expect(calls.some((call) => call.url.endsWith('/7/ack') && call.init?.method === 'POST')).toBe(
    true,
  )
  fireEvent.click(screen.getByRole('button', { name: 'Résoudre #7' }))
  expect(calls.some((call) => call.url.endsWith('/7/resolve'))).toBe(false)
})
test('erreur réseau explicite, aucune réussite inventée', async () => {
  vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))
  render(<AlertsPanel token="mock" />)
  await screen.findByText('Alertes indisponibles. Réessayer avec Actualiser.')
})
