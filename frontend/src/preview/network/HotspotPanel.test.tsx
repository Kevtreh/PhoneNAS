import { act, cleanup, fireEvent, render, renderHook, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import HotspotPanel from './HotspotPanel'
import { useHotspot } from './useHotspot'
import Demo from '../Demo'
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const tab = (name: string) => fireEvent.click(screen.getByRole('tab', { name }))
describe('Hotspot synthétique interactif', () => {
  it('confirme les déconnexions et laisse annuler sans effet réel', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<HotspotPanel english={false} onEvent={vi.fn()} />)
    click('Déconnecter demo-device-1')
    click('Annuler')
    expect(screen.getByRole('button', { name: 'Déconnecter demo-device-1' })).toBeEnabled()
    click('Déconnecter demo-device-1')
    click('Confirmer la simulation')
    expect(screen.getByRole('button', { name: 'Déconnecter demo-device-1' })).toBeDisabled()
    fireEvent.change(screen.getByRole('combobox', { name: 'Filtrer les états' }), {
      target: { value: 'inactive' },
    })
    expect(screen.getByText('demo-device-1')).toBeInTheDocument()
    expect(screen.queryByText('demo-device-2')).not.toBeInTheDocument()
    expect(fetch).not.toHaveBeenCalled()
  })
  it('crée un voucher unique avec profil puis révoque après confirmation', () => {
    render(<HotspotPanel english onEvent={vi.fn()} />)
    tab('Vouchers')
    click('Create sample voucher')
    fireEvent.change(screen.getByRole('combobox', { name: 'Illustrative duration' }), {
      target: { value: '7d' },
    })
    fireEvent.change(screen.getByRole('combobox', { name: 'Synthetic bandwidth profile' }), {
      target: { value: '10' },
    })
    click('Create sample')
    expect(screen.getByText('DEMO-0002')).toBeInTheDocument()
    expect(screen.getByText(/7d · 10 Mb/)).toBeInTheDocument()
    click('Revoke DEMO-0002')
    click('Confirm simulation')
    expect(screen.getByRole('button', { name: 'Revoke DEMO-0002' })).toBeDisabled()
  })
  it('valide les alias fictifs et déconnecte les sessions de l’abonné désactivé', () => {
    render(<HotspotPanel english={false} onEvent={vi.fn()} />)
    tab('Abonnés')
    click('Ajouter un abonné fictif')
    const alias = within(screen.getByRole('dialog')).getByRole('textbox')
    fireEvent.change(alias, { target: { value: 'private@example.com' } })
    expect(screen.getByRole('button', { name: 'Créer l’exemple' })).toBeDisabled()
    fireEvent.change(alias, { target: { value: 'demo-alex' } })
    expect(screen.getByRole('button', { name: 'Créer l’exemple' })).toBeDisabled()
    fireEvent.change(alias, { target: { value: 'demo-guest' } })
    click('Créer l’exemple')
    expect(screen.getByText('demo-guest')).toBeInTheDocument()
    click('Désactiver demo-alex')
    click('Confirmer la simulation')
    tab('Sessions')
    expect(screen.getByRole('button', { name: 'Déconnecter demo-device-1' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Déconnecter demo-device-2' })).toBeEnabled()
  })
  it('gère le clavier des onglets et les recherches vides', () => {
    render(<HotspotPanel english onEvent={vi.fn()} />)
    const sessions = screen.getByRole('tab', { name: 'Sessions' })
    sessions.focus()
    fireEvent.keyDown(sessions, { key: 'End' })
    expect(screen.getByRole('tab', { name: 'Subscribers' })).toHaveFocus()
    fireEvent.change(screen.getByRole('searchbox', { name: 'Search hotspot' }), {
      target: { value: 'not-found' },
    })
    expect(screen.getByText('No matching samples. Change the filters.')).toBeInTheDocument()
  })
  it('borne le nombre de vouchers à vingt sans effet réseau', () => {
    const { result } = renderHook(() => useHotspot())
    act(() => result.current.setCreating('voucher'))
    for (let i = 0; i < 19; i++) {
      act(() => {
        result.current.create()
      })
      act(() => result.current.setCreating('voucher'))
    }
    expect(result.current.vouchers).toHaveLength(20)
    let created = true
    act(() => {
      created = result.current.create()
    })
    expect(created).toBe(false)
    expect(new Set(result.current.vouchers.map((row) => row.code)).size).toBe(20)
  })
  it('préserve les sessions déconnectées entre rubriques', () => {
    render(<Demo />)
    click('Réseau')
    click('Déconnecter demo-device-1')
    click('Confirmer la simulation')
    click('Fichiers')
    click('Réseau')
    expect(screen.getByRole('button', { name: 'Déconnecter demo-device-1' })).toBeDisabled()
  })
})
