import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Demo from '../Demo'
import { isServiceName } from './data'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const service = (name: string) => screen.getByRole('heading', { name }).closest('article')!
describe('Détails services synthétiques', () => {
  it('ferme la liste de services et montre les ports sans requête', () => {
    expect(isServiceName('nginx')).toBe(true)
    expect(isServiceName('__proto__')).toBe(false)
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<Demo />)
    click('Services')
    fireEvent.click(within(service('phonenas-api')).getByRole('button', { name: 'Détails' }))
    expect(within(screen.getByRole('dialog')).getByText('4101')).toBeInTheDocument()
    click('Ports simulés')
    expect(screen.getByText(/192.0.2.20:8000/)).toBeInTheDocument()
    expect(fetch).not.toHaveBeenCalled()
  })
  it('arrête/démarre/redémarre le service avec PID et durée cohérents', () => {
    render(<Demo />)
    click('Services')
    const api = service('phonenas-api')
    fireEvent.click(within(api).getByRole('button', { name: 'Arrêter' }))
    expect(within(api).getByRole('button', { name: 'Redémarrer' })).toBeDisabled()
    fireEvent.click(within(api).getByRole('button', { name: 'Détails' }))
    click('Ports simulés')
    expect(
      screen.getByText('Service arrêté : aucun port en écoute dans ce scénario.'),
    ).toBeInTheDocument()
    click('Fermer la fenêtre')
    fireEvent.click(within(api).getByRole('button', { name: 'Démarrer' }))
    expect(api).toHaveTextContent('4102')
    fireEvent.click(within(api).getByRole('button', { name: 'Redémarrer' }))
    expect(api).toHaveTextContent('4103')
    expect(api).toHaveTextContent('0 min')
    fireEvent.click(within(api).getByRole('button', { name: 'Logs' }))
    expect(screen.getByRole('log')).toHaveTextContent('Redémarrage simulé')
    click('Fermer la fenêtre')
    click('Fichiers')
    click('Services')
    expect(service('phonenas-api')).toHaveTextContent('4103')
  })
  it('combine recherche et niveau, affiche état vide et borne cinquante entrées', () => {
    render(<Demo />)
    click('Services')
    fireEvent.click(within(service('nginx')).getByRole('button', { name: 'Logs' }))
    fireEvent.change(screen.getByLabelText('Niveau des logs'), { target: { value: 'ERROR' } })
    expect(screen.getByRole('log')).toHaveTextContent('Aucune entrée correspondante.')
    expect(screen.getByRole('button', { name: 'Exporter les logs filtrés' })).toBeDisabled()
    const addError = screen.getByRole('button', { name: 'Ajouter une erreur fictive' })
    for (let i = 0; i < 55; i++) fireEvent.click(addError)
    expect(screen.getByRole('log').children).toHaveLength(50)
    fireEvent.change(screen.getByLabelText('Rechercher dans les logs'), {
      target: { value: 'introuvable' },
    })
    expect(screen.getByRole('log')).toHaveTextContent('Aucune entrée correspondante.')
  })
  it('exporte seulement les logs filtrés et révoque le BlobURL', () => {
    vi.useFakeTimers()
    const create = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:demo-logs')
    const revoke = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    try {
      render(<Demo />)
      click('Services')
      fireEvent.click(within(service('nginx')).getByRole('button', { name: 'Logs' }))
      fireEvent.change(screen.getByLabelText('Niveau des logs'), { target: { value: 'WARN' } })
      click('Exporter les logs filtrés')
      expect(create).toHaveBeenCalledWith(expect.any(Blob))
      expect((create.mock.calls[0][0] as Blob).size).toBeGreaterThan(0)
      vi.advanceTimersByTime(1000)
      expect(revoke).toHaveBeenCalledWith('blob:demo-logs')
    } finally {
      vi.useRealTimers()
    }
  })
  it('distingue tâche batch sans port et traduit les logs en anglais', () => {
    render(<Demo />)
    click('Change language')
    click('Services')
    const batch = service('rsync-backup')
    fireEvent.click(within(batch).getByRole('button', { name: 'Start' }))
    fireEvent.click(within(batch).getByRole('button', { name: 'Details' }))
    click('Synthetic ports')
    expect(screen.getByText('Synthetic batch task: no declared port.')).toBeInTheDocument()
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Logs' }))
    expect(screen.getByRole('log')).toHaveTextContent('Simulated start')
  })
})
