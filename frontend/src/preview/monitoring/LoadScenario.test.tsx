import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import LoadScenario from './LoadScenario'
import Demo from '../Demo'
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
describe('Lecture mock et séparation des vues', () => {
  it('cache les résultats en échec et chargement, puis permet retry sans réseau', () => {
    vi.useFakeTimers()
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(
      <LoadScenario english={false}>
        <button>Exporter sélection</button>
      </LoadScenario>,
    )
    click('Simuler un échec de lecture')
    expect(screen.getByRole('alert')).toHaveTextContent('Aucune donnée')
    expect(screen.getByText('Exporter sélection')).not.toBeVisible()
    click('Réessayer la lecture')
    expect(screen.getByRole('status')).toHaveTextContent('Chargement')
    expect(screen.getByRole('button', { name: 'Recharger les échantillons' })).toBeDisabled()
    act(() => vi.advanceTimersByTime(600))
    expect(screen.getByText('Exporter sélection')).toBeVisible()
    expect(fetch).not.toHaveBeenCalled()
  })
  it('annule le timer au changement de scénario et au démontage, traduit les refus', () => {
    vi.useFakeTimers()
    const scheduled = vi.spyOn(window, 'setTimeout')
    const cleared = vi.spyOn(window, 'clearTimeout')
    const view = render(
      <LoadScenario english>
        <p>samples</p>
      </LoadScenario>,
    )
    click('Reload samples')
    click('Simulate a read failure')
    act(() => vi.advanceTimersByTime(1000))
    expect(screen.getByRole('alert')).toHaveTextContent('No data changed')
    click('Cancel and return to samples')
    expect(screen.getByText('samples')).toBeVisible()
    click('Reload samples')
    const timerIndex = scheduled.mock.calls.map((call) => call[1]).lastIndexOf(600)
    const pendingRead = scheduled.mock.results[timerIndex].value
    view.unmount()
    expect(cleared).toHaveBeenCalledWith(pendingRead)
  })
  it('oriente le focus sur le titre après navigation, conserve sélection et explique les sources distinctes', () => {
    render(<Demo />)
    expect(screen.getByText(/Seule la carte CPU est animée/)).toBeVisible()
    click('Explorer dans Monitoring')
    expect(screen.getByRole('heading', { level: 1, name: 'Monitoring' })).toHaveFocus()
    expect(screen.getByText(/jeu fixe indépendant/)).toBeVisible()
    fireEvent.change(screen.getByLabelText('Métrique à explorer'), { target: { value: 'battery' } })
    click('Revenir à la Vue d’ensemble')
    expect(screen.getByRole('heading', { level: 1, name: 'Vue d’ensemble' })).toHaveFocus()
    click('Explorer dans Monitoring')
    expect(screen.getByLabelText('Métrique à explorer')).toHaveValue('battery')
  })
})
