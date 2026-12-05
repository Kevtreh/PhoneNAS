import { act, cleanup, fireEvent, render, renderHook, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import AccessProvider from './AccessProvider'
import { allowed, policy, type Action } from './policy'
import { useAccess, type Access } from './context'
import { useProtectedState } from './useProtectedState'
import CleanupPanel from '../components/CleanupPanel'
import Demo from '../Demo'
import { useFileWorkspace } from '../files/useFileWorkspace'
import { useHotspot } from '../network/useHotspot'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const role = (value: string) =>
  fireEvent.change(screen.getByLabelText('Rôle de démonstration'), { target: { value } })
describe('Permissions mock centrales', () => {
  it('applique la matrice fermée pour tous les rôles et refuse les actions inconnues', () => {
    for (const action of Object.keys(policy) as Action[]) {
      expect(allowed('admin', action)).toBe(true)
      expect(allowed('reader', action)).toBe(false)
      expect(allowed('operator', action)).toBe(policy[action] === 'operator')
    }
    expect(allowed('admin', '__proto__' as Action)).toBe(false)
  })
  it('garde la lecture/export/apparence mais bloque les mutations lecteur dans les rubriques', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<Demo />)
    role('reader')
    click('Services')
    expect(screen.getAllByRole('button', { name: 'Arrêter' })[0]).toBeDisabled()
    expect(screen.getAllByRole('button', { name: 'Logs' })[0]).toBeEnabled()
    fireEvent.click(screen.getAllByRole('button', { name: 'Logs' })[0])
    expect(screen.getByRole('button', { name: 'Exporter les logs filtrés' })).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Ajouter une erreur fictive' })).toBeDisabled()
    click('Fermer la fenêtre')
    click('Fichiers')
    expect(screen.getByRole('button', { name: 'Ajouter un exemple' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Nouveau dossier' })).toBeDisabled()
    click('Alertes')
    expect(screen.getByRole('button', { name: 'Tester une alerte' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Ajouter une règle' })).toBeDisabled()
    click('Réseau')
    expect(screen.getByRole('button', { name: 'Déconnecter demo-device-1' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Télécharger le rapport PDF' })).toBeEnabled()
    click('Maintenance')
    expect(screen.getByRole('button', { name: 'Optimiser la base' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Aperçu nettoyage' })).toBeEnabled()
    click('Paramètres')
    expect(screen.getByLabelText('Rafraîchissement du graphe fictif')).toBeDisabled()
    expect(screen.getByLabelText('Fichier de configuration JSON')).toBeDisabled()
    fireEvent.change(screen.getByLabelText('Thème'), { target: { value: 'light' } })
    expect(document.documentElement.dataset.demoTheme).toBe('light')
    expect(fetch).not.toHaveBeenCalled()
  })
  it('permet les opérations métier opérateur mais réserve la configuration administrateur', () => {
    render(<Demo />)
    role('operator')
    click('Services')
    expect(screen.getAllByRole('button', { name: 'Arrêter' })[0]).toBeEnabled()
    fireEvent.click(screen.getAllByRole('button', { name: 'Arrêter' })[0])
    expect(screen.getAllByText('Arrêté')).toHaveLength(2)
    click('Alertes')
    expect(screen.getAllByRole('button', { name: 'Acquitter' })[0]).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Ajouter une règle' })).toBeDisabled()
    click('Maintenance')
    expect(screen.getByRole('button', { name: 'Planifier une tâche' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Simuler la tâche 1' })).toBeEnabled()
    click('Sécurité')
    expect(screen.getByRole('button', { name: '2FA : ON' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Sauvegarder' })).toBeEnabled()
    role('admin')
    expect(screen.getByRole('button', { name: '2FA : ON' })).toBeEnabled()
  })
  it('rend les refus explicites sans exécuter une action puis les traduit', () => {
    render(<Demo />)
    role('reader')
    fireEvent.click(screen.getByText('Matrice et test de refus sans effet'))
    click('Vérifier sans exécuter')
    expect(screen.getByRole('alert')).toHaveTextContent('Refus simulé')
    click('Change language')
    expect(screen.getByRole('alert')).toHaveTextContent('Simulated denial')
  })
  it('revérifie une confirmation ouverte même si le contrôle DOM est réactivé artificiellement', () => {
    let access!: Access
    const event = vi.fn()
    function Harness() {
      access = useAccess()
      return <CleanupPanel english={false} blocked={false} onEvent={event} />
    }
    render(
      <AccessProvider>
        <Harness />
      </AccessProvider>,
    )
    click('Aperçu nettoyage')
    fireEvent.click(screen.getByRole('checkbox', { name: /Caches applicatifs/ }))
    click('Simuler le nettoyage sélectionné')
    act(() => access.setRole('reader'))
    const confirm = screen.getByRole('button', {
      name: 'Confirmer la simulation',
    }) as HTMLButtonElement
    expect(confirm).toBeDisabled()
    confirm.disabled = false
    fireEvent.click(confirm)
    expect(event).not.toHaveBeenCalled()
    expect(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Annuler' }),
    ).toBeEnabled()
    click('Annuler')
    expect(screen.getByRole('checkbox', { name: /Caches applicatifs/ })).toBeChecked()
  })
  it('protège aussi les dispatchs et helpers directs, y compris une ancienne référence', () => {
    const { result } = renderHook(
      () => {
        const access = useAccess()
        const [value, setValue] = useProtectedState('security.manage', 0)
        const files = useFileWorkspace(false, vi.fn()),
          hotspot = useHotspot()
        return { access, value, setValue, files, hotspot }
      },
      { wrapper: AccessProvider },
    )
    const old = result.current.setValue
    act(() => result.current.access.setRole('reader'))
    act(() => old(5))
    expect(result.current.value).toBe(0)
    const before = result.current.files.items
    act(() => result.current.files.trash([1]))
    expect(result.current.files.items).toEqual(before)
    let created = true
    act(() => {
      result.current.hotspot.setCreating('voucher')
    })
    act(() => {
      created = result.current.hotspot.create()
    })
    expect(created).toBe(false)
    expect(result.current.hotspot.vouchers).toHaveLength(1)
  })
})
