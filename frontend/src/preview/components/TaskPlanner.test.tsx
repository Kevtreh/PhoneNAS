import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import TaskPlanner from './TaskPlanner'
import Demo from '../Demo'
afterEach(cleanup)
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
describe('Planification mock', () => {
  it('refuse les doublons et conserve une nouvelle tâche en mémoire', () => {
    render(<TaskPlanner english onEvent={vi.fn()} />)
    click('Schedule task')
    expect(screen.getByRole('button', { name: 'Add synthetic task' })).toBeDisabled()
    fireEvent.change(screen.getByLabelText('Illustrative daily time'), {
      target: { value: '04:00' },
    })
    click('Add synthetic task')
    expect(screen.getByRole('button', { name: 'Simulate task 2' })).toBeEnabled()
  })
  it('met en pause, confirme ou annule une simulation sans fetch', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<TaskPlanner english onEvent={vi.fn()} />)
    click('Enable task 1')
    expect(screen.getByRole('button', { name: 'Simulate task 1' })).toBeDisabled()
    click('Enable task 1')
    click('Simulate task 1')
    click('Cancel')
    expect(screen.getByRole('log')).toHaveTextContent('No simulations executed.')
    click('Simulate task 1')
    click('Confirm')
    expect(screen.getByRole('log')).toHaveTextContent('no actual effect')
    expect(fetch).not.toHaveBeenCalled()
    fetch.mockRestore()
  })
  it('borne l’historique et retire uniquement après confirmation', () => {
    render(<TaskPlanner english={false} onEvent={vi.fn()} />)
    for (let i = 0; i < 11; i++) {
      click('Simuler la tâche 1')
      click('Confirmer')
    }
    expect(screen.getByRole('log').children).toHaveLength(10)
    click('Retirer la tâche 1')
    click('Annuler')
    expect(screen.getByRole('button', { name: 'Simuler la tâche 1' })).toBeEnabled()
    click('Retirer la tâche 1')
    click('Confirmer')
    expect(screen.getByText('Aucune tâche fictive. Ajoutez un exemple.')).toBeInTheDocument()
  })
  it('garde l’état lors du changement de rubrique et traduit les libellés', () => {
    render(<Demo />)
    click('Maintenance')
    click('Activer la tâche 1')
    click('Réseau')
    click('Maintenance')
    expect(screen.getByRole('button', { name: 'Simuler la tâche 1' })).toBeDisabled()
    click('Change language')
    expect(screen.getByText('Synthetic scheduled tasks')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Simulate task 1' })).toBeDisabled()
  })
})
