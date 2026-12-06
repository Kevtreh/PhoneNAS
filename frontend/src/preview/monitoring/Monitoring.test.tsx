import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Demo from '../Demo'
import {
  metrics,
  periods,
  sampleSeries,
  segments,
  seriesCsv,
  summarize,
  type Metric,
  type Period,
} from './series'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
describe('Monitoring synthétique déterministe', () => {
  it('génère des données bornées par métrique et période avec temps relatifs cohérents', () => {
    for (const metric of Object.keys(metrics) as Metric[])
      for (const period of Object.keys(periods) as Period[]) {
        const points = sampleSeries(metric, period)
        expect(points).toHaveLength(48)
        expect(points[0].offsetSeconds).toBe(-periods[period])
        expect(points[47].offsetSeconds).toBe(0)
        expect(
          points.every((p) => p.value === null || (p.value >= 0 && p.value <= metrics[metric].max)),
        ).toBe(true)
        expect(points).toEqual(sampleSeries(metric, period))
      }
    expect(sampleSeries('cpu', '1h')).not.toEqual(sampleSeries('cpu', '30d'))
  })
  it('préserve les lacunes dans statistiques, segments et CSV', () => {
    const points = sampleSeries('temperature', '24h')
    expect(summarize(points).missing).toBeGreaterThan(0)
    expect(segments(points).length).toBeGreaterThan(1)
    expect(
      segments(points)
        .flat()
        .every((p) => p.value !== null),
    ).toBe(true)
    const selected = points.slice(0, 12)
    const csv = seriesCsv('temperature', '24h', selected).split('\n')
    expect(csv).toHaveLength(13)
    expect(csv.some((row) => row.endsWith(',,unavailable'))).toBe(true)
    expect(summarize(sampleSeries('temperature', '1h', true))).toEqual({
      available: 0,
      missing: 48,
      min: null,
      max: null,
      mean: null,
    })
  })
  it('différencie Monitoring de la vue d’ensemble sans fetch', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<Demo />)
    expect(screen.getByRole('heading', { name: 'Santé du système' })).toBeVisible()
    expect(
      screen.queryByRole('heading', { name: 'Exploration des métriques fictives' }),
    ).not.toBeInTheDocument()
    click('Monitoring')
    expect(
      screen.getByRole('heading', { name: 'Exploration des métriques fictives' }),
    ).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'Santé du système' })).not.toBeInTheDocument()
    expect(fetch).not.toHaveBeenCalled()
  })
  it('borne le zoom et synchronise métrique/période/tableau en conservant la sélection', () => {
    render(<Demo />)
    click('Monitoring')
    fireEvent.change(screen.getByLabelText('Métrique à explorer'), {
      target: { value: 'temperature' },
    })
    fireEvent.change(screen.getByLabelText('Fenêtre de zoom (points)'), { target: { value: '12' } })
    fireEvent.change(screen.getByRole('slider'), { target: { value: '36' } })
    click('Afficher le tableau accessible')
    expect(
      within(screen.getByRole('region', { name: 'Tableau des échantillons' })).getAllByRole('row'),
    ).toHaveLength(13)
    expect(
      screen.getByText('Points affichés : 37–48 / 48 · Valeurs disponibles : 11 / 12'),
    ).toBeInTheDocument()
    click('Services')
    click('Monitoring')
    expect(screen.getByLabelText('Métrique à explorer')).toHaveValue('temperature')
    fireEvent.change(screen.getByLabelText('Fenêtre de zoom (points)'), { target: { value: '48' } })
    expect(screen.getByRole('slider')).toBeDisabled()
    expect(screen.getByRole('slider')).toHaveValue('0')
    fireEvent.change(screen.getByLabelText('Période fictive'), { target: { value: '1h' } })
    expect(
      within(screen.getByRole('region', { name: 'Tableau des échantillons' })).getByText('-3600'),
    ).toBeInTheDocument()
  })
  it('affiche indisponible plutôt que zéro et traduit les contrôles', () => {
    render(<Demo />)
    click('Monitoring')
    fireEvent.click(screen.getByLabelText('Simuler un capteur indisponible'))
    expect(screen.queryByRole('img', { name: /Courbe fictive/ })).not.toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('pas égales à zéro')
    click('Change language')
    expect(screen.getByLabelText('Metric to explore')).toBeInTheDocument()
    expect(
      within(screen.getByRole('region', { name: 'Selection analysis' })).getAllByText(
        'Unavailable',
      ),
    ).toHaveLength(3)
  })
})
