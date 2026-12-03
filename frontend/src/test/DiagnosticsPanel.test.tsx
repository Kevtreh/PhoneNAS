import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import DiagnosticsPanel from '../components/DiagnosticsPanel'

afterEach(() => vi.restoreAllMocks())
test('sondes inconnues et prévision insuffisante sans faux conseil', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(
    async (input) =>
      new Response(
        JSON.stringify(
          String(input).endsWith('/health-checks')
            ? {
                enabled: false,
                stale: true,
                items: [{ name: 'web', kind: 'http', healthy: null }],
              }
            : {
                sample_stale: true,
                battery_history_sufficient: false,
                recommendations: [],
                storage: [
                  {
                    source: 'storage',
                    forecast: {
                      days_until_full: null,
                      r_squared: null,
                      reason: 'insufficient_data',
                    },
                  },
                ],
              },
        ),
      ),
  )
  render(<DiagnosticsPanel token="private-token" />)
  expect(fetch).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Lire sondes et recommandations' }))
  await screen.findByText('web (http) : inconnu')
  expect(screen.getByText(/prévision indisponible/)).toBeInTheDocument()
  expect(screen.getByText(/Critère batterie pleine 72 h non établi/)).toBeInTheDocument()
  expect(screen.queryByText('private-token')).not.toBeInTheDocument()
})
test('processus sans identité sensible et sans bouton destructif', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(
      JSON.stringify({
        status: 'partial',
        sample_window_s: 0.1,
        items: [
          {
            pid: 42,
            cpu_percent_one_core: null,
            rss_bytes: 1024,
            suggestion: 'Aucune action suggérée.',
          },
        ],
      }),
    ),
  )
  render(<DiagnosticsPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Examiner les processus locaux' }))
  await screen.findByText(/PID 42 — CPU inconnu/)
  expect(screen.queryByRole('button', { name: /kill|arrêter|supprimer/i })).not.toBeInTheDocument()
})
test('accès refusé n’invente aucun résultat', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 403 }))
  render(<DiagnosticsPanel token="mock" />)
  fireEvent.click(screen.getByRole('button', { name: 'Examiner les processus locaux' }))
  await screen.findByText(/Diagnostic indisponible ou accès refusé/)
  expect(screen.queryByRole('heading', { name: 'Processus gourmands' })).not.toBeInTheDocument()
})
