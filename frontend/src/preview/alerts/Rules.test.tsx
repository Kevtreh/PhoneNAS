import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Demo from '../Demo'
import { evaluateRule, validRule, type Rule } from './rules'
const rule: Rule = {
  id: 1,
  metric: 'cpu',
  operator: 'ge',
  threshold: 85,
  duration: 60,
  severity: 'critical',
  enabled: true,
}
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
describe('Évaluation fermée des scénarios', () => {
  it('respecte seuil, durée, résolution et pause', () => {
    expect(evaluateRule(rule, 85, 60)).toBe('trigger')
    expect(evaluateRule(rule, 90, 59)).toBe('pending')
    expect(evaluateRule(rule, 84, 100)).toBe('clear')
    expect(evaluateRule({ ...rule, enabled: false }, 90, 60)).toBe('paused')
    expect(evaluateRule({ ...rule, operator: 'le' }, 85, 60)).toBe('trigger')
  })
  it('refuse les bornes dépassées et valeurs non finies', () => {
    for (const value of [NaN, Infinity, -1, 101])
      expect(evaluateRule(rule, value, 60)).toBe('invalid')
    for (const elapsed of [-1, 3601, 0.5, NaN])
      expect(evaluateRule(rule, 90, elapsed)).toBe('invalid')
    expect(validRule({ ...rule, metric: 'battery-temperature', threshold: 81 })).toBe(false)
    expect(validRule({ ...rule, duration: 3600, threshold: 100 })).toBe(true)
  })
})
describe('Alertes mock intégrées', () => {
  it('crée une règle valide et refuse les champs vides et doublons', () => {
    render(<Demo />)
    click('Alertes')
    click('Ajouter une règle')
    fireEvent.change(screen.getByLabelText('Seuil'), { target: { value: '' } })
    expect(screen.getByRole('button', { name: 'Créer la règle fictive' })).toBeDisabled()
    fireEvent.change(screen.getByLabelText('Seuil'), { target: { value: '85' } })
    click('Créer la règle fictive')
    expect(screen.getByRole('button', { name: 'Tester la règle 2' })).toBeEnabled()
    click('Ajouter une règle')
    expect(screen.getByRole('button', { name: 'Créer la règle fictive' })).toBeDisabled()
    click('Annuler')
    click('Services')
    click('Alertes')
    expect(screen.getByRole('button', { name: 'Tester la règle 2' })).toBeEnabled()
  })
  it('teste durée, dédoublonnage, résolution et nouvel épisode sans envoi', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<Demo />)
    click('Alertes')
    click('Tester la règle 1')
    fireEvent.change(screen.getByLabelText('Durée de test (secondes)'), { target: { value: '59' } })
    click('Évaluer sans envoi')
    expect(screen.queryByText('Alerte de règle fictive')).not.toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Durée de test (secondes)'), { target: { value: '60' } })
    click('Évaluer sans envoi')
    click('Évaluer sans envoi')
    expect(screen.getAllByText('Alerte de règle fictive')).toHaveLength(1)
    fireEvent.change(screen.getByLabelText('Valeur de test'), { target: { value: '30' } })
    click('Évaluer sans envoi')
    expect(screen.getByRole('button', { name: 'Résolue' })).toBeDisabled()
    fireEvent.change(screen.getByLabelText('Valeur de test'), { target: { value: '45' } })
    click('Évaluer sans envoi')
    expect(screen.getAllByText('Alerte de règle fictive')).toHaveLength(2)
    expect(fetch).not.toHaveBeenCalled()
  })
  it('filtre par état et sévérité sans confondre identifiants et indices', () => {
    render(<Demo />)
    click('Alertes')
    fireEvent.change(screen.getByLabelText('Sévérité des alertes'), {
      target: { value: 'warning' },
    })
    click('Acquitter')
    fireEvent.change(screen.getByLabelText('État des alertes'), {
      target: { value: 'acknowledged' },
    })
    const article = screen.getByText('Température batterie élevée').closest('article')!
    fireEvent.click(within(article).getByRole('button', { name: 'Résoudre' }))
    expect(
      screen.getByText('Aucune alerte correspondante. Modifiez les filtres.'),
    ).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('État des alertes'), { target: { value: 'resolved' } })
    expect(screen.getByText('Température batterie élevée')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Rechercher les alertes'), {
      target: { value: 'introuvable' },
    })
    expect(
      screen.getByText('Aucune alerte correspondante. Modifiez les filtres.'),
    ).toBeInTheDocument()
  })
  it('la pause résout son épisode et les libellés changent en anglais', () => {
    render(<Demo />)
    click('Alertes')
    click('Tester la règle 1')
    click('Évaluer sans envoi')
    click('Fermer la fenêtre')
    click('Basculer la règle 1')
    expect(screen.getByRole('button', { name: 'Résolue' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Tester la règle 1' })).toBeDisabled()
    click('Change language')
    expect(screen.getByText('Synthetic rule alert')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Test rule 1' })).toBeDisabled()
  })
})
