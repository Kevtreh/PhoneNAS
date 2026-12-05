import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import FileWorkspace from './files/FileWorkspace'
afterEach(cleanup)
const setup = () => render(<FileWorkspace english={false} onEvent={vi.fn()} />)
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole('button', { name }))
describe('Explorateur mock', () => {
  it('navigue dans les vrais dossiers, filtre et change de vue', () => {
    setup()
    click(/Documents 3 éléments/)
    expect(screen.getByText('Rapport-hebdomadaire.txt')).toBeInTheDocument()
    expect(screen.queryByText('Bienvenue.txt')).not.toBeInTheDocument()
    click('Vue liste')
    expect(screen.getByRole('button', { name: 'Vue liste' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    fireEvent.change(screen.getByRole('textbox', { name: 'Rechercher un fichier' }), {
      target: { value: 'introuvable' },
    })
    expect(screen.getByText('Aucun fichier ici')).toBeInTheDocument()
    click('Mon stockage')
    expect(screen.getByText('Bienvenue.txt')).toBeInTheDocument()
  })
  it('prévisualise, partage puis révoque sans réseau', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    setup()
    click(/Bienvenue.txt 1.0 Ko/)
    expect(screen.getByRole('dialog')).toHaveTextContent('exemple synthétique')
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    click('Partager Bienvenue.txt')
    click('Enregistrer le partage fictif')
    click('Partagés')
    expect(screen.getByText('Bienvenue.txt')).toBeInTheDocument()
    click('Partager Bienvenue.txt')
    click('Révoquer le partage')
    expect(screen.queryByText('Bienvenue.txt')).not.toBeInTheDocument()
    expect(fetch).not.toHaveBeenCalled()
    fetch.mockRestore()
  })
  it('crée un dossier et refuse les noms invalides ou dupliqués', () => {
    setup()
    click('Nouveau dossier')
    const dialog = screen.getByRole('dialog')
    fireEvent.change(within(dialog).getByRole('textbox'), { target: { value: '../private' } })
    expect(within(dialog).getByRole('button', { name: 'Confirmer' })).toBeDisabled()
    fireEvent.change(within(dialog).getByRole('textbox'), { target: { value: 'Documents' } })
    expect(within(dialog).getByRole('button', { name: 'Confirmer' })).toBeDisabled()
    fireEvent.change(within(dialog).getByRole('textbox'), { target: { value: 'Archives' } })
    click('Confirmer')
    expect(screen.getByText('Archives')).toBeInTheDocument()
  })
  it('renomme puis déplace un exemple', () => {
    setup()
    click('Actions pour Bienvenue.txt')
    click('Renommer')
    fireEvent.change(within(screen.getByRole('dialog')).getByRole('textbox'), {
      target: { value: 'Bonjour.txt' },
    })
    click('Confirmer')
    click('Actions pour Bonjour.txt')
    click('Déplacer')
    fireEvent.change(screen.getByRole('combobox', { name: 'Dossier de destination' }), {
      target: { value: '1' },
    })
    click('Confirmer')
    expect(screen.queryByText('Bonjour.txt')).not.toBeInTheDocument()
    click(/Documents 4 éléments/)
    expect(screen.getByText('Bonjour.txt')).toBeInTheDocument()
  })
  it('sélectionne plusieurs fichiers et confirme la purge des exemples', () => {
    setup()
    fireEvent.click(screen.getByRole('checkbox', { name: 'Sélectionner Documents' }))
    fireEvent.click(screen.getByRole('checkbox', { name: 'Sélectionner Bienvenue.txt' }))
    click(/^Corbeille$/)
    click('Corbeille (5)')
    fireEvent.click(screen.getByRole('checkbox', { name: 'Tout sélectionner' }))
    click('Supprimer définitivement')
    expect(screen.getByRole('dialog')).toHaveTextContent('aucun fichier réel')
    click('Annuler')
    expect(screen.getByText('Bienvenue.txt')).toBeInTheDocument()
    click('Supprimer définitivement')
    click('Confirmer')
    expect(screen.getByRole('button', { name: 'Corbeille (0)' })).toBeInTheDocument()
  })
  it('interdit de déplacer un dossier dans lui-même', () => {
    setup()
    click('Actions pour Documents')
    click('Déplacer')
    expect(
      within(screen.getByRole('dialog')).queryByRole('option', { name: 'Documents' }),
    ).not.toBeInTheDocument()
  })
})
