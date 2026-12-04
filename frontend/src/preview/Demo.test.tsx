import { fireEvent, render, screen, cleanup } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Demo from './Demo'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('Démo isolée PhoneNAS', () => {
  it('affiche toutes les rubriques sans requête réseau', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<Demo />)
    for (const name of [
      'Monitoring',
      'Services',
      'Fichiers',
      'Alertes',
      'Sécurité',
      'Réseau',
      'Maintenance',
    ]) {
      fireEvent.click(screen.getByRole('button', { name }))
    }
    expect(fetch).not.toHaveBeenCalled()
    expect(screen.getByText(/Aucune action sur votre téléphone/)).toBeInTheDocument()
  })
  it('modifie les services uniquement en mémoire', () => {
    render(<Demo />)
    fireEvent.click(screen.getByRole('button', { name: 'Services' }))
    fireEvent.click(screen.getAllByRole('button', { name: 'Arrêter' })[0])
    expect(screen.getAllByText('Arrêté')).toHaveLength(2)
    expect(screen.getByRole('status')).toHaveTextContent('simulation')
  })
  it('déplace puis restaure un fichier fictif', () => {
    render(<Demo />)
    fireEvent.click(screen.getByRole('button', { name: 'Fichiers' }))
    fireEvent.click(screen.getByRole('button', { name: 'Actions pour Bienvenue.txt' }))
    fireEvent.click(screen.getByRole('button', { name: /^Corbeille$/ }))
    expect(screen.getByRole('button', { name: 'Corbeille (1)' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Corbeille (1)' }))
    fireEvent.click(screen.getByRole('button', { name: 'Restaurer' }))
    expect(screen.getByRole('button', { name: 'Corbeille (0)' })).toBeInTheDocument()
  })
  it('simule exposition et révocation sans fournisseur réel', () => {
    render(<Demo />)
    fireEvent.click(screen.getByRole('button', { name: 'Sécurité' }))
    fireEvent.click(screen.getByRole('button', { name: 'Simuler / retirer un écart' }))
    expect(screen.getByText(/port 8080 inattendu/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Révoquer' }))
    expect(screen.getByRole('button', { name: 'Révoquer' })).toBeDisabled()
  })
  it('bascule la navigation anglais/français et acquitte les alertes', () => {
    render(<Demo />)
    fireEvent.click(screen.getByRole('button', { name: 'Change language' }))
    fireEvent.click(screen.getByRole('button', { name: 'Alerts' }))
    fireEvent.click(screen.getAllByRole('button', { name: 'Acknowledge' })[0])
    expect(screen.getByRole('button', { name: 'Acknowledged' })).toBeDisabled()
  })
})
