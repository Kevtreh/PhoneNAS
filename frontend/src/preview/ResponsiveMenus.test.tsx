import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Demo from './Demo'
import FileWorkspace from './files/FileWorkspace'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
describe('Navigation et fenêtres adaptatives (contrats DOM)', () => {
  it('ouvre le menu, navigue puis cible le titre et restaure le défilement', () => {
    render(<Demo />)
    const trigger = screen.getByRole('button', { name: 'Menu' })
    trigger.focus()
    fireEvent.click(trigger)
    const drawer = screen.getByRole('dialog', { name: 'Navigation' })
    expect(document.body.style.overflow).toBe('hidden')
    expect(screen.getByRole('button', { name: 'Fermer le menu' })).toHaveFocus()
    fireEvent.click(within(drawer).getByRole('button', { name: 'Fichiers' }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Fichiers', level: 1 })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Fichiers', level: 1 })).toHaveFocus()
    expect(document.body.style.overflow).toBe('')
  })
  it('ferme le tiroir avec Échap et garde Tab dans la fenêtre', () => {
    render(<Demo />)
    screen.getByRole('button', { name: 'Menu' }).focus()
    fireEvent.click(screen.getByRole('button', { name: 'Menu' }))
    const drawer = screen.getByRole('dialog')
    const buttons = within(drawer).getAllByRole('button')
    buttons[buttons.length - 1].focus()
    fireEvent.keyDown(document, { key: 'Tab' })
    expect(buttons[0]).toHaveFocus()
    fireEvent.keyDown(document, { key: 'Tab', shiftKey: true })
    expect(buttons[buttons.length - 1]).toHaveFocus()
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Menu' })).toHaveFocus()
  })
  it('change les emplacements par sélecteur compact sans requête', () => {
    const fetch = vi.spyOn(globalThis, 'fetch')
    render(<FileWorkspace english={false} onEvent={vi.fn()} />)
    fireEvent.change(screen.getByRole('combobox', { name: 'Choisir un emplacement' }), {
      target: { value: 'shared' },
    })
    expect(screen.getByText('Rapport-hebdomadaire.txt')).toBeInTheDocument()
    expect(screen.queryByText('Bienvenue.txt')).not.toBeInTheDocument()
    expect(fetch).not.toHaveBeenCalled()
  })
  it('présente les actions dans une fenêtre sans découpe par le conteneur', () => {
    const { container } = render(<FileWorkspace english={false} onEvent={vi.fn()} />)
    const trigger = screen.getByRole('button', { name: 'Actions pour Bienvenue.txt' })
    trigger.focus()
    fireEvent.click(trigger)
    const actions = screen.getByRole('dialog', { name: 'Actions pour Bienvenue.txt' })
    expect(container.contains(actions)).toBe(false)
    fireEvent.click(within(actions).getByRole('button', { name: 'Renommer' }))
    const dialog = screen.getByRole('dialog', { name: 'Renommer' })
    expect(within(dialog).getByRole('textbox')).toHaveValue('Bienvenue.txt')
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(trigger).toHaveFocus()
    expect(document.body.style.overflow).toBe('')
  })
  it('préserve les fichiers en mémoire entre rubriques', () => {
    render(<Demo />)
    fireEvent.click(screen.getByRole('button', { name: 'Fichiers' }))
    fireEvent.click(screen.getByRole('button', { name: 'Ajouter un exemple' }))
    fireEvent.click(screen.getByRole('button', { name: 'Services' }))
    fireEvent.click(screen.getByRole('button', { name: 'Fichiers' }))
    expect(screen.getByText('Exemple-10.txt')).toBeInTheDocument()
  })
})
